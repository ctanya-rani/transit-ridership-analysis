'use client'

import { useState, type KeyboardEvent, type PointerEvent } from 'react'
import { DAY_LABEL, pct, type DayType, type Month } from '@/lib/data'
import { useWidth } from '@/lib/useWidth'

const DAYS: DayType[] = ['W', 'A', 'U']
const HEIGHT = 250
const PAD = { top: 12, right: 8, bottom: 26, left: 42 }
const MAX = 1.2
const monthName = (m: string) =>
  new Date(`${m}-15T12:00:00Z`).toLocaleDateString('en-US', { month: 'long', year: 'numeric', timeZone: 'UTC' })

export default function TrendChart({ title, months }: { title: string; months: Month[] }) {
  const [ref, width] = useWidth<HTMLDivElement>(480)
  const [picked, setPicked] = useState<number | null>(null)
  const index = picked ?? months.length - 1
  const plotW = width - PAD.left - PAD.right
  const plotH = HEIGHT - PAD.top - PAD.bottom
  const x = (i: number) => PAD.left + (plotW * i) / (months.length - 1)
  const y = (v: number) => PAD.top + plotH * (1 - v / MAX)
  const path = (d: DayType) =>
    months.map((m, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(Math.min(m[d], MAX)).toFixed(1)}`).join('')

  const onMove = (e: PointerEvent<SVGSVGElement>) => {
    const left = e.clientX - e.currentTarget.getBoundingClientRect().left - PAD.left
    setPicked(Math.max(0, Math.min(months.length - 1, Math.round((left / plotW) * (months.length - 1)))))
  }
  const onKey = (e: KeyboardEvent) => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key]
    if (!step) return
    e.preventDefault()
    setPicked(Math.max(0, Math.min(months.length - 1, index + step)))
  }

  return (
    <figure className="trend" ref={ref}>
      <figcaption>
        <h3>{title}</h3>
        <p className="readout" aria-live="polite">
          <span>{monthName(months[index].month)}</span>
          {DAYS.map((d) => (
            <span key={d} className={`key key-${d}`}>{DAY_LABEL[d]} <b>{pct(months[index][d])}</b></span>
          ))}
        </p>
      </figcaption>
      <svg
        width={width} height={HEIGHT} role="img" tabIndex={0}
        aria-label={`${title}: monthly rides as a share of the same month in 2019. Use the left and right arrow keys to read each month.`}
        onPointerMove={onMove} onPointerLeave={() => setPicked(null)} onKeyDown={onKey}
      >
        {[0, 0.25, 0.5, 0.75, 1].map((v) => (
          <g key={v}>
            <line className={v === 1 ? 'rule-base' : 'rule'} x1={PAD.left} x2={width - PAD.right} y1={y(v)} y2={y(v)} />
            <text className="tick" x={PAD.left - 8} y={y(v) + 4} textAnchor="end">{pct(v)}</text>
          </g>
        ))}
        {months.map((m, i) => m.month.endsWith('-01') && (
          <text key={m.month} className="tick" x={x(i)} y={HEIGHT - 8}>{m.month.slice(0, 4)}</text>
        ))}
        {DAYS.map((d) => <path key={d} className={`line line-${d}`} d={path(d)} />)}
        <line className="cursor" x1={x(index)} x2={x(index)} y1={PAD.top} y2={PAD.top + plotH} />
        {DAYS.map((d) => (
          <circle key={d} className={`dot dot-${d}`} cx={x(index)} cy={y(Math.min(months[index][d], MAX))} r={4} />
        ))}
      </svg>
    </figure>
  )
}
