'use client'

import { useMemo, useState } from 'react'
import { DAY_LABEL, LINE_NAME, num, pct, type DayType, type Shape, type Station } from '@/lib/data'
import { useWidth } from '@/lib/useWidth'

const DAYS: DayType[] = ['W', 'A', 'U']
const BINS = [
  { max: 0.45, label: 'Under 45%' },
  { max: 0.6, label: '45–60%' },
  { max: 0.8, label: '60–80%' },
  { max: 1, label: '80–100%' },
  { max: Infinity, label: '100% or more' },
]
const bin = (share: number) => BINS.findIndex((b) => share < b.max)
const LOOP = { west: -87.6435, east: -87.6215, south: 41.873, north: 41.8925 }
const LON_SCALE = Math.cos((41.88 * Math.PI) / 180)

interface Box { west: number; east: number; south: number; north: number }

function project(box: Box, width: number, pad: number) {
  const scale = (width - 2 * pad) / ((box.east - box.west) * LON_SCALE)
  return {
    height: (box.north - box.south) * scale + 2 * pad,
    x: (lon: number) => pad + (lon - box.west) * LON_SCALE * scale,
    y: (lat: number) => pad + (box.north - lat) * scale,
  }
}

const inLoop = (s: Station) =>
  s.lon > LOOP.west && s.lon < LOOP.east && s.lat > LOOP.south && s.lat < LOOP.north

function Panel({ box, width, stations, shapes, day, picked, onPick, label, inset }: {
  box: Box; width: number; stations: Station[]; shapes: Shape[]; day: DayType
  picked: string | null; onPick: (id: string) => void; label: string; inset?: boolean
}) {
  const p = project(box, width, 12)
  const radius = (s: Station) =>
    (inset ? 5 : 2.5) + Math.sqrt(s.after[day] ?? 0) / (inset ? 12 : 16) * Math.min(1, width / 420)
  const ordered = [...stations].sort((a, b) => Number(a.id === picked) - Number(b.id === picked)
    || (b.after[day] ?? 0) - (a.after[day] ?? 0))
  return (
    <svg className={inset ? 'map inset' : 'map'} width={width} height={p.height} role="img" aria-label={label}>
      {shapes.map((s, i) => (
        <polyline key={i} className="track" points={s.points.map(([lon, lat]) => `${p.x(lon).toFixed(1)},${p.y(lat).toFixed(1)}`).join(' ')} />
      ))}
      {!inset && (
        <rect className="loop-box" x={p.x(LOOP.west)} y={p.y(LOOP.north)}
          width={p.x(LOOP.east) - p.x(LOOP.west)} height={p.y(LOOP.south) - p.y(LOOP.north)} />
      )}
      {ordered.map((s) => s.recovery[day] !== undefined && (
        <circle key={s.id} cx={p.x(s.lon)} cy={p.y(s.lat)} r={radius(s)}
          className={`station bin-${bin(s.recovery[day]!)}${s.id === picked ? ' picked' : ''}`}
          onPointerEnter={() => onPick(s.id)} onClick={() => onPick(s.id)} />
      ))}
    </svg>
  )
}

export default function RecoveryMap({ stations, shapes }: { stations: Station[]; shapes: Shape[] }) {
  const [day, setDay] = useState<DayType>('W')
  const [picked, setPicked] = useState<string>('40390')
  const [ref, width] = useWidth<HTMLDivElement>(560)
  const [insetRef, insetWidth] = useWidth<HTMLDivElement>(300)
  const box = useMemo(() => {
    const points = shapes.flatMap((s) => s.points)
    const lon = points.map((q) => q[0]), lat = points.map((q) => q[1])
    return { west: Math.min(...lon), east: Math.max(...lon), south: Math.min(...lat), north: Math.max(...lat) }
  }, [shapes])
  const station = stations.find((s) => s.id === picked)!
  const counts = BINS.map((_, i) => stations.filter((s) => s.recovery[day] !== undefined && bin(s.recovery[day]!) === i).length)
  const shared = { shapes, day, picked, onPick: setPicked }

  return (
    <div className="map-layout">
      <fieldset className="days">
        <legend>Show</legend>
        {DAYS.map((d) => (
          <label key={d}>
            <input type="radio" name="day" checked={day === d} onChange={() => setDay(d)} />
            <span>{DAY_LABEL[d]}s</span>
          </label>
        ))}
      </fieldset>
      <div className="map-main" ref={ref}>
        <Panel {...shared} box={box} width={width} stations={stations}
          label={`Map of L stations by ${DAY_LABEL[day]} recovery. Use the station menu to read each station.`} />
      </div>
      <div className="map-side">
        <ul className="scale">
          {BINS.map((b, i) => (
            <li key={b.label}><i className={`swatch bin-${i}`} />{b.label}<b>{counts[i]}</b></li>
          ))}
        </ul>
        <p className="note">Share of 2019 entries, with the number of stations in each band. Bigger circles are busier today.</p>
        <label className="picker">
          Station
          <select value={picked} onChange={(e) => setPicked(e.target.value)}>
            {stations.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name.includes('(') ? s.name : `${s.name} (${s.lines.map((l) => LINE_NAME[l]).join('/')})`}
              </option>
            ))}
          </select>
        </label>
        <table className="station-table" aria-live="polite">
          <thead><tr><th>Entries per day</th><th>2019</th><th>2026</th><th>Share</th></tr></thead>
          <tbody>
            {DAYS.map((d) => (
              <tr key={d} className={d === day ? 'current' : undefined}>
                <th scope="row">{DAY_LABEL[d]}</th>
                <td>{num(station.before[d] ?? 0)}</td>
                <td>{num(station.after[d] ?? 0)}</td>
                <td>{station.recovery[d] === undefined ? '–' : pct(station.recovery[d]!)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="inset-wrap" ref={insetRef}>
          <h3>Downtown</h3>
          <Panel {...shared} inset box={LOOP} width={insetWidth} stations={stations.filter(inLoop)}
            label="Enlarged map of downtown stations" />
        </div>
      </div>
    </div>
  )
}
