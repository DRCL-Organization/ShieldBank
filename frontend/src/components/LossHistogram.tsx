import { useRef, useState, type PointerEvent } from 'react'

import { formatLei, plural } from '../lib/format'
import { useElementWidth } from '../lib/useElementWidth'

const HEIGHT = 260
const TOP = 44
const BOTTOM = 28
const BAR_GAP = 2

interface LossHistogramProps {
  edges: number[]
  counts: number[]
  var95: number
  var99: number
  horizonDays: number
}

function rangeLabel(from: number, to: number): string {
  if (to <= 0) {
    return `Câștig între ${formatLei(-to)} și ${formatLei(-from)}`
  }
  if (from >= 0) {
    return `Pierdere între ${formatLei(from)} și ${formatLei(to)}`
  }
  return `Între un câștig de ${formatLei(-from)} și o pierdere de ${formatLei(to)}`
}

export function LossHistogram({ edges, counts, var95, var99, horizonDays }: LossHistogramProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const width = useElementWidth(containerRef)
  const [activeBin, setActiveBin] = useState<number | null>(null)

  const min = edges[0]
  const max = edges[edges.length - 1]
  const maxCount = Math.max(...counts)
  const xOf = (value: number) => ((value - min) / (max - min)) * width
  const yOf = (count: number) => TOP + (1 - count / maxCount) * (HEIGHT - TOP - BOTTOM)
  const baseline = HEIGHT - BOTTOM

  function pickBin(event: PointerEvent<SVGSVGElement>) {
    const left = event.currentTarget.getBoundingClientRect().left
    const value = min + ((event.clientX - left) / width) * (max - min)
    const index = Math.floor(((value - min) / (max - min)) * counts.length)
    setActiveBin(index >= 0 && index < counts.length ? index : null)
  }

  const markers = [
    { label: 'VaR 95%', value: var95, labelY: 14 },
    { label: 'VaR 99%', value: var99, labelY: 32 },
  ]

  return (
    <div>
      <p aria-live="polite" className="min-h-6 text-label text-muted">
        {activeBin === null
          ? 'Treci cu mouse-ul peste o bară sau atinge-o ca să vezi câte scenarii au căzut în ea.'
          : `${rangeLabel(edges[activeBin], edges[activeBin + 1])}: ${plural(counts[activeBin], 'scenariu', 'scenarii')}`}
      </p>
      <div ref={containerRef} className="mt-4">
        {width > 0 && (
          <svg
            width={width}
            height={HEIGHT}
            role="img"
            aria-label={`Distribuția pierderilor în ${horizonDays} de zile. VaR 95%: ${formatLei(var95)}. VaR 99%: ${formatLei(var99)}.`}
            onPointerMove={pickBin}
            onPointerDown={pickBin}
            onPointerLeave={() => setActiveBin(null)}
            className="block touch-pan-y overflow-visible"
          >
            {counts.map((count, index) => {
              const x = xOf(edges[index])
              const barWidth = Math.max(1, xOf(edges[index + 1]) - x - BAR_GAP)
              const y = yOf(count)
              const tail = edges[index] >= var99
              const fill =
                index === activeBin ? 'fill-muted' : tail ? 'fill-bad' : 'fill-primary-hover'
              return (
                <rect
                  key={index}
                  x={x + BAR_GAP / 2}
                  y={y}
                  width={barWidth}
                  height={Math.max(0, baseline - y)}
                  className={fill}
                />
              )
            })}

            <line x1={0} x2={width} y1={baseline} y2={baseline} className="stroke-line" />

            {markers.map((marker) => {
              const x = xOf(marker.value)
              const anchor = x > width - 80 ? 'end' : 'start'
              return (
                <g key={marker.label}>
                  <line
                    x1={x}
                    x2={x}
                    y1={marker.labelY + 6}
                    y2={baseline}
                    className="stroke-primary"
                    strokeDasharray="3 3"
                  />
                  <text
                    x={anchor === 'start' ? x + 6 : x - 6}
                    y={marker.labelY}
                    textAnchor={anchor}
                    className="fill-primary text-label font-semibold"
                  >
                    {marker.label}
                  </text>
                </g>
              )
            })}

            <text x={0} y={HEIGHT - 6} className="fill-muted text-label">
              {formatLei(min)}
            </text>
            {min < 0 && max > 0 && (
              <text x={xOf(0)} y={HEIGHT - 6} textAnchor="middle" className="fill-muted text-label">
                0
              </text>
            )}
            <text x={width} y={HEIGHT - 6} textAnchor="end" className="fill-muted text-label">
              {formatLei(max)}
            </text>
          </svg>
        )}
      </div>
      <p className="mt-3 text-label text-muted">
        Pierderea în {horizonDays} de zile, în RON. Valorile negative sunt câștiguri. Barele roșii
        sunt cel mai rău 1% din scenarii.
      </p>
    </div>
  )
}
