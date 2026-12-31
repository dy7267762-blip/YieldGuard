from datetime import date
from typing import Literal
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from backend.auth import DB, current

router = APIRouter(tags=["Yield"], dependencies=[Depends(current)])


class Day(BaseModel):
    day: date
    total: int
    passed: int


class Check(BaseModel):
    name: str
    ok: bool
    detail: str


class Summary(BaseModel):
    daily: list[Day]
    checks: list[Check]
    sensors: int
    ranked: int
    constants: int
    incomplete: int


@router.get("/yield/summary")
def summary(db: DB) -> Summary:
    counts = db.execute("""SELECT count(*) sensors,count(*) FILTER (WHERE constant) constants,
             count(*) FILTER (WHERE missing_pct>50) incomplete,
             (SELECT count(*) FROM feature_rankings) ranked FROM sensor_profile""").fetchone()
    return Summary(
        **counts,
        daily=db.execute("SELECT * FROM daily_yield ORDER BY day").fetchall(),
        checks=db.execute("SELECT * FROM quality_checks ORDER BY name").fetchall(),
    )


class Feature(BaseModel):
    sensor: str
    missing_pct: float
    constant: bool
    outliers: int
    excluded: str
    rank: int | None
    score: float | None
    pass_n: int | None
    fail_n: int | None
    pass_mean: float | None
    fail_mean: float | None


class Ranking(BaseModel):
    total: int
    items: list[Feature]


@router.get("/features/ranking")
def ranking(
    db: DB,
    q: str = "",
    group: Literal["all", "ranked", "constant", "missing", "excluded"] = "all",
    outliers: bool = False,
    page: int = Query(1, ge=1),
    size: int = Query(12, ge=1, le=100),
) -> Ranking:
    condition = {
        "all": "true",
        "ranked": "rank IS NOT NULL",
        "constant": "constant",
        "missing": "missing_pct>50",
        "excluded": "rank IS NULL",
    }[group]
    base = f""" FROM sensor_profile LEFT JOIN feature_rankings USING(sensor)
            WHERE sensor ILIKE %s AND {condition} AND (NOT %s OR outliers>0)"""
    params = (f"%{q}%", outliers)
    total = db.execute("SELECT count(*) AS n" + base, params).fetchone()["n"]
    rows = db.execute(
        "SELECT *" + base + " ORDER BY rank NULLS LAST,sensor LIMIT %s OFFSET %s",
        (*params, size, (page - 1) * size),
    ).fetchall()
    return Ranking(total=total, items=rows)
