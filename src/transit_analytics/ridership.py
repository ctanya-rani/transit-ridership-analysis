"""CTA daily ridership: load, clean and average by day type.

Both datasets share a shape: one row per entity (L station or bus route) per
day, with a CTA day type of W (weekday), A (Saturday) or U (Sunday/holiday).
L figures are station entries; bus figures are boardings.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from typing import Iterable, NamedTuple

DAY_TYPES = ("W", "A", "U")


class Row(NamedTuple):
    entity: str
    year: int
    month: int
    day_type: str
    rides: int


def load(path: str | Path, id_column: str) -> tuple[list[Row], dict[str, str], int]:
    """Return (rows, entity names, number of duplicate rows dropped).

    The L dataset repeats some station-days (July and August 2011), so rows
    are de-duplicated on entity and date.
    """
    rows: list[Row] = []
    names: dict[str, str] = {}
    seen: set[tuple[str, str]] = set()
    duplicates = 0
    with Path(path).open(newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            entity, day = r[id_column], r["date"][:10]
            if (entity, day) in seen:
                duplicates += 1
                continue
            seen.add((entity, day))
            names[entity] = r.get("stationname") or entity
            rows.append(Row(entity, int(day[:4]), int(day[5:7]), r["daytype"], int(r["rides"])))
    return rows, names, duplicates


def last_month(rows: Iterable[Row]) -> tuple[int, int]:
    return max((r.year, r.month) for r in rows)


def _day_counts(rows: Iterable[Row], key) -> dict:
    """Number of service days per key, counted from the busiest entity's rows."""
    per_entity: dict = defaultdict(int)
    for r in rows:
        per_entity[key(r), r.entity] += 1
    days: dict = defaultdict(int)
    for (k, _entity), n in per_entity.items():
        days[k] = max(days[k], n)
    return days


def monthly_average(rows: list[Row]) -> dict[tuple[int, int, str], float]:
    """System-wide average rides per day, by (year, month, day type)."""
    def key(r: Row):
        return r.year, r.month, r.day_type

    totals: dict = defaultdict(int)
    for r in rows:
        totals[key(r)] += r.rides
    days = _day_counts(rows, key)
    return {k: total / days[k] for k, total in totals.items()}


def period_average(rows: list[Row], year: int, through_month: int) -> dict[str, float]:
    """System-wide average rides per day from January through a month, by day type."""
    window = [r for r in rows if r.year == year and r.month <= through_month]
    totals: dict[str, int] = defaultdict(int)
    for r in window:
        totals[r.day_type] += r.rides
    days = _day_counts(window, lambda r: r.day_type)
    return {d: totals[d] / days[d] for d in totals}


def entity_period(rows: list[Row], year: int, through_month: int) -> dict[str, dict]:
    """Per entity: average rides by day type, and the share of days with no rides."""
    totals: dict = defaultdict(int)
    counts: dict = defaultdict(int)
    zero_days: dict[str, int] = defaultdict(int)
    window = [r for r in rows if r.year == year and r.month <= through_month]
    for r in window:
        totals[r.entity, r.day_type] += r.rides
        counts[r.entity, r.day_type] += 1
        if r.rides == 0:
            zero_days[r.entity] += 1
    result: dict[str, dict] = {}
    for entity in {r.entity for r in window}:
        n = sum(counts[entity, d] for d in DAY_TYPES)
        result[entity] = {
            "avg": {d: totals[entity, d] / counts[entity, d]
                    for d in DAY_TYPES if counts[entity, d]},
            "days": n,
            "zero_share": zero_days[entity] / n,
        }
    return result
