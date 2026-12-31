"""The page's prose makes claims about the data. Fail if a refresh breaks one."""

import json
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def data():
    return json.loads((Path(__file__).parents[1] / "web/data/site.json").read_text())


def test_weekends_recovered_more_than_weekdays_on_both_modes(data):
    for mode in ("rail", "bus"):
        r = data[mode]["recovery"]
        assert min(r["A"], r["U"]) > r["W"] + 0.1


def test_bus_weekends_are_back_and_rail_weekdays_are_furthest_behind(data):
    assert min(data["bus"]["recovery"][d] for d in "AU") > 0.98
    assert data["rail"]["recovery"]["W"] < data["bus"]["recovery"]["W"] < 0.9


def test_forest_park_branch_trails_the_system(data):
    assert data["forest_park_branch"]["recovery"] < data["rail"]["recovery"]["W"] - 0.15


def test_seven_hardest_hit_stations_are_on_the_forest_park_branch(data):
    lowest = sorted(data["stations"], key=lambda s: s["recovery"]["W"])[:7]
    assert {s["id"] for s in lowest} <= set(data["forest_park_branch"]["stations"])


def test_productivity_is_physically_plausible(data):
    assert 20 < data["bus"]["per_hour"] < 60
    assert max(r["per_hour"] for r in data["routes"]) < 100


def test_every_station_is_in_the_chicago_area(data):
    assert len(data["stations"]) > 135
    for s in data["stations"]:
        assert 41.6 < s["lat"] < 42.2 and -88.0 < s["lon"] < -87.5 and s["lines"]
