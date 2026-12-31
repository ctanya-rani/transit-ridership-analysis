import BusScatter from '@/components/BusScatter'
import RecoveryMap from '@/components/RecoveryMap'
import TrendChart from '@/components/TrendChart'
import {
  DAY_LABEL, SLOW_HEADWAY, busyButInfrequent, busyCutoff, data, num, pct, thousands, type DayType,
} from '@/lib/data'

const REPO = 'https://github.com/ctanya-rani/transit-ridership-analysis'
const DAYS: DayType[] = ['W', 'A', 'U']

export default function Page() {
  const { meta, rail, bus, stations, routes, shapes, forest_park_branch: branch } = data
  const lastMonth = new Date(Date.UTC(meta.year, meta.through_month - 1, 15))
    .toLocaleDateString('en-US', { month: 'long', timeZone: 'UTC' })
  const period = `January–${lastMonth} ${meta.year}`
  const serviceDay = new Date(`${meta.service_day}T12:00:00Z`)
    .toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric', timeZone: 'UTC' })
  const lost = rail.before.W - rail.after.W
  const full = (d: DayType) => stations.filter((s) => (s.recovery[d] ?? 0) >= 1).length
  const candidates = busyButInfrequent(routes)

  return (
    <main>
      <header>
        <h1>Chicago&rsquo;s weekends are back on transit. Its weekdays aren&rsquo;t.</h1>
        <p className="standfirst">
          Saturday bus ridership has returned to its {meta.base_year} level. Weekday ridership on the L
          is still at {pct(rail.recovery.W)}, about {thousands(lost)} fewer station entries every weekday.
        </p>
        <p className="byline">
          Analysis by Tanya Rani. CTA data through {lastMonth} {meta.year}. <a href={REPO}>Code and method</a>
        </p>
      </header>

      <section aria-labelledby="gap">
        <table className="headline">
          <caption>Average daily rides, {period}, as a share of the same months in {meta.base_year}</caption>
          <thead>
            <tr><th scope="col"><span className="sr">Mode</span></th>{DAYS.map((d) => <th key={d} scope="col">{DAY_LABEL[d]}</th>)}</tr>
          </thead>
          <tbody>
            {([['Bus', bus], ['L trains', rail]] as const).map(([name, mode]) => (
              <tr key={name}>
                <th scope="row">{name}</th>
                {DAYS.map((d) => (
                  <td key={d} className={d === 'W' ? 'weekday' : 'weekend'}>
                    <strong>{pct(mode.recovery[d])}</strong>
                    <span>{num(mode.after[d])}<br />was {num(mode.before[d])}</span>
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>

        <h2 id="gap">Weekends pulled ahead of weekdays</h2>
        <p>
          Both systems lost most of their riders in spring 2020. On the L, weekends
          took the lead almost at once. On buses the two ran close until 2023, then split. The pattern
          fits fewer office commutes, though ridership counts alone can&rsquo;t show why someone stopped riding.
        </p>
        <div className="trends">
          <TrendChart title="Bus" months={bus.monthly} />
          <TrendChart title="L trains" months={rail.monthly} />
        </div>
        <p className="note">Each month is compared with the same month of {meta.base_year}. Sundays include holidays.</p>
      </section>

      <section aria-labelledby="stations">
        <h2 id="stations">Switch the map to Saturday and the L fills back in</h2>
        <p>
          On weekdays, {full('W')} of {stations.length} stations match {meta.base_year}. On Saturdays, {full('A')} do.
          The seven stations that lost the largest share of weekday riders are all on the Blue Line&rsquo;s Forest Park
          branch, whose {branch.stations.length} stations together kept {pct(branch.recovery)} of their entries.
        </p>
        <RecoveryMap stations={stations} shapes={shapes} />
      </section>

      <section aria-labelledby="buses">
        <h2 id="buses">Where I&rsquo;d look first for more buses</h2>
        <p>
          Dividing real boardings by scheduled service hours shows how hard each route works.
          The {candidates.length} highlighted routes are in the busiest third by this measure, with {busyCutoff(routes)} or
          more boardings an hour, yet run every {SLOW_HEADWAY} minutes or worse at midday.
        </p>
        <BusScatter routes={routes} average={bus.per_hour} />
        <div className="table-scroll" tabIndex={0} role="region" aria-label="Routes to look at first">
          <table className="routes">
            <thead>
              <tr><th scope="col">Route</th><th scope="col">Weekday boardings</th><th scope="col">Per service hour</th><th scope="col">Midday gap</th><th scope="col">Vs {meta.base_year}</th></tr>
            </thead>
            <tbody>
              {candidates.map((r) => (
                <tr key={r.id}>
                  <th scope="row"><b>{r.id}</b> {r.name}</th>
                  <td>{num(r.weekday)}</td><td>{r.per_hour.toFixed(1)}</td><td>{Math.round(r.headway!)} min</td>
                  <td>{r.recovery.W === undefined ? '–' : pct(r.recovery.W)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section aria-labelledby="limits" className="limits">
        <h2 id="limits">What these numbers can&rsquo;t tell you</h2>
        <ul>
          <li><b>L counts are entries, not trips.</b> They show where people got on, not which line they rode or where they got off.</li>
          <li><b>Busy isn&rsquo;t the same as crowded.</b> Boardings per hour ignores trip length and which stretch of a route is full, so the bus list is a place to start, not a service plan.</li>
          <li><b>The timetable is newer than the ridership.</b> Service hours come from the schedule for {serviceDay}; boardings are the {period} average.</li>
          <li><b>Route changes aren&rsquo;t adjusted for.</b> A bus route that was rerouted or shortened since {meta.base_year} can look like it gained or lost riders.</li>
          <li><b>Three stations are left out</b> because they were closed, or not yet open, in one of the two periods: {meta.excluded_stations.join(', ')}. Some of their riders will show up at neighboring stations.</li>
        </ul>
      </section>

      <footer>
        <p>
          Data provided by Chicago Transit Authority:{' '}
          <a href="https://data.cityofchicago.org/d/5neh-572f">L station entries</a>,{' '}
          <a href="https://data.cityofchicago.org/d/jyb9-n7fm">bus boardings</a> and{' '}
          <a href="https://www.transitchicago.com/developers/gtfs/">schedule</a>.
          This is an independent project, not affiliated with or endorsed by CTA.
        </p>
      </footer>
    </main>
  )
}
