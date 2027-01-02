# Chicago's weekends are back on transit. Its weekdays aren't.

A data story about which L stations and bus routes got their riders back since
2019, built from Chicago Transit Authority (CTA) daily ridership and the
current GTFS timetable.

**Live site: [chicago-ridership.vercel.app](https://chicago-ridership.vercel.app)**

[![The page's headline figures](docs/screenshot.png)](https://chicago-ridership.vercel.app)

## Findings (January–October 2026 vs the same months of 2019)

| | Weekday | Saturday | Sunday |
|---|---|---|---|
| Bus | 84% | 100% | 106% |
| L trains | 64% | 90% | 92% |

- 2 of 142 comparable L stations match their 2019 weekday entries. On Saturdays, 40 do.
- The Blue Line's Forest Park branch kept 48% of its weekday entries, and has the seven hardest-hit stations.
- 13 bus routes are in the busiest third by boardings per service hour, yet run
  every 12 minutes or worse at midday.

## How it works

```
Chicago Data Portal (daily rides) ─┐
                                   ├─ Python, standard library only ─ site.json ─ Next.js static page
CTA GTFS feed (timetable) ─────────┘
```

| File | Job |
|---|---|
| `src/transit_analytics/fetch.py` | Downloads both ridership datasets and the schedule |
| `src/transit_analytics/ridership.py` | De-duplicates, averages by day type, finds closed stations |
| `src/transit_analytics/schedule.py` | Streams about 6M stop times into service hours and midday headways |
| `src/transit_analytics/build.py` | Joins the two and writes `web/data/site.json` |
| `web/` | The page. Prerendered, with no backend and no environment variables |

## Decisions worth knowing

- **Same months, same day type.** CTA labels each date weekday, Saturday or
  Sunday/holiday. Averages are only compared within a type, over the same months.
- **Closed stations are excluded, not scored.** State/Lake recorded almost no
  entries in 2026. Ranking it as a 99.8% loss would be wrong, so any station
  with no riders on more than 2% of days in either period is dropped.
- **Duplicates are removed.** The L dataset repeats 618 station-days from summer 2011.
- **Midday headway** is four hours divided by the number of buses at the route's
  best-served stop in one direction, so short-turn trips count where they run.
- **The prose is tested.** `tests/test_site_data.py` fails if refreshed data
  no longer supports what the page says.

Limits are listed on the page itself: entries aren't trips, boardings per hour
isn't crowding, and route changes since 2019 aren't adjusted for.

## Run it

```bash
pip install -e . pytest
python -m transit_analytics all    # about 200 MB of downloads into data/raw/
python -m pytest

cd web && npm install && npm run dev
```

The generated `site.json` is committed, so the page runs without the download.
Vercel builds `web/` and redeploys the live site on every push to the default branch.

Data provided by Chicago Transit Authority. Independent project, not affiliated
with or endorsed by CTA.
