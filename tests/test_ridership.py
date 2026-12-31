import pytest

from transit_analytics import build, ridership
from transit_analytics.ridership import Row


def test_load_drops_repeated_station_days(tmp_path):
    path = tmp_path / "rail.csv"
    path.write_text(
        '"station_id","stationname","date","daytype","rides"\n'
        '"1","First","2011-07-01T00:00:00.000","W","10"\n'
        '"1","First","2011-07-01T00:00:00.000","W","10"\n'
        '"1","First","2011-07-02T00:00:00.000","A","4"\n')
    rows, names, duplicates = ridership.load(path, "station_id")
    assert rows == [Row("1", 2011, 7, "W", 10), Row("1", 2011, 7, "A", 4)]
    assert names == {"1": "First"}
    assert duplicates == 1


def test_period_average_is_per_service_day_and_stops_at_month():
    rows = [Row("a", 2019, 1, "W", 100), Row("a", 2019, 1, "W", 200),
            Row("b", 2019, 1, "W", 50),  # b ran on only one of the two days
            Row("a", 2019, 11, "W", 9999)]
    assert ridership.period_average(rows, 2019, 10) == {"W": 175}


def test_compare_excludes_closed_and_new_entities():
    rows = [Row("open", 2019, 1, "W", 100), Row("open", 2026, 1, "W", 60),
            Row("closed", 2019, 1, "W", 100), Row("closed", 2026, 1, "W", 0),
            Row("new", 2026, 1, "W", 80)]
    comparable, excluded = build.compare(rows, 2026, 1)
    assert comparable["open"]["recovery"] == {"W": pytest.approx(0.6)}
    assert excluded == ["closed", "new"]
