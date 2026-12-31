"""Refresh one complete analytical snapshot. Run from the repository root."""

import argparse
from hashlib import sha256
import json
import numpy as np
import pandas as pd
import psycopg

from pipelines.ingest import ROOT, fetch


def validate(rows, labels):
    n = len(rows)
    checks = [
        ("Row alignment", n > 0 and n == len(labels), f"{n} readings / {len(labels)} labels"),
        ("Sensor count", all(len(r) == 590 for r in rows), "590 values per lot required"),
        ("Pass and fail labels", labels.label.isin([-1, 1]).all(), "Allowed values −1 and +1"),
        ("Test timestamps", labels.tested_at.notna().all(), "Day-first timestamps required"),
    ]
    return [(name, bool(ok), detail) for name, ok, detail in checks]


def profile(x, label):
    """Use observed values only. IQR fences flag extremes even if the IQR is zero."""
    missing = x.isna().mean() * 100
    constant = x.nunique() == 1
    q1, q3 = x.quantile(0.25), x.quantile(0.75)
    band = 1.5 * (q3 - q1)
    outliers = ((x < q1 - band) | (x > q3 + band)).sum()
    a, b = x[label == -1], x[label == 1]
    na, nb = a.count(), b.count()
    pooled = ((na - 1) * a.var() + (nb - 1) * b.var()) / (na + nb - 2)
    reason = np.select(
        [missing > 50, constant, (na < 2) | (nb < 2), ~(pooled > 0)],
        ["High missingness", "Constant", "Insufficient observations", "No within-group variance"],
        default="",
    )
    profiles = pd.DataFrame(
        dict(missing_pct=missing.round(6), constant=constant, outliers=outliers, excluded=reason)
    )
    profiles.index.name = "sensor"
    ranks = pd.DataFrame(
        dict(
            score=((a.mean() - b.mean()).abs() / np.sqrt(pooled)).round(8),
            pass_mean=a.mean(),
            fail_mean=b.mean(),
            pass_n=na,
            fail_n=nb,
        )
    )
    ranks.index.name = "sensor"
    ranks = (
        ranks[reason == ""].reset_index().sort_values(["score", "sensor"], ascending=[False, True])
    )
    ranks.insert(1, "rank", range(1, len(ranks) + 1))
    return profiles.reset_index(), ranks


def publish(tables, checks):
    with psycopg.connect() as db:
        db.execute("DELETE FROM quality_checks")
        db.cursor().executemany("INSERT INTO quality_checks VALUES (%s,%s,%s)", checks)
        if not tables:
            return
        db.execute("DELETE FROM feature_rankings")
        for name, df in tables.items():
            db.execute(f"DELETE FROM {name}")
            columns = ", ".join(df.columns)
            with db.cursor().copy(f"COPY {name} ({columns}) FROM STDIN") as copy:
                for row in df.itertuples(index=False, name=None):
                    copy.write_row(row)


def run(args):
    src = fetch()
    rows = [r.split() for r in (src / "secom.data").read_text().splitlines() if r.strip()]
    lots = pd.read_csv(src / "secom_labels.data", sep=" ", names=["label", "tested_at"])
    lots.tested_at = pd.to_datetime(lots.tested_at, format="%d/%m/%Y %H:%M:%S", errors="coerce")
    checks = validate(rows, lots)
    if not all(ok for _, ok, _ in checks):
        if not args.files_only:
            publish({}, checks)
        raise ValueError(checks)
    lots.insert(0, "id", lots.index + 1)
    if args.start:
        lots = lots[lots.tested_at >= pd.Timestamp(args.start)]
    if args.end:
        lots = lots[lots.tested_at < pd.Timestamp(args.end) + pd.Timedelta(days=1)]
    if args.lot:
        lots = lots[lots.id.isin(args.lot)]
    if lots.empty:
        raise ValueError("Selected scope contains no lots")
    x = (
        pd.DataFrame(rows, columns=[f"S{i:03d}" for i in range(1, 591)])
        .loc[lots.index]
        .astype(float)
    )
    silver, gold = ROOT / "silver", ROOT / "gold"
    for folder in [silver, gold]:
        folder.mkdir(exist_ok=True)
    long = x.assign(lot_id=lots.id).melt(id_vars="lot_id", var_name="sensor")
    long["missing"] = long.value.isna()
    long.to_parquet(silver / "readings.parquet", index=False)
    lots.to_parquet(silver / "lots.parquet", index=False)
    # Use the same cleaned observations for both the profile and Gold.
    profiles, ranks = profile(x, lots.label)
    high = int((profiles.missing_pct > 50).sum())
    checks.append(("Missing readings", high == 0, f"{high} sensors over 50% missing"))
    daily = (
        lots.assign(day=lots.tested_at.dt.date, passed=lots.label == -1)
        .groupby("day")
        .agg(total=("id", "size"), passed=("passed", "sum"))
        .reset_index()
    )
    daily.assign(yield_pct=100 * daily.passed / daily.total).to_parquet(
        gold / "daily_yield.parquet", index=False
    )
    ranks.to_parquet(gold / "feature_importance.parquet", index=False)
    digest = sha256(ranks.to_csv(index=False, float_format="%.8f").encode()).hexdigest()
    if not args.files_only:
        publish(
            dict(lots=lots, sensor_profile=profiles, feature_rankings=ranks, daily_yield=daily),
            checks,
        )
    print(
        json.dumps(
            dict(
                lots=len(lots),
                passed=int(daily.passed.sum()),
                sensors=len(profiles),
                ranked=len(ranks),
                checks=checks,
                checksum=digest,
            )
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--start")
    parser.add_argument("--end")
    parser.add_argument("--lot", type=int, nargs="+")
    parser.add_argument("--files-only", action="store_true")
    run(parser.parse_args())
