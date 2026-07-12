import { useEffect, useMemo, useState, type MouseEvent } from 'react'
import type { DesignProject, SegmentHydraulics } from './designApi'

interface Props {
  project: DesignProject | null
  selectedSegment: number | null
  onSelectSegment: (index: number | null) => void
  focusTab?: Tab
}

type Tab = 'summary' | 'table' | 'charts' | 'materials'

export function ResultsDock({ project, selectedSegment, onSelectSegment, focusTab }: Props) {
  const [tab, setTab] = useState<Tab>(focusTab ?? 'summary')
  useEffect(() => {
    if (focusTab) setTab(focusTab)
  }, [focusTab])
  const hydro = project?.hydraulics
  const segs = hydro?.segments ?? []

  if (!project) return null

  return (
    <div className="results-dock">
      <div className="results-tabs">
        {(
          [
            ['summary', 'Summary'],
            ['table', 'Segment table'],
            ['charts', 'Charts'],
            ['materials', 'Materials'],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            className={tab === id ? 'active' : ''}
            onClick={() => setTab(id)}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="results-body">
        {tab === 'summary' && <SummaryPane project={project} />}
        {tab === 'table' && (
          <SegmentTable
            segments={segs}
            selected={selectedSegment}
            onSelect={onSelectSegment}
          />
        )}
        {tab === 'charts' && <ChartsPane project={project} selected={selectedSegment} />}
        {tab === 'materials' && <MaterialsPane project={project} />}
      </div>
    </div>
  )
}

function SummaryPane({ project }: { project: DesignProject }) {
  const h = project.hydraulics
  const d = project.diameter
  const e = project.elevation
  return (
    <div className="kpi-grid">
      <Kpi label="Length" value={h ? `${(h.total_length_m / 1000).toFixed(2)} km` : '—'} />
      <Kpi label="Head loss" value={h ? `${h.total_head_loss_m.toFixed(1)} m` : '—'} />
      <Kpi
        label="ΔP"
        value={h ? `${(h.total_pressure_drop_pa / 1e5).toFixed(2)} bar` : '—'}
      />
      <Kpi
        label="Velocity"
        value={d ? `${d.velocity_m_s.toFixed(2)} m/s` : '—'}
      />
      <Kpi
        label="ID / NPS"
        value={
          d
            ? `${(d.inner_diameter_m * 1000).toFixed(0)} mm / ${d.nominal_size_in ?? '—'}`
            : '—'
        }
      />
      <Kpi
        label="Elev range"
        value={e ? `${e.min_elev_m.toFixed(0)}–${e.max_elev_m.toFixed(0)} m` : '—'}
      />
      <Kpi label="Density" value={h ? `${h.density_kg_m3.toFixed(1)} kg/m³` : '—'} />
      <Kpi
        label="Top material"
        value={project.materials[0]?.name?.split('(')[0]?.trim() ?? '—'}
      />
      {(h?.warnings ?? []).map((w) => (
        <div key={w} className="kpi warn-kpi">
          {w}
        </div>
      ))}
    </div>
  )
}

function Kpi({ label, value }: { label: string; value: string }) {
  return (
    <div className="kpi">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  )
}

function SegmentTable({
  segments,
  selected,
  onSelect,
}: {
  segments: SegmentHydraulics[]
  selected: number | null
  onSelect: (i: number | null) => void
}) {
  if (!segments.length) {
    return <p className="empty">Run Analyze to populate segment results.</p>
  }
  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            <th>#</th>
            <th>Station (km)</th>
            <th>L (m)</th>
            <th>V (m/s)</th>
            <th>Re</th>
            <th>f</th>
            <th>Δh (m)</th>
            <th>ΣΔh (m)</th>
            <th>P end (bar)</th>
            <th>Slope %</th>
          </tr>
        </thead>
        <tbody>
          {segments.map((s, i) => (
            <tr
              key={s.segment_id}
              className={selected === i ? 'selected' : ''}
              onClick={() => onSelect(i)}
            >
              <td>{i + 1}</td>
              <td>
                {(s.station_start_m / 1000).toFixed(2)}–{(s.station_end_m / 1000).toFixed(2)}
              </td>
              <td>{s.length_m.toFixed(0)}</td>
              <td>{s.velocity_m_s.toFixed(2)}</td>
              <td>{s.reynolds.toExponential(2)}</td>
              <td>{s.friction_factor.toFixed(4)}</td>
              <td>{s.head_loss_m.toFixed(2)}</td>
              <td>{s.cumulative_head_loss_m.toFixed(2)}</td>
              <td>
                {s.pressure_end_pa != null ? (s.pressure_end_pa / 1e5).toFixed(2) : '—'}
              </td>
              <td>{s.slope_pct.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function ChartsPane({
  project,
  selected,
}: {
  project: DesignProject
  selected: number | null
}) {
  const elev = project.elevation
  const segs = project.hydraulics?.segments ?? []

  const elevSeries = useMemo(() => {
    if (!elev?.points.length) return []
    let dist = 0
    const out: { x: number; y: number }[] = []
    for (let i = 0; i < elev.points.length; i++) {
      const p = elev.points[i]
      if (i > 0) {
        const a = elev.points[i - 1]
        const dlon = ((p.lon - a.lon) * Math.PI) / 180
        const dlat = ((p.lat - a.lat) * Math.PI) / 180
        const lat1 = (a.lat * Math.PI) / 180
        const lat2 = (p.lat * Math.PI) / 180
        const h =
          Math.sin(dlat / 2) ** 2 +
          Math.cos(lat1) * Math.cos(lat2) * Math.sin(dlon / 2) ** 2
        dist += 2 * 6371000 * Math.asin(Math.min(1, Math.sqrt(h)))
      }
      if (p.elev_m != null) out.push({ x: dist / 1000, y: p.elev_m })
    }
    return out
  }, [elev])

  const headSeries = segs.map((s) => ({
    x: s.station_end_m / 1000,
    y: s.cumulative_head_loss_m,
  }))
  const pressSeries = segs
    .filter((s) => s.pressure_end_pa != null)
    .map((s) => ({ x: s.station_end_m / 1000, y: (s.pressure_end_pa as number) / 1e5 }))

  return (
    <div className="charts-grid">
      <InteractiveChart
        title="Elevation (m) vs station (km)"
        series={elevSeries}
        color="#475569"
        highlightX={
          selected != null && segs[selected]
            ? segs[selected].station_end_m / 1000
            : null
        }
      />
      <InteractiveChart
        title="Cumulative head loss (m)"
        series={headSeries}
        color="#64748b"
        highlightX={
          selected != null && segs[selected]
            ? segs[selected].station_end_m / 1000
            : null
        }
      />
      <InteractiveChart
        title="Pressure (bar) along route"
        series={pressSeries}
        color="#6d28d9"
        highlightX={
          selected != null && segs[selected]
            ? segs[selected].station_end_m / 1000
            : null
        }
      />
    </div>
  )
}

function InteractiveChart({
  title,
  series,
  color,
  highlightX,
}: {
  title: string
  series: { x: number; y: number }[]
  color: string
  highlightX: number | null
}) {
  const [hover, setHover] = useState<{ x: number; y: number } | null>(null)
  const w = 320
  const h = 120
  const pad = 28

  if (series.length < 2) {
    return (
      <div className="chart-card">
        <h3>{title}</h3>
        <p className="empty">No data yet</p>
      </div>
    )
  }

  const xs = series.map((p) => p.x)
  const ys = series.map((p) => p.y)
  const minX = Math.min(...xs)
  const maxX = Math.max(...xs)
  const minY = Math.min(...ys)
  const maxY = Math.max(...ys)
  const spanX = Math.max(1e-6, maxX - minX)
  const spanY = Math.max(1e-6, maxY - minY)

  const sx = (x: number) => pad + ((x - minX) / spanX) * (w - pad * 2)
  const sy = (y: number) => h - pad - ((y - minY) / spanY) * (h - pad * 2)
  const poly = series.map((p) => `${sx(p.x)},${sy(p.y)}`).join(' ')

  const onMove = (e: MouseEvent<SVGSVGElement>) => {
    const rect = e.currentTarget.getBoundingClientRect()
    const px = ((e.clientX - rect.left) / rect.width) * w
    const xVal = minX + ((px - pad) / (w - pad * 2)) * spanX
    let best = series[0]
    let bestD = Infinity
    for (const p of series) {
      const d = Math.abs(p.x - xVal)
      if (d < bestD) {
        bestD = d
        best = p
      }
    }
    setHover(best)
  }

  return (
    <div className="chart-card">
      <h3>{title}</h3>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        className="interactive-chart"
        onMouseMove={onMove}
        onMouseLeave={() => setHover(null)}
      >
        <polyline fill="none" stroke={color} strokeWidth="2" points={poly} />
        {highlightX != null && (
          <line
            x1={sx(highlightX)}
            x2={sx(highlightX)}
            y1={pad / 2}
            y2={h - pad / 2}
            stroke="#1c1f24"
            strokeDasharray="3 3"
            opacity={0.5}
          />
        )}
        {hover && (
          <>
            <circle cx={sx(hover.x)} cy={sy(hover.y)} r={4} fill={color} />
            <text x={sx(hover.x) + 6} y={sy(hover.y) - 6} fill="#111827" fontSize="11" fontWeight="600">
              {hover.x.toFixed(2)} km, {hover.y.toFixed(2)}
            </text>
          </>
        )}
        <text x={pad} y={14} fill="#4b5563" fontSize="10" fontWeight="600">
          {maxY.toFixed(1)}
        </text>
        <text x={pad} y={h - 8} fill="#4b5563" fontSize="10" fontWeight="600">
          {minY.toFixed(1)}
        </text>
      </svg>
    </div>
  )
}

function MaterialsPane({ project }: { project: DesignProject }) {
  if (!project.materials.length) {
    return <p className="empty">Run Analyze for material recommendations.</p>
  }
  return (
    <div className="mat-grid">
      {project.materials.map((m, i) => (
        <div key={m.material_id} className={`mat-card ${i === 0 ? 'top' : ''}`}>
          <div className="mat-head">
            <strong>{m.name}</strong>
            <span className="score">{m.score}</span>
          </div>
          <p>
            Cost ×{m.relative_cost} · Life {m.expected_life_years}y · {m.corrosion_resistance}
          </p>
          <ul>
            {m.reasons.map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
          <p className="meta">{m.standards.join(' · ')}</p>
        </div>
      ))}
      {project.diameter && (
        <div className="mat-card">
          <div className="mat-head">
            <strong>Pipe size</strong>
          </div>
          <p>
            ID {(project.diameter.inner_diameter_m * 1000).toFixed(1)} mm · OD{' '}
            {(project.diameter.outer_diameter_m * 1000).toFixed(1)} mm · wall{' '}
            {(project.diameter.wall_thickness_m * 1000).toFixed(2)} mm
          </p>
          <p>
            {project.diameter.schedule || project.diameter.sdr} ·{' '}
            {project.diameter.weight_kg_per_m.toFixed(1)} kg/m
          </p>
          <ul>
            {project.diameter.notes.map((n) => (
              <li key={n}>{n}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
