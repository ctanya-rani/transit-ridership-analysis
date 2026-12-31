'use client'

import { useState } from 'react'
import { SLOW_HEADWAY, busyButInfrequent, busyCutoff, num, pct, type Route } from '@/lib/data'
import { useWidth } from '@/lib/useWidth'

const PAD = { top: 26, right: 14, bottom: 44, left: 34 }
const X = { min: 5, max: 31 }
const Y = { min: 10, max: 55 }

export default function BusScatter({ routes, average }: { routes: Route[]; average: number }) {
  const [ref, width] = useWidth<HTMLDivElement>(720)
  const [picked, setPicked] = useState('21')
  const height = width < 520 ? 380 : 460
  const shown = routes.filter((r) => r.headway !== null)
  const flagged = new Set(busyButInfrequent(routes).map((r) => r.id))
  const cutoff = busyCutoff(routes)
  const x = (v: number) => PAD.left + ((v - X.min) / (X.max - X.min)) * (width - PAD.left - PAD.right)
  const y = (v: number) => PAD.top + (1 - (v - Y.min) / (Y.max - Y.min)) * (height - PAD.top - PAD.bottom)
  const route = shown.find((r) => r.id === picked)!
  const ordered = [...shown].sort((a, b) => Number(a.id === picked) - Number(b.id === picked))

  return (
    <div className="scatter" ref={ref}>
      <div className="scatter-head">
        <label className="picker">
          Route
          <select value={picked} onChange={(e) => setPicked(e.target.value)}>
            {[...shown].sort((a, b) => a.id.localeCompare(b.id, 'en', { numeric: true })).map((r) => (
              <option key={r.id} value={r.id}>{r.id} {r.name}</option>
            ))}
          </select>
        </label>
        <p className="readout" aria-live="polite">
          <span><b>{num(route.weekday)}</b> weekday boardings</span>
          <span><b>{route.per_hour.toFixed(1)}</b> per service hour</span>
          <span>every <b>{Math.round(route.headway!)}</b> min at midday</span>
          {route.recovery.W !== undefined && <span><b>{pct(route.recovery.W)}</b> of 2019</span>}
        </p>
      </div>
      <svg width={width} height={height} role="img"
        aria-label="Bus routes by midday gap and weekday boardings per service hour. Use the route menu to read each route.">
        <rect className="zone" x={x(SLOW_HEADWAY)} y={PAD.top} width={width - PAD.right - x(SLOW_HEADWAY)} height={y(cutoff) - PAD.top} />
        <text className="zone-label" x={width - PAD.right - 8} y={PAD.top + 18} textAnchor="end">Busy buses, long gaps</text>
        {[10, 20, 30, 40, 50].map((v) => (
          <g key={v}>
            <line className="rule" x1={PAD.left} x2={width - PAD.right} y1={y(v)} y2={y(v)} />
            <text className="tick" x={PAD.left - 8} y={y(v) + 4} textAnchor="end">{v}</text>
          </g>
        ))}
        {[6, 12, 18, 24, 30].map((v) => (
          <text key={v} className="tick" x={x(v)} y={height - 24} textAnchor="middle">{v}</text>
        ))}
        <text className="axis-title" x={PAD.left - 26} y={12}>Weekday boardings per service hour</text>
        <text className="axis-title" x={width - PAD.right} y={height - 5} textAnchor="end">Minutes between midday buses</text>
        <line className="average" x1={PAD.left} x2={width - PAD.right} y1={y(average)} y2={y(average)} />
        <text className="tick" x={width - PAD.right} y={y(average) - 6} textAnchor="end">Average {average}</text>
        {ordered.map((r) => (
          <circle key={r.id} cx={x(r.headway!)} cy={y(r.per_hour)} r={3 + Math.sqrt(r.weekday) / 16}
            className={`route${flagged.has(r.id) ? ' flagged' : ''}${r.id === picked ? ' picked' : ''}`}
            onPointerEnter={() => setPicked(r.id)} onClick={() => setPicked(r.id)} />
        ))}
      </svg>
    </div>
  )
}
