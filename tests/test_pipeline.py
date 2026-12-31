import numpy as np
import pandas as pd
import pytest
from pipelines.run_pipeline import profile, validate


@pytest.mark.parametrize(
    "width,n,label,date,expected",
    [
        (590, 1, 1, "2008-01-01", []),
        (590, 2, -1, "2008-01-01", [0]),
        (589, 1, 1, "2008-01-01", [1]),
        (590, 1, 0, "2008-01-01", [2]),
        (590, 1, -1, None, [3]),
    ],
)
def test_input_rules(width, n, label, date, expected):
    checks = validate([[0] * width] * n, pd.DataFrame(dict(label=[label], tested_at=[date])))
    assert [i for i, (_, ok, _) in enumerate(checks) if not ok] == expected


@pytest.fixture
def readings():
    return pd.DataFrame(
        dict(
            high=[1, 2] + [np.nan] * 6,
            half=[1, 2, np.nan, np.nan, 2, 3, np.nan, np.nan],
            fixed=[3] * 8,
            steep=[1, 1, 2, 1, 2, 2, 2, 100],
            flat=[1, 2, 1, 2, 1, 2, 1, 2],
            small=[1, 2, 3, 4, 1, np.nan, np.nan, np.nan],
            between=[1] * 4 + [2] * 4,
        )
    )


def test_profile_rules(readings):
    p, r = profile(readings, pd.Series([-1] * 4 + [1] * 4))
    p = p.set_index("sensor")
    assert p.loc["high", "excluded"] == "High missingness"
    assert p.loc["half", "missing_pct"] == 50 and not p.loc["half", "excluded"]
    assert p.loc["fixed", "constant"] and not p.loc["half", "constant"]
    assert p.loc["steep", "outliers"] == 1 and p.loc["flat", "outliers"] == 0
    assert p.loc["small", "excluded"] == "Insufficient observations"
    assert p.loc["between", "excluded"] == "No within-group variance"
    assert r.sensor.tolist() == ["half", "steep", "flat"]


def test_repeatable_and_tied(readings):
    from hashlib import sha256

    readings["also_flat"] = readings.flat

    def checksum():
        _, r = profile(readings, pd.Series([-1] * 4 + [1] * 4))
        assert r.sensor.tolist()[-2:] == ["also_flat", "flat"]
        return sha256(r.to_csv(index=False).encode()).hexdigest()

    assert checksum() == checksum()


def test_all_missing():
    p, r = profile(pd.DataFrame({"sensor": [np.nan] * 4}), pd.Series([-1, -1, 1, 1]))
    assert p.iloc[0].missing_pct == 100 and r.empty and not p.iloc[0].constant
