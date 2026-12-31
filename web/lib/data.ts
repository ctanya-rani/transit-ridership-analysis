import json from '@/data/site.json'

export type DayType = 'W' | 'A' | 'U'
export type ByDay = Partial<Record<DayType, number>>

export interface Station {
  id: string
  name: string
  lines: string[]
  lat: number
  lon: number
  before: ByDay
  after: ByDay
  recovery: ByDay
}

export interface Route {
  id: string
  name: string
  weekday: number
  trips: number
  hours: number
  per_hour: number
  headway: number | null
  recovery: ByDay
}

export interface Month extends Record<DayType, number> {
  month: string
}

interface Mode {
  before: Record<DayType, number>
  after: Record<DayType, number>
  recovery: Record<DayType, number>
  monthly: Month[]
}

export interface Shape {
  line: string
  points: [number, number][]
}

export interface SiteData {
  meta: {
    built: string
    base_year: number
    year: number
    through_month: number
    service_day: string
    rows: number
    duplicates_dropped: number
    excluded_stations: string[]
  }
  rail: Mode
  bus: Mode & { per_hour: number }
  forest_park_branch: { stations: string[]; recovery: number }
  stations: Station[]
  routes: Route[]
  line_colors: Record<string, string>
  shapes: Shape[]
}

export const data = json as unknown as SiteData

export const DAY_LABEL: Record<DayType, string> = {
  W: 'Weekday',
  A: 'Saturday',
  U: 'Sunday',
}

export const LINE_NAME: Record<string, string> = {
  Red: 'Red', Blue: 'Blue', Brn: 'Brown', G: 'Green',
  Org: 'Orange', P: 'Purple', Pink: 'Pink', Y: 'Yellow',
}

export const pct = (share: number) => `${Math.round(share * 100)}%`
export const num = (n: number) => n.toLocaleString('en-US')
export const thousands = (n: number) => `${num(Math.round(n / 1000))},000`

export const SLOW_HEADWAY = 12

/** Routes in the busiest third per service hour that still run every 12+ minutes at midday. */
export function busyButInfrequent(routes: Route[]): Route[] {
  const regular = routes.filter((r) => r.headway !== null)
  const cutoff = busyCutoff(routes)
  return regular
    .filter((r) => r.per_hour >= cutoff && r.headway! >= SLOW_HEADWAY)
    .sort((a, b) => b.weekday - a.weekday)
}

export function busyCutoff(routes: Route[]): number {
  const values = routes.filter((r) => r.headway !== null).map((r) => r.per_hour).sort((a, b) => b - a)
  return values[Math.floor(values.length / 3)]
}
