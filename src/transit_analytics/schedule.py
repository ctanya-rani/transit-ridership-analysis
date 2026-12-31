"""Scheduled service on one typical weekday, read straight from a GTFS zip.

CTA's stop_times.txt has about six million rows, so it is streamed once and
only running totals are kept.
"""

from __future__ import annotations

import csv
import io
import zipfile
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Iterator

RAIL = "1"
BUS = "3"
MIDDAY = (10 * 3600, 14 * 3600)
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def parse_time(value: str) -> int:
    """Seconds after the start of the service day; hours may exceed 24."""
    h, m, s = value.split(":")
    return int(h) * 3600 + int(m) * 60 + int(s)


class Feed:
    def __init__(self, path: str | Path):
        self._zip = zipfile.ZipFile(path)

    def rows(self, name: str) -> Iterator[dict[str, str]]:
        with self._zip.open(name) as raw:
            yield from csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))

    def services_on(self, day: date) -> set[str]:
        stamp, weekday = day.strftime("%Y%m%d"), WEEKDAYS[day.weekday()]
        active = {r["service_id"] for r in self.rows("calendar.txt")
                  if r[weekday] == "1" and r["start_date"] <= stamp <= r["end_date"]}
        for r in self.rows("calendar_dates.txt"):
            if r["date"] == stamp:
                (active.add if r["exception_type"] == "1" else active.discard)(r["service_id"])
        return active

    def typical_weekday(self) -> date:
        """The first Wednesday in the feed that has no service exceptions."""
        calendar = list(self.rows("calendar.txt"))
        day = datetime.strptime(min(r["start_date"] for r in calendar), "%Y%m%d").date()
        end = datetime.strptime(max(r["end_date"] for r in calendar), "%Y%m%d").date()
        exceptions = {r["date"] for r in self.rows("calendar_dates.txt")}
        while day <= end:
            if day.weekday() == 2 and day.strftime("%Y%m%d") not in exceptions:
                return day
            day += timedelta(days=1)
        raise ValueError("feed has no ordinary Wednesday")


def weekday_service(feed: Feed, day: date) -> dict:
    """Bus service levels, plus the lines and track shapes of the rail network."""
    route_type = {r["route_id"]: r["route_type"] for r in feed.rows("routes.txt")}
    services = feed.services_on(day)
    trips = {
        r["trip_id"]: (r["route_id"], r["direction_id"], r["shape_id"])
        for r in feed.rows("trips.txt") if r["service_id"] in services
    }

    first: dict[str, int] = {}
    last: dict[str, int] = {}
    midday: Counter = Counter()
    platform_lines: dict[str, set[str]] = defaultdict(set)
    for r in feed.rows("stop_times.txt"):
        trip = trips.get(r["trip_id"])
        if trip is None:
            continue
        route, direction, _shape = trip
        depart, arrive = parse_time(r["departure_time"]), parse_time(r["arrival_time"])
        trip_id = r["trip_id"]
        first[trip_id] = min(depart, first.get(trip_id, depart))
        last[trip_id] = max(arrive, last.get(trip_id, arrive))
        if route_type[route] == RAIL:
            platform_lines[r["stop_id"]].add(route)
        elif MIDDAY[0] <= depart < MIDDAY[1]:
            midday[route, direction, r["stop_id"]] += 1

    bus: dict[str, dict] = {}
    for trip_id, (route, _direction, _shape) in trips.items():
        if route_type[route] == BUS and trip_id in first:
            entry = bus.setdefault(route, {"trips": 0, "hours": 0.0, "midday_headway": None})
            entry["trips"] += 1
            entry["hours"] += (last[trip_id] - first[trip_id]) / 3600
    best_served: dict[str, int] = defaultdict(int)
    for (route, _direction, _stop), n in midday.items():
        best_served[route] = max(best_served[route], n)
    for route, n in best_served.items():
        bus[route]["midday_headway"] = (MIDDAY[1] - MIDDAY[0]) / 60 / n

    stations: dict[str, dict] = {}
    for r in feed.rows("stops.txt"):
        if r["location_type"] == "1":
            station = stations.setdefault(r["stop_id"], {"lines": set()})
            station.update(name=r["stop_name"], lat=float(r["stop_lat"]), lon=float(r["stop_lon"]))
        elif r["parent_station"] and r["stop_id"] in platform_lines:
            stations.setdefault(r["parent_station"], {"lines": set()})["lines"] |= (
                platform_lines[r["stop_id"]])

    return {"bus": bus, "stations": stations, "shapes": _rail_shapes(feed, trips, route_type)}


def _rail_shapes(feed: Feed, trips: dict, route_type: dict) -> list[dict]:
    """One simplified track line per distinct pair of rail trip endpoints."""
    route_of = {shape: route for route, _d, shape in trips.values() if route_type[route] == RAIL}
    points: dict[str, list] = defaultdict(list)
    for r in feed.rows("shapes.txt"):
        if r["shape_id"] in route_of:
            points[r["shape_id"]].append(
                (int(r["shape_pt_sequence"]), float(r["shape_pt_lon"]), float(r["shape_pt_lat"])))
    kept: dict = {}
    for shape, pts in points.items():
        line = [(x, y) for _seq, x, y in sorted(pts)]
        ends = frozenset((round(x, 2), round(y, 2)) for x, y in (line[0], line[-1]))
        key = (route_of[shape], ends)
        if key not in kept or len(line) > len(kept[key]):
            kept[key] = line
    return [{"line": route, "points": simplify(line, 0.0002)}
            for (route, _ends), line in sorted(kept.items(), key=lambda kv: (kv[0][0], len(kv[1])))]


def simplify(points: list, tolerance: float) -> list:
    """Douglas-Peucker line simplification."""
    keep = {0, len(points) - 1}
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        (ax, ay), (bx, by) = points[a], points[b]
        dx, dy = bx - ax, by - ay
        length_sq = dx * dx + dy * dy
        worst, index = 0.0, None
        for i in range(a + 1, b):
            px, py = points[i]
            t = 0.0
            if length_sq:
                t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length_sq))
            distance = ((px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2) ** 0.5
            if distance > worst:
                worst, index = distance, i
        if index is not None and worst > tolerance:
            keep.add(index)
            stack += [(a, index), (index, b)]
    return [points[i] for i in sorted(keep)]
