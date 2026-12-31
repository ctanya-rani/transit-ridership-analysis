"""Combine ridership and schedule into the single JSON file the site renders."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from . import ridership, schedule
from .ridership import DAY_TYPES

BASE_YEAR = 2019
# An entity with rides missing on more than this share of days was closed for
# part of the period, so comparing its averages would say nothing about demand.
MAX_ZERO_SHARE = 0.02
# Fewer than one bus an hour is a stray trip, not a midday service.
MAX_REGULAR_HEADWAY = 60
FOREST_PARK_BRANCH = (
    "40350",  # UIC-Halsted
    "40470",  # Racine
    "40810",  # Illinois Medical District
    "40220",  # Western
    "40250",  # Kedzie-Homan
    "40920",  # Pulaski
    "40970",  # Cicero
    "40010",  # Austin
    "40180",  # Oak Park
    "40980",  # Harlem
    "40390",  # Forest Park
)


def recovery(before: dict[str, float], after: dict[str, float]) -> dict[str, float]:
    return {d: round(after[d] / before[d], 4)
            for d in DAY_TYPES if before.get(d) and d in after}


def monthly_index(rows: list[ridership.Row], year: int, month: int) -> list[dict]:
    """Average rides per day as a share of the same month and day type in the base year."""
    average = ridership.monthly_average(rows)
    series = []
    for y in range(BASE_YEAR + 1, year + 1):
        for m in range(1, 13):
            if (y, m) > (year, month):
                break
            series.append({"month": f"{y}-{m:02d}", **{
                d: round(average[y, m, d] / average[BASE_YEAR, m, d], 4) for d in DAY_TYPES}})
    return series


def system(rows: list[ridership.Row], year: int, month: int) -> dict:
    before = ridership.period_average(rows, BASE_YEAR, month)
    after = ridership.period_average(rows, year, month)
    return {
        "before": {d: round(v) for d, v in before.items()},
        "after": {d: round(v) for d, v in after.items()},
        "recovery": recovery(before, after),
        "monthly": monthly_index(rows, year, month),
    }


def compare(rows: list[ridership.Row], year: int, month: int) -> tuple[dict, list[str]]:
    """Per-entity before/after, plus the entities that cannot be compared."""
    before = ridership.entity_period(rows, BASE_YEAR, month)
    after = ridership.entity_period(rows, year, month)
    comparable, excluded = {}, []
    for entity in sorted(set(before) | set(after)):
        b, a = before.get(entity), after.get(entity)
        if not b or not a or max(b["zero_share"], a["zero_share"]) > MAX_ZERO_SHARE:
            excluded.append(entity)
            continue
        comparable[entity] = {
            "before": {d: round(v) for d, v in b["avg"].items()},
            "after": {d: round(v) for d, v in a["avg"].items()},
            "recovery": recovery(b["avg"], a["avg"]),
        }
    return comparable, excluded


def build(raw: Path) -> dict:
    rail, rail_names, duplicates = ridership.load(raw / "rail.csv", "station_id")
    bus, _names, _none = ridership.load(raw / "bus.csv", "route")
    year, month = min(ridership.last_month(rail), ridership.last_month(bus))
    feed = schedule.Feed(raw / "gtfs.zip")
    service_day = feed.typical_weekday()
    service = schedule.weekday_service(feed, service_day)
    route_names = {r["route_id"]: r["route_long_name"] for r in feed.rows("routes.txt")}
    line_colors = {r["route_id"]: f"#{r['route_color'].lower()}"
                   for r in feed.rows("routes.txt") if r["route_type"] == schedule.RAIL}

    stations, no_station = compare(rail, year, month)
    station_list = []
    for station_id, values in stations.items():
        place = service["stations"].get(station_id)
        if place is None:
            no_station.append(station_id)
            continue
        station_list.append({"id": station_id, "name": place["name"],
                             "lines": sorted(place["lines"]),
                             "lat": round(place["lat"], 5), "lon": round(place["lon"], 5),
                             **values})

    change, _new_or_gone = compare(bus, year, month)
    now = ridership.entity_period(bus, year, month)
    routes = []
    for route, s in service["bus"].items():
        weekday = now.get(route, {}).get("avg", {}).get("W")
        if weekday is None:
            continue
        headway = s["midday_headway"]
        routes.append({
            "id": route, "name": route_names[route], "weekday": round(weekday),
            "trips": s["trips"], "hours": round(s["hours"], 1),
            "per_hour": round(weekday / s["hours"], 1),
            "headway": round(headway, 1) if headway and headway <= MAX_REGULAR_HEADWAY else None,
            "recovery": change.get(route, {}).get("recovery", {}),
        })

    branch = [stations[s] for s in FOREST_PARK_BRANCH]
    return {
        "meta": {
            "built": date.today().isoformat(), "base_year": BASE_YEAR,
            "year": year, "through_month": month, "service_day": service_day.isoformat(),
            "rows": len(rail) + len(bus), "duplicates_dropped": duplicates,
            "excluded_stations": sorted(rail_names[s] for s in no_station),
        },
        "rail": system(rail, year, month),
        "bus": {**system(bus, year, month),
                "per_hour": round(sum(r["weekday"] for r in routes)
                                  / sum(r["hours"] for r in routes), 1)},
        "forest_park_branch": {
            "stations": list(FOREST_PARK_BRANCH),
            "recovery": round(sum(s["after"]["W"] for s in branch)
                              / sum(s["before"]["W"] for s in branch), 4)},
        "stations": sorted(station_list, key=lambda s: s["name"]),
        "routes": sorted(routes, key=lambda r: -r["per_hour"]),
        "line_colors": line_colors,
        "shapes": [{"line": s["line"],
                    "points": [[round(x, 4), round(y, 4)] for x, y in s["points"]]}
                   for s in service["shapes"]],
    }


def write(raw: Path, out: Path) -> dict:
    data = build(raw)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")
    return data
