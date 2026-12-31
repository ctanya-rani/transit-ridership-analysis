import zipfile
from datetime import date

import pytest

from transit_analytics import schedule

FILES = {
    "routes.txt": "route_id,route_type\n9,3\nRed,1\n",
    "calendar.txt": (
        "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n"
        "WD,1,1,1,1,1,0,0,20261201,20261231\nSA,0,0,0,0,0,1,0,20261201,20261231\n"),
    "calendar_dates.txt": "service_id,date,exception_type\nWD,20261202,2\nSA,20261202,1\n",
    "trips.txt": ("route_id,service_id,trip_id,direction_id,shape_id\n"
                  "9,WD,b1,0,s\n9,WD,b2,0,s\n9,SA,b3,0,s\nRed,WD,r1,0,t\n"),
    # stop_sequence deliberately starts at 5: feeds need not start at 1.
    "stop_times.txt": ("trip_id,arrival_time,departure_time,stop_id,stop_sequence\n"
                       "b1,10:00:00,10:00:00,x,5\nb1,11:00:00,11:00:00,y,6\n"
                       "b2,23:30:00,23:30:00,x,5\nb2,24:30:00,24:30:00,y,6\n"
                       "b3,10:00:00,10:00:00,x,5\nb3,15:00:00,15:00:00,y,6\n"
                       "r1,10:00:00,10:00:00,p1,1\n"),
    "stops.txt": ("stop_id,stop_name,stop_lat,stop_lon,location_type,parent_station\n"
                  "x,X,0,0,0,\ny,Y,0,0,0,\np1,Platform,0,0,0,40001\n40001,Station,41.9,-87.6,1,\n"),
    "shapes.txt": ("shape_id,shape_pt_lat,shape_pt_lon,shape_pt_sequence\n"
                   "t,41.0,-87.0,2\nt,40.0,-87.0,1\nt,42.0,-87.0,10\n"),
}


@pytest.fixture
def feed(tmp_path):
    path = tmp_path / "gtfs.zip"
    with zipfile.ZipFile(path, "w") as zf:
        for name, text in FILES.items():
            zf.writestr(name, text)
    return schedule.Feed(path)


def test_parse_time_past_midnight():
    assert schedule.parse_time("25:10:05") == 25 * 3600 + 605


def test_calendar_exceptions_apply(feed):
    assert feed.services_on(date(2026, 12, 2)) == {"SA"}
    assert feed.services_on(date(2026, 12, 9)) == {"WD"}


def test_typical_weekday_skips_exception_dates(feed):
    assert feed.typical_weekday() == date(2026, 12, 9)


def test_weekday_service(feed):
    service = schedule.weekday_service(feed, date(2026, 12, 9))
    assert service["bus"]["9"] == {"trips": 2, "hours": 2.0, "midday_headway": 240}
    assert service["stations"]["40001"]["lines"] == {"Red"}
    # Shape points are ordered by sequence number, and the collinear one is dropped.
    assert service["shapes"] == [{"line": "Red", "points": [(-87.0, 40.0), (-87.0, 42.0)]}]
