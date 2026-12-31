"""Download CTA ridership (Chicago Data Portal) and the current GTFS schedule."""

from __future__ import annotations

import shutil
import urllib.parse
import urllib.request
from pathlib import Path

PORTAL = "https://data.cityofchicago.org/resource"
DATASETS = {"rail": ("5neh-572f", "station_id"), "bus": ("jyb9-n7fm", "route")}
GTFS_URL = "https://www.transitchicago.com/downloads/sch_data/google_transit.zip"
PAGE = 500_000
# CTA's server refuses urllib's default user agent.
USER_AGENT = "transit-analytics/1.0 (+https://github.com/ctanya-rani/transit-ridership-analysis)"


def _open(url: str):
    return urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=300)


def fetch_ridership(name: str, out: Path) -> None:
    dataset, entity = DATASETS[name]
    partial = out.with_suffix(".part")
    with partial.open("wb") as fh:
        offset = 0
        while True:
            query = urllib.parse.urlencode(
                {"$limit": PAGE, "$offset": offset, "$order": f"date,{entity}"})
            with _open(f"{PORTAL}/{dataset}.csv?{query}") as page:
                header, body = page.readline(), page.read()
            if not body:
                break
            if offset == 0:
                fh.write(header)
            fh.write(body if body.endswith(b"\n") else body + b"\n")
            offset += PAGE
    partial.replace(out)


def fetch_all(raw: Path) -> None:
    raw.mkdir(parents=True, exist_ok=True)
    for name in DATASETS:
        print(f"Downloading {name} ridership")
        fetch_ridership(name, raw / f"{name}.csv")
    print("Downloading GTFS schedule")
    partial = raw / "gtfs.part"
    with _open(GTFS_URL) as response, partial.open("wb") as fh:
        shutil.copyfileobj(response, fh)
    partial.replace(raw / "gtfs.zip")
