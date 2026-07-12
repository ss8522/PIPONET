import type { DesignProject, FluidInfo, ProjectScale, RouteWaypoint } from './designApi'

interface Props {
  fluids: FluidInfo[]
  project: DesignProject | null
  waypoints: RouteWaypoint[]
  busy: boolean
  drawMode: boolean
  selectedIndex: number | null
  selectedSegment: number | null
  lengthKm: number | null
  onChange: (patch: Partial<DesignProject>) => void
  onImport: (file: File) => void
  onAnalyze: () => void
  onSave: () => void
  onClearRoute: () => void
  onReport: (format: 'markdown' | 'html') => void
  onToggleDraw: () => void
  onSelectWaypoint: (i: number | null) => void
  onSelectSegment: (i: number | null) => void
  onDeleteSelected: () => void
  onUndoLast: () => void
}

const SCALE_LABEL: Record<ProjectScale, string> = {
  transmission: 'Transmission (km)',
  distribution: 'Distribution (m–km)',
  household: 'Household / building (m)',
}

export function DesignPanel({
  fluids,
  project,
  waypoints,
  busy,
  drawMode,
  selectedIndex,
  selectedSegment,
  lengthKm,
  onChange,
  onImport,
  onAnalyze,
  onSave,
  onClearRoute,
  onReport,
  onToggleDraw,
  onSelectWaypoint,
  onSelectSegment,
  onDeleteSelected,
  onUndoLast,
}: Props) {
  waypoints = waypoints ?? []
  if (!project) {
    return (
      <aside className="side workbench-side">
        <section className="card">
          <p className="empty">Creating design project…</p>
        </section>
      </aside>
    )
  }

  const fluid = fluids.find((f) => f.id === project.medium)
  const scale = project.scale ?? 'transmission'
  const lengthM = lengthKm != null ? lengthKm * 1000 : null
  const flowLpm = project.flow_m3s * 60000

  return (
    <aside className="side workbench-side">
      <section className="card">
        <h2>Project</h2>
        <p className="meta">
          <span className="ent-badge live">{SCALE_LABEL[scale]}</span>
        </p>
        <div className="btn-row">
          <button type="button" className="btn primary" disabled={busy} onClick={onSave}>
            Save project
          </button>
          <button type="button" className="btn ghost" disabled={busy} onClick={onAnalyze}>
            {busy ? 'Solving…' : 'Analyze'}
          </button>
        </div>
      </section>

      <section className="card">
        <h2>Outline</h2>
        <ul className="outline-tree">
          <li className="tree-root">{project.name}</li>
          <li className="tree-branch">Geometry</li>
          {waypoints.map((w, i) => (
            <li key={`${w.lon}-${w.lat}-${i}`}>
              <button
                type="button"
                className={`tree-node ${selectedIndex === i ? 'selected' : ''}`}
                onClick={() => onSelectWaypoint(i)}
              >
                WP{i + 1}
                <span>{w.label ?? `${w.lat.toFixed(5)}, ${w.lon.toFixed(5)}`}</span>
              </button>
            </li>
          ))}
          <li className="tree-branch">Hydraulics</li>
          {(project.hydraulics?.segments ?? []).map((s, i) => (
            <li key={s.segment_id}>
              <button
                type="button"
                className={`tree-node ${selectedSegment === i ? 'selected' : ''}`}
                onClick={() => {
                  onSelectSegment(i)
                  onSelectWaypoint(null)
                }}
              >
                Seg {i + 1}
                <span>
                  Δh {s.head_loss_m.toFixed(scale === 'household' ? 3 : 1)} m ·{' '}
                  {scale === 'household' || scale === 'distribution'
                    ? `${s.length_m.toFixed(1)} m`
                    : `${(s.length_m / 1000).toFixed(2)} km`}
                </span>
              </button>
            </li>
          ))}
        </ul>
      </section>

      <section className="card">
        <h2>Tools</h2>
        <div className="btn-row">
          <button
            type="button"
            className={`btn ${drawMode ? 'primary' : 'ghost'}`}
            onClick={onToggleDraw}
          >
            {drawMode ? 'Draw ON' : 'Draw'}
          </button>
          <button type="button" className="btn ghost" onClick={onUndoLast}>
            Undo
          </button>
          <button type="button" className="btn ghost" onClick={onDeleteSelected}>
            Delete
          </button>
        </div>
        <label className="file-btn">
          Import GeoJSON / KML / DXF
          <input
            type="file"
            accept=".geojson,.json,.kml,.dxf"
            onChange={(e) => {
              const f = e.target.files?.[0]
              if (f) onImport(f)
              e.target.value = ''
            }}
          />
        </label>
        <div className="btn-row">
          <button type="button" className="btn ghost" onClick={onClearRoute}>
            Clear
          </button>
        </div>
        <p className="meta">
          {waypoints.length} nodes
          {lengthM != null
            ? scale === 'household' || (lengthM < 2000 && scale !== 'transmission')
              ? ` · ${lengthM.toFixed(1)} m`
              : ` · ${(lengthM / 1000).toFixed(2)} km`
            : ''}
        </p>
        {scale === 'household' && (
          <p className="hint">Draw short runs around the house footprint — zoom is tight for meter-scale work.</p>
        )}
      </section>

      <section className="card">
        <h2>Properties</h2>
        <label className="field">
          <span>Name</span>
          <input value={project.name} onChange={(e) => onChange({ name: e.target.value })} />
        </label>
        <label className="field">
          <span>Scale</span>
          <select
            value={scale}
            onChange={(e) => onChange({ scale: e.target.value as ProjectScale })}
          >
            <option value="transmission">Transmission (long pipeline)</option>
            <option value="distribution">Distribution (neighborhood)</option>
            <option value="household">Household / building</option>
          </select>
        </label>
        <label className="field">
          <span>Fluid</span>
          <select
            value={project.medium}
            onChange={(e) => onChange({ medium: e.target.value as DesignProject['medium'] })}
          >
            {fluids.map((f) => (
              <option key={f.id} value={f.id}>
                {f.label}
              </option>
            ))}
          </select>
        </label>
        {fluid && (
          <p className="hint">
            ρ={fluid.density_kg_m3} · ν={fluid.kin_visc_m2s.toExponential(1)} · V∈[
            {fluid.velocity_min_m_s}–{fluid.velocity_max_m_s}] m/s
          </p>
        )}
        {scale === 'household' ? (
          <label className="field">
            <span>Q (L/min)</span>
            <input
              type="number"
              step="0.5"
              value={Number(flowLpm.toFixed(1))}
              onChange={(e) => onChange({ flow_m3s: Number(e.target.value) / 60000 })}
            />
          </label>
        ) : (
          <label className="field">
            <span>Q (m³/s)</span>
            <input
              type="number"
              step="0.001"
              value={project.flow_m3s}
              onChange={(e) => onChange({ flow_m3s: Number(e.target.value) })}
            />
          </label>
        )}
        <label className="field">
          <span>P (bar)</span>
          <input
            type="number"
            step="0.1"
            value={project.pressure_pa / 1e5}
            onChange={(e) => onChange({ pressure_pa: Number(e.target.value) * 1e5 })}
          />
        </label>
        <label className="field">
          <span>T (°C)</span>
          <input
            type="number"
            step="1"
            value={project.temperature_k - 273.15}
            onChange={(e) => onChange({ temperature_k: Number(e.target.value) + 273.15 })}
          />
        </label>
        <label className="field">
          <span>Life (y)</span>
          <input
            type="number"
            value={project.lifetime_years}
            onChange={(e) => onChange({ lifetime_years: Number(e.target.value) })}
          />
        </label>
        <label className="field">
          <span>Budget</span>
          <select
            value={project.budget_tier}
            onChange={(e) =>
              onChange({ budget_tier: e.target.value as DesignProject['budget_tier'] })
            }
          >
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
          </select>
        </label>
      </section>

      {project.diameter && (
        <section className="card">
          <h2>Pipe size</h2>
          <p className="meta">
            NPS {project.diameter.nominal_size_in ?? '—'} in
            {project.diameter.schedule ? ` · ${project.diameter.schedule}` : ''}
            {project.diameter.sdr ? ` · ${project.diameter.sdr}` : ''}
            <br />
            ID {(project.diameter.inner_diameter_m * 1000).toFixed(1)} mm · V{' '}
            {project.diameter.velocity_m_s.toFixed(2)} m/s
          </p>
        </section>
      )}

      {selectedIndex != null && waypoints[selectedIndex] && (
        <section className="card">
          <h2>Selected WP{selectedIndex + 1}</h2>
          <p className="meta">
            {waypoints[selectedIndex].label ?? 'Waypoint'}
            <br />
            Lon {waypoints[selectedIndex].lon.toFixed(5)}
            <br />
            Lat {waypoints[selectedIndex].lat.toFixed(5)}
            <br />
            Elev{' '}
            {waypoints[selectedIndex].elev_m != null
              ? `${waypoints[selectedIndex].elev_m!.toFixed(1)} m`
              : '—'}
          </p>
        </section>
      )}

      <section className="card">
        <h2>Export</h2>
        <div className="btn-row">
          <button type="button" className="btn ghost" onClick={() => onReport('markdown')}>
            Report MD
          </button>
          <button type="button" className="btn ghost" onClick={() => onReport('html')}>
            Report HTML
          </button>
        </div>
      </section>
    </aside>
  )
}
