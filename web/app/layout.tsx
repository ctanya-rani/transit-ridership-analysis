import type { Metadata } from 'next'
import type { ReactNode } from 'react'
import '@fontsource-variable/libre-franklin'
import './globals.css'

const title = "Chicago's weekends are back on transit. Its weekdays aren't."
const description =
  'Which L stations and bus routes got their riders back since 2019, from CTA daily ridership and the current timetable.'

export const metadata: Metadata = {
  title,
  description,
  openGraph: { title, description, type: 'article' },
  twitter: { card: 'summary', title, description },
}

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}
