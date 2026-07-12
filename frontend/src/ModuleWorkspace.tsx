import { useEffect, useMemo, useState, type ReactNode } from 'react'
import type { TwinState } from './api'
import type { DesignProject, FluidInfo } from './designApi'
import { reportUrl, softwareReportUrl, updateProject } from './designApi'
import {
  ackAlarm,
  fetchPlmOutputs,
  fetchAi,
  fetchAssets,
  fetchBom,
  fetchComponents,
  fetchEnterpriseHealth,
  fetchEnvironment,
  fetchScadaStatus,
  fetchSimulation,
  fetchStandards,
  listDesignProjects,
  loadLocalState,
  saveLocalState,
  type LocalEnterpriseState,
} from './enterpriseApi'
import { findSection, type NavSectionId } from './nav'
import {
  AI_TYPE_MAP,
  FLUID_ITEM_MAP,
  INTEGRATION_KEY_MAP,
  MATERIAL_TYPE_MAP,
  SCADA_PROTO_MAP,
  filterByType,
  subgroupTitle,
} from './subgroupContent'

interface Props {
  section: NavSectionId
  itemId: string | null
  fluids: FluidInfo[]
  project: DesignProject | null
  twin: TwinState | null
  connected: boolean
  onOpenDesigner: () => void
  onOpenTwin: () => void
  onAnalyze: () => void
  onRefreshTwin?: () => void
  onProjectPatched?: (p: DesignProject) => void
  onSelectProject?: (id: string) => void
  onCreateProject?: (opts: {
    name: string
    scale: 'transmission' | 'distribution' | 'household'
  }) => void | Promise<void>
}

export function ModuleWorkspace(props: Props) {
  const { section } = props
  switch (section) {
    case 'dashboard':
      return <DashboardView {...props} />
    case 'projects':
      return (
        <ProjectsView
          {...props}
          onSelectProject={props.onSelectProject}
          onCreateProject={props.onCreateProject}
        />
      )
    case 'fluids':
      return <FluidsView {...props} />
    case 'materials':
      return <MaterialsView {...props} />
    case 'environment':
      return <EnvironmentView {...props} />
    case 'hydraulics':
      return <HydraulicsView {...props} />
    case 'simulation':
      return <SimulationView {...props} />
    case 'scada':
      return <ScadaView {...props} />
    case 'alarms':
      return <AlarmsView {...props} />
    case 'ai':
      return <AiView {...props} />
    case 'assets':
      return <AssetsView {...props} />
    case 'operations':
      return <OperationsView {...props} />
    case 'twin':
      return <TwinDetailView {...props} />
    case 'construction':
      return <ConstructionView {...props} />
    case 'reports':
      return <ReportsView {...props} />
    case 'standards':
      return <StandardsView {...props} />
    case 'collaboration':
      return <CollaborationView {...props} />
    case 'security':
      return <SecurityView {...props} />
    case 'integrations':
      return <IntegrationsView {...props} />
    case 'admin':
      return <AdminView {...props} />
    case 'help':
      return <HelpView {...props} />
    case 'gis':
    case 'designer':
      // Routed by App to map workbench; fallback panel if reached
      return (
        <Shell title={subgroupTitle(section, props.itemId, findSection(section).label)} subtitle="Open map workbench tools">
          <div className="module-actions">
            <button type="button" className="btn primary" onClick={props.onOpenDesigner}>
              Open Designer / GIS
            </button>
          </div>
        </Shell>
      )
    default:
      return <DashboardView {...props} />
  }
}

function Shell({
  title,
  subtitle,
  children,
}: {
  title: string
  subtitle?: string
  children: ReactNode
}) {
  return (
    <div className="module-workspace">
      <header className="module-header">
        <div>
          <h2>{title}</h2>
          {subtitle && <p>{subtitle}</p>}
        </div>
        <span className="ent-badge live">Live</span>
      </header>
      {children}
    </div>
  )
}

function DashboardView({
  project,
  twin,
  connected,
  onOpenDesigner,
  onOpenTwin,
  onAnalyze,
  itemId,
  onSelectProject,
}: Props) {
  const item = itemId ?? 'overview'
  const [cards, setCards] = useState<
    Array<{ id: string; label: string; value: string | number; unit: string; tone?: string }>
  >([])
  const [ops, setOps] = useState<Record<string, unknown> | null>(null)
  const [health, setHealth] = useState<Record<string, unknown> | null>(null)
  const [projects, setProjects] = useState<Array<Record<string, unknown>>>([])
  const [msg, setMsg] = useState<string | null>(null)

  useEffect(() => {
    if (!project) return
    let cancelled = false
    const load = () =>
      fetchPlmOutputs(project.id)
        .then((pack) => {
          if (cancelled) return
          setCards(pack.dashboard_cards ?? [])
          setOps(pack.operations ?? null)
          setMsg(null)
        })
        .catch((e) => {
          if (!cancelled) setMsg(String(e))
        })
    void load()
    const id = window.setInterval(load, 8000)
    return () => {
      cancelled = true
      clearInterval(id)
    }
  }, [project?.id, project?.hydraulics?.total_head_loss_m, twin?.alarms?.length, connected])

  useEffect(() => {
    fetchEnterpriseHealth().then(setHealth).catch(() => setHealth(null))
    listDesignProjects().then(setProjects).catch(() => setProjects([]))
  }, [project?.id, connected])

  const title = subgroupTitle('dashboard', item, 'Dashboard')
  const fallbackAlarms = twin?.alarms?.length ?? 0
  const fallbackSensors = Object.keys(twin?.sensor_readings ?? {}).length
  const alarms = twin?.alarms ?? []

  return (
    <Shell title={title} subtitle="Enterprise PLM — design, ops, AI & business at a glance">
      {msg && <p className="warn">{msg}</p>}

      {(item === 'overview' || item === 'kpis') && (
        <div className="kpi-grid dash-kpis dash-kpis-plm">
          {(cards.length
            ? cards
            : [
                { id: 'sys', label: 'System Health', value: connected ? 'Online' : 'Degraded', unit: '' },
                { id: 'len', label: 'Pipeline Length', value: project?.elevation ? (project.elevation.total_length_m / 1000).toFixed(2) : '—', unit: 'km' },
                { id: 'flow', label: 'Flow Rate', value: project ? (project.flow_m3s * 3600).toFixed(1) : '—', unit: 'm³/h' },
                { id: 'alarms', label: 'Active Alarms', value: fallbackAlarms, unit: '' },
                { id: 'sensors', label: 'Active Sensors', value: fallbackSensors, unit: '' },
              ]
          ).map((c) => (
            <Kpi
              key={c.id}
              label={c.label}
              value={
                c.value === null || c.value === undefined || c.value === ''
                  ? '—'
                  : `${c.value}${c.unit ? ` ${c.unit}` : ''}`
              }
              tone={c.tone}
            />
          ))}
        </div>
      )}

      {item === 'health' && (
        <div className="kpi-grid">
          <Kpi label="API" value={String(health?.api ?? '—')} />
          <Kpi label="Projects" value={String(health?.projects ?? '—')} />
          <Kpi label="Sensors" value={String(health?.sensors ?? fallbackSensors)} />
          <Kpi label="Active alarms" value={String(health?.alarms_active ?? fallbackAlarms)} />
          <Kpi label="Twin" value={String(health?.twin ?? '—')} />
          <Kpi label="Link" value={connected ? 'Live' : 'Offline'} />
        </div>
      )}

      {item === 'projects' && (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Scale</th>
                <th>Updated</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {projects.slice(0, 12).map((p) => (
                <tr key={String(p.id)} className={p.id === project?.id ? 'selected' : ''}>
                  <td>{String(p.name)}</td>
                  <td>{String(p.scale ?? '—')}</td>
                  <td>{String(p.updated_at ?? '').slice(0, 19)}</td>
                  <td>
                    <button type="button" className="btn ghost" onClick={() => onSelectProject?.(String(p.id))}>
                      Open
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {item === 'notifications' && (
        <ul className="alarm-list">
          {alarms.length === 0 ? (
            <li>
              <strong>Info</strong>
              <span>No active notifications</span>
            </li>
          ) : (
            [...alarms].reverse().slice(0, 12).map((a) => (
              <li key={a.id} className={a.severity}>
                <strong>{a.severity}</strong>
                <span>{a.message}</span>
              </li>
            ))
          )}
        </ul>
      )}

      {item === 'activity' && (
        <ul className="alarm-list">
          <li>
            <strong>Project</strong>
            <span>{project?.name ?? '—'} updated {String(project?.updated_at ?? '').slice(0, 19)}</span>
          </li>
          <li>
            <strong>Twin</strong>
            <span>{connected ? 'WebSocket connected' : 'Reconnecting…'} · {fallbackSensors} sensors</span>
          </li>
          <li>
            <strong>Hydraulics</strong>
            <span>{project?.hydraulics ? `Head loss ${project.hydraulics.total_head_loss_m.toFixed(1)} m` : 'Not solved yet'}</span>
          </li>
        </ul>
      )}

      {(item === 'actions' || item === 'overview') && (
        <div className="module-actions">
          <button type="button" className="btn primary" onClick={onOpenDesigner}>
            Pipeline Designer
          </button>
          <button type="button" className="btn ghost" onClick={onAnalyze}>
            Run Solve
          </button>
          <button type="button" className="btn ghost" onClick={onOpenTwin}>
            Digital Twin
          </button>
        </div>
      )}

      {ops && (item === 'overview' || item === 'kpis' || item === 'health') && (
        <div className="kpi-grid" style={{ marginTop: '0.75rem' }}>
          <Kpi label="Availability" value={`${ops.pipeline_availability_pct ?? '—'} %`} />
          <Kpi label="Utilization" value={`${ops.system_utilization_pct ?? '—'} %`} />
          <Kpi label="MTBF" value={`${ops.mtbf_h ?? '—'} h`} />
          <Kpi label="MTTR" value={`${ops.mttr_h ?? '—'} h`} />
          <Kpi label="Incidents" value={String(ops.active_incidents ?? '—')} />
          <Kpi label="Maint. Backlog" value={String(ops.maintenance_backlog ?? '—')} />
        </div>
      )}
    </Shell>
  )
}

function Kpi({ label, value, tone }: { label: string; value: string; tone?: string }) {
  return (
    <div className={`kpi ${tone === 'alarm' ? 'warn-kpi' : ''}`}>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  )
}

function ProjectsView({
  project,
  onOpenDesigner,
  onSelectProject,
  onCreateProject,
  itemId,
}: Props & {
  onSelectProject?: (id: string) => void
  onCreateProject?: (opts: {
    name: string
    scale: 'transmission' | 'distribution' | 'household'
  }) => void
}) {
  const [list, setList] = useState<Array<Record<string, unknown>>>([])
  const [name, setName] = useState('My House Plumbing')
  const [scale, setScale] = useState<'transmission' | 'distribution' | 'household'>('household')
  const [busy, setBusy] = useState(false)
  const item = itemId ?? 'open'

  useEffect(() => {
    listDesignProjects()
      .then(setList)
      .catch(() => setList([]))
  }, [project?.id])

  const create = async () => {
    if (!onCreateProject) return
    setBusy(true)
    try {
      await onCreateProject({ name: name.trim() || 'Untitled', scale })
      const fresh = await listDesignProjects()
      setList(fresh)
    } finally {
      setBusy(false)
    }
  }

  const showCreate = item === 'create' || item === 'templates'
  const showList = item !== 'create'

  return (
    <Shell
      title={
        item === 'create'
          ? 'Create Project'
          : item === 'templates'
            ? 'Templates'
            : item === 'versions'
              ? 'Version History'
              : item === 'archive'
                ? 'Archive'
                : 'Open Project'
      }
      subtitle="Create, save, and open design workspaces"
    >
      {item === 'templates' && (
        <p className="hint">Choose a scale template, then Create & open.</p>
      )}
      {showCreate && (
        <section className="card" style={{ marginBottom: '1rem' }}>
          <h3 style={{ marginTop: 0 }}>{item === 'templates' ? 'Start from template' : 'Create project'}</h3>
          <div className="inline-fields">
            <label className="field">
              <span>Name</span>
              <input value={name} onChange={(e) => setName(e.target.value)} />
            </label>
            <label className="field">
              <span>Scale</span>
              <select
                value={scale}
                onChange={(e) =>
                  setScale(e.target.value as 'transmission' | 'distribution' | 'household')
                }
              >
                <option value="household">Household / building (small pipes)</option>
                <option value="distribution">Distribution (neighborhood)</option>
                <option value="transmission">Transmission (long pipeline)</option>
              </select>
            </label>
          </div>
          <div className="module-actions">
            <button type="button" className="btn primary" disabled={busy} onClick={() => void create()}>
              {busy ? 'Creating…' : 'Create & open'}
            </button>
          </div>
          <p className="hint">
            Household projects start with a small house layout and meter-scale analysis (PEX / copper /
            CPVC). Transmission projects use long-distance corridors.
          </p>
        </section>
      )}

      {showList && (
        <>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Scale</th>
                  <th>Medium</th>
                  <th>Flow</th>
                  <th>Points</th>
                  <th>Updated</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {list.map((p) => (
                  <tr key={String(p.id)} className={p.id === project?.id ? 'selected' : ''}>
                    <td>{String(p.name)}</td>
                    <td>{String(p.scale ?? 'transmission')}</td>
                    <td>{String(p.medium)}</td>
                    <td>
                      {String(p.scale) === 'household'
                        ? `${(Number(p.flow_m3s) * 60000).toFixed(1)} L/min`
                        : Number(p.flow_m3s).toFixed(3)}
                    </td>
                    <td>{Array.isArray(p.waypoints) ? p.waypoints.length : 0}</td>
                    <td>{String(p.updated_at ?? '').slice(0, 19)}</td>
                    <td>
                      <button
                        type="button"
                        className="btn ghost"
                        onClick={() => onSelectProject?.(String(p.id))}
                      >
                        Open
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="module-actions">
            <button type="button" className="btn primary" onClick={onOpenDesigner}>
              Open active in Designer
            </button>
          </div>
        </>
      )}
    </Shell>
  )
}

function FluidsView({ fluids, project, onProjectPatched, itemId }: Props) {
  const item = itemId ?? 'water'
  const focusId = FLUID_ITEM_MAP[item]
  const rows =
    item === 'custom'
      ? fluids
      : focusId
        ? fluids.filter((f) => f.id === focusId)
        : fluids

  const apply = async (medium: FluidInfo['id']) => {
    if (!project || !onProjectPatched) return
    const updated = await updateProject(project.id, { medium })
    onProjectPatched({ ...project, ...updated, waypoints: project.waypoints })
  }

  return (
    <Shell
      title={subgroupTitle('fluids', item, 'Fluids')}
      subtitle={
        item === 'custom'
          ? 'Full fluid catalog — select Use to apply to the active project'
          : 'Focused fluid properties — Use applies to the active design project'
      }
    >
      {item === 'custom' && (
        <p className="hint">Custom fluid database (catalog). Add proprietary fluids in a future release.</p>
      )}
      <div className="table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th>Fluid</th>
              <th>ρ</th>
              <th>ν</th>
              <th>V range</th>
              <th>Standards</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {rows.map((f) => (
              <tr key={f.id} className={project?.medium === f.id ? 'selected' : ''}>
                <td>
                  <strong>{f.label}</strong>
                  <div className="muted-cell">{f.description}</div>
                </td>
                <td>{f.density_kg_m3}</td>
                <td>{f.kin_visc_m2s.toExponential(2)}</td>
                <td>
                  {f.velocity_min_m_s}–{f.velocity_max_m_s}
                </td>
                <td>{f.typical_standards.join(', ')}</td>
                <td>
                  <button type="button" className="btn ghost" onClick={() => void apply(f.id)}>
                    Use
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {rows.length === 0 && <p className="empty">No matching fluid in catalog.</p>}
    </Shell>
  )
}

function MaterialsView({ project, onOpenDesigner, itemId }: Props) {
  const item = itemId ?? 'pipe'
  const [comps, setComps] = useState<Array<Record<string, unknown>>>([])
  useEffect(() => {
    fetchComponents().then(setComps).catch(() => setComps([]))
  }, [])

  const typeFilter = MATERIAL_TYPE_MAP[item]
  const filtered =
    item === 'schedules'
      ? comps.filter((c) => String(c.type) === 'pipe' || String(c.name).toLowerCase().includes('sch'))
      : filterByType(comps, typeFilter)

  const showReco = item === 'pipe' || item === 'schedules'

  return (
    <Shell
      title={subgroupTitle('materials', item, 'Materials')}
      subtitle="Recommendations + component catalog filtered by subgroup"
    >
      {showReco &&
        (!project?.materials?.length ? (
          <div className="module-actions">
            <p className="empty">Solve a design to get material recommendations.</p>
            <button type="button" className="btn primary" onClick={onOpenDesigner}>
              Open Designer
            </button>
          </div>
        ) : (
          <div className="mat-grid">
            {project.materials.map((m, i) => (
              <div key={m.material_id} className={`mat-card ${i === 0 ? 'top' : ''}`}>
                <div className="mat-head">
                  <strong>{m.name}</strong>
                  <span className="score">{m.score}</span>
                </div>
                <p>
                  Cost ×{m.relative_cost} · {m.expected_life_years}y · {m.corrosion_resistance}
                </p>
                <ul>
                  {m.reasons.map((r) => (
                    <li key={r}>{r}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        ))}
      <h3 className="dash-sub">{subgroupTitle('materials', item, 'Component catalog')}</h3>
      <div className="table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Type</th>
              <th>Cost</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((c) => (
              <tr key={String(c.id)}>
                <td>{String(c.name)}</td>
                <td>{String(c.type)}</td>
                <td>
                  {c.cost_usd != null
                    ? `$${Number(c.cost_usd).toLocaleString()}`
                    : c.cost_usd_per_m2 != null
                      ? `$${c.cost_usd_per_m2}/m²`
                      : '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {filtered.length === 0 && <p className="empty">No catalog items for this subgroup.</p>}
    </Shell>
  )
}

function EnvironmentView({ project, itemId }: Props) {
  const item = itemId ?? 'climate'
  const [data, setData] = useState<Record<string, unknown> | null>(null)
  const [err, setErr] = useState<string | null>(null)
  useEffect(() => {
    if (!project) return
    fetchEnvironment(project.id)
      .then(setData)
      .catch((e) => setErr(String(e)))
  }, [project?.id, project?.waypoints?.length])

  const title = subgroupTitle('environment', item, 'Environment')
  if (!project) return <Shell title={title}><p className="empty">Create a project first</p></Shell>
  if (err) return <Shell title={title}><p className="warn">{err}</p></Shell>
  if (!data) return <Shell title={title}><p className="empty">Loading…</p></Shell>

  const climate = data.climate as Record<string, number>
  const soil = data.soil as Record<string, unknown>
  const risks = data.risks as Record<string, string>
  const recs = data.recommendations as string[]

  return (
    <Shell title={title} subtitle="Site climate, soil, and geohazard screening">
      {(item === 'climate' || item === 'weather' || item === 'temp' || item === 'wind') && (
        <div className="kpi-grid">
          <Kpi label="Mean T" value={`${climate.mean_temp_c} °C`} />
          <Kpi label="Min T" value={`${climate.temp_min_c} °C`} />
          <Kpi label="Max T" value={`${climate.temp_max_c} °C`} />
          <Kpi label="Rainfall" value={`${climate.rainfall_mm_yr} mm/yr`} />
          <Kpi label="Humidity" value={`${climate.humidity_pct}%`} />
          <Kpi label="Wind" value={`${climate.wind_m_s} m/s`} />
          <Kpi label="UV" value={String(climate.uv_index)} />
        </div>
      )}
      {(item === 'soil' || item === 'corrosion') && (
        <div className="kpi-grid">
          <Kpi label="Soil" value={String(soil.type)} />
          <Kpi label="pH" value={String(soil.ph)} />
          <Kpi label="Resistivity" value={`${soil.resistivity_ohm_m} Ω·m`} />
          <Kpi label="Water table" value={`${soil.water_table_m} m`} />
          <Kpi label="Salinity" value={String(soil.salinity)} />
          <Kpi label="Corrosion" value={risks.corrosion_index} />
        </div>
      )}
      {(item === 'flood' || item === 'quake' || item === 'landslide' || item === 'corrosion') && (
        <div className="kpi-grid">
          <Kpi label="Flood" value={risks.flood_risk} />
          <Kpi label="Seismic" value={risks.earthquake_zones} />
          <Kpi label="Landslide" value={risks.landslide_risk} />
          <Kpi label="Hurricane" value={String(risks.hurricane_exposure ?? '—')} />
          <Kpi label="Corrosion" value={risks.corrosion_index} />
        </div>
      )}
      <ul className="alarm-list">
        {recs.map((r) => (
          <li key={r}>
            <strong>Rec</strong>
            <span>{r}</span>
          </li>
        ))}
      </ul>
    </Shell>
  )
}

function HydraulicsView({ project, onAnalyze, onOpenDesigner, itemId }: Props) {
  const h = project?.hydraulics
  const item = itemId ?? 'solver'
  const [plm, setPlm] = useState<Awaited<ReturnType<typeof fetchPlmOutputs>> | null>(null)

  useEffect(() => {
    if (!project) return
    fetchPlmOutputs(project.id).then(setPlm).catch(() => setPlm(null))
  }, [project?.id, project?.hydraulics?.total_head_loss_m])

  const titles: Record<string, { title: string; subtitle: string }> = {
    solver: { title: 'Flow Solver', subtitle: 'Network solve — Darcy–Weisbach primary engine' },
    pressure: { title: 'Pressure Profile', subtitle: 'Pressure along the route (bar)' },
    velocity: { title: 'Velocity', subtitle: 'Segment velocities vs recommended band' },
    reynolds: { title: 'Reynolds Number', subtitle: 'Laminar / transitional / turbulent regime' },
    darcy: { title: 'Darcy–Weisbach', subtitle: 'Friction factor and head loss by segment' },
    hazen: { title: 'Hazen–Williams', subtitle: 'Equivalent C-factor estimate from Darcy results' },
    headloss: { title: 'Head Loss', subtitle: 'Cumulative and segmental head loss' },
    pumps: { title: 'Pump Curves', subtitle: 'Duty point, efficiency, and curve estimate' },
    cavitation: { title: 'Cavitation', subtitle: 'NPSH margin and cavitation risk' },
    npsh: { title: 'NPSH', subtitle: 'Available vs required net positive suction head' },
    hammer: { title: 'Water Hammer', subtitle: 'Joukowsky surge pressure estimate' },
    surge: { title: 'Surge Analysis', subtitle: 'Surge pressure envelope along the line' },
    twophase: { title: 'Two-Phase Flow', subtitle: 'Phase check and multiphase readiness' },
  }
  const meta = titles[item] ?? titles.solver

  if (!h) {
    return (
      <Shell title={meta.title} subtitle={meta.subtitle}>
        <div className="module-actions">
          <p className="empty">No hydraulic results yet for this subdivision.</p>
          <button type="button" className="btn primary" onClick={onAnalyze}>
            Solve now
          </button>
          <button type="button" className="btn ghost" onClick={onOpenDesigner}>
            Open Designer
          </button>
        </div>
      </Shell>
    )
  }

  const hydro = plm?.hydraulics as Record<string, unknown> | undefined
  const pumps = plm?.pumps as Record<string, unknown> | undefined
  const fluid = plm?.fluid as Record<string, unknown> | undefined

  // Hazen-Williams C estimate from Darcy f (rough industrial correlation)
  const hwRows = h.segments.map((s) => {
    const C = Math.max(80, Math.min(150, 130 - (s.friction_factor - 0.012) * 2000))
    const hwHead =
      (10.67 * s.length_m * Math.pow(project!.flow_m3s, 1.852)) /
      (Math.pow(C, 1.852) * Math.pow(Math.max(s.diameter_m, 1e-4), 4.87))
    return { ...s, C: Math.round(C), hwHead }
  })

  const resolveBtn = (
    <div className="module-actions">
      <button type="button" className="btn primary" onClick={onAnalyze}>
        Re-solve
      </button>
    </div>
  )

  if (item === 'pressure') {
    return (
      <Shell title={meta.title} subtitle={meta.subtitle}>
        <div className="kpi-grid">
          <Kpi label="Inlet" value={`${((hydro?.pressure_inlet_bar as number) ?? project!.pressure_pa / 1e5).toFixed(2)} bar`} />
          <Kpi label="Outlet" value={`${((hydro?.pressure_outlet_bar as number) ?? 0).toFixed(2)} bar`} />
          <Kpi label="ΔP" value={`${(h.total_pressure_drop_pa / 1e5).toFixed(2)} bar`} />
        </div>
        <SegmentFocusTable
          segments={h.segments}
          columns={['station', 'pressure', 'headloss']}
        />
        {resolveBtn}
      </Shell>
    )
  }

  if (item === 'velocity') {
    return (
      <Shell title={meta.title} subtitle={meta.subtitle}>
        <div className="kpi-grid">
          <Kpi
            label="Design velocity"
            value={
              project?.diameter
                ? `${project.diameter.velocity_m_s.toFixed(2)} m/s`
                : `${h.segments[0]?.velocity_m_s.toFixed(2) ?? '—'} m/s`
            }
          />
          <Kpi label="Min segment" value={`${Math.min(...h.segments.map((s) => s.velocity_m_s)).toFixed(2)} m/s`} />
          <Kpi label="Max segment" value={`${Math.max(...h.segments.map((s) => s.velocity_m_s)).toFixed(2)} m/s`} />
        </div>
        <SegmentFocusTable segments={h.segments} columns={['station', 'length', 'velocity', 'diameter']} />
        {resolveBtn}
      </Shell>
    )
  }

  if (item === 'reynolds') {
    return (
      <Shell title={meta.title} subtitle={meta.subtitle}>
        <div className="kpi-grid">
          <Kpi label="Avg Re" value={avg(h.segments.map((s) => s.reynolds)).toExponential(2)} />
          <Kpi
            label="Regime"
            value={
              avg(h.segments.map((s) => s.reynolds)) < 2300
                ? 'Laminar'
                : avg(h.segments.map((s) => s.reynolds)) < 4000
                  ? 'Transitional'
                  : 'Turbulent'
            }
          />
        </div>
        <SegmentFocusTable segments={h.segments} columns={['station', 'reynolds', 'friction', 'velocity']} />
        {resolveBtn}
      </Shell>
    )
  }

  if (item === 'darcy' || item === 'solver') {
    return (
      <Shell title={meta.title} subtitle={meta.subtitle}>
        <div className="kpi-grid">
          <Kpi label="Length" value={`${(h.total_length_m / 1000).toFixed(2)} km`} />
          <Kpi label="Head loss" value={`${h.total_head_loss_m.toFixed(2)} m`} />
          <Kpi label="ΔP" value={`${(h.total_pressure_drop_pa / 1e5).toFixed(2)} bar`} />
          <Kpi label="Density" value={`${h.density_kg_m3.toFixed(1)} kg/m³`} />
          <Kpi label="ν" value={h.kin_visc_m2s.toExponential(2)} />
          <Kpi label="Segments" value={String(h.segments.length)} />
        </div>
        <SegmentFocusTable
          segments={h.segments}
          columns={['station', 'length', 'velocity', 'reynolds', 'friction', 'headloss', 'pressure']}
        />
        {resolveBtn}
      </Shell>
    )
  }

  if (item === 'hazen') {
    return (
      <Shell title={meta.title} subtitle={meta.subtitle}>
        <p className="hint">
          Hazen–Williams is shown as an equivalent estimate derived from the Darcy–Weisbach solve (C fitted
          from friction factor). Primary engine remains Darcy–Weisbach.
        </p>
        <div className="kpi-grid">
          <Kpi label="Avg C" value={String(Math.round(avg(hwRows.map((r) => r.C))))} />
          <Kpi label="HW head (sum)" value={`${hwRows.reduce((a, r) => a + r.hwHead, 0).toFixed(2)} m`} />
          <Kpi label="Darcy head" value={`${h.total_head_loss_m.toFixed(2)} m`} />
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Station km</th>
                <th>C</th>
                <th>HW Δh m</th>
                <th>Darcy Δh m</th>
                <th>Ratio</th>
              </tr>
            </thead>
            <tbody>
              {hwRows.map((r, i) => (
                <tr key={r.segment_id}>
                  <td>{i + 1}</td>
                  <td>{(r.station_end_m / 1000).toFixed(2)}</td>
                  <td>{r.C}</td>
                  <td>{r.hwHead.toFixed(2)}</td>
                  <td>{r.head_loss_m.toFixed(2)}</td>
                  <td>{(r.hwHead / Math.max(r.head_loss_m, 1e-6)).toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {resolveBtn}
      </Shell>
    )
  }

  if (item === 'headloss') {
    return (
      <Shell title={meta.title} subtitle={meta.subtitle}>
        <div className="kpi-grid">
          <Kpi label="Total head loss" value={`${h.total_head_loss_m.toFixed(2)} m`} />
          <Kpi label="Static head" value={`${Number(hydro?.static_head_m ?? 0).toFixed(2)} m`} />
          <Kpi label="Dynamic head" value={`${Number(hydro?.dynamic_head_m ?? h.total_head_loss_m).toFixed(2)} m`} />
          <Kpi label="Total head" value={`${Number(hydro?.total_head_m ?? h.total_head_loss_m).toFixed(2)} m`} />
        </div>
        <SegmentFocusTable segments={h.segments} columns={['station', 'length', 'headloss', 'cumhead', 'pressure']} />
        {resolveBtn}
      </Shell>
    )
  }

  if (item === 'pumps') {
    const curve = (pumps?.pump_curve as Array<{ flow_m3h: number; head_m: number }>) || []
    const duty = (pumps?.duty_point as Record<string, number>) || {}
    return (
      <Shell title={meta.title} subtitle={meta.subtitle}>
        <div className="kpi-grid">
          <Kpi label="Type" value={String(pumps?.pump_type ?? '—')} />
          <Kpi label="Duty flow" value={`${Number(duty.flow_m3h ?? 0).toFixed(1)} m³/h`} />
          <Kpi label="Duty head" value={`${Number(duty.head_m ?? 0).toFixed(1)} m`} />
          <Kpi label="Efficiency" value={`${(Number(pumps?.efficiency ?? 0) * 100).toFixed(0)} %`} />
          <Kpi label="Motor" value={`${pumps?.motor_size_kw ?? '—'} kW`} />
          <Kpi label="RPM" value={String(pumps?.rpm ?? '—')} />
          <Kpi label="Power" value={`${pumps?.power_consumption_kw ?? '—'} kW`} />
          <Kpi label="Energy $/yr" value={String(pumps?.annual_energy_cost_usd ?? '—')} />
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Flow m³/h</th>
                <th>Head m</th>
              </tr>
            </thead>
            <tbody>
              {curve.map((p, i) => (
                <tr key={i} className={Math.abs(p.flow_m3h - Number(duty.flow_m3h ?? -1)) < 1e-6 ? 'selected' : ''}>
                  <td>{p.flow_m3h}</td>
                  <td>{p.head_m}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {resolveBtn}
      </Shell>
    )
  }

  if (item === 'cavitation' || item === 'npsh') {
    return (
      <Shell title={meta.title} subtitle={meta.subtitle}>
        <div className="kpi-grid">
          <Kpi label="NPSHa" value={`${Number(hydro?.npsh_available_m ?? 0).toFixed(2)} m`} />
          <Kpi label="NPSHr" value={`${Number(hydro?.npsh_required_m ?? 0).toFixed(2)} m`} />
          <Kpi label="Margin" value={`${(Number(hydro?.npsh_available_m ?? 0) - Number(hydro?.npsh_required_m ?? 0)).toFixed(2)} m`} />
          <Kpi label="Cavitation risk" value={String(hydro?.cavitation_risk ?? '—')} />
        </div>
        <p className="hint">
          NPSH available is estimated from atmospheric + static suction − vapor pressure − losses. Verify
          against pump curves for final selection.
        </p>
        {resolveBtn}
      </Shell>
    )
  }

  if (item === 'hammer' || item === 'surge') {
    return (
      <Shell title={meta.title} subtitle={meta.subtitle}>
        <div className="kpi-grid">
          <Kpi label="Water hammer" value={`${Number(hydro?.water_hammer_pressure_bar ?? 0).toFixed(2)} bar`} />
          <Kpi label="Surge pressure" value={`${Number(hydro?.surge_pressure_bar ?? 0).toFixed(2)} bar`} />
          <Kpi label="Transit time" value={`${Number(hydro?.transit_time_s ?? 0).toFixed(0)} s`} />
          <Kpi label="Velocity" value={`${Number(hydro?.velocity_m_s ?? 0).toFixed(2)} m/s`} />
        </div>
        <p className="hint">
          Joukowsky estimate ΔP = ρ a V. Use surge vessels / controlled valve closure for mitigation when
          hammer pressure approaches design limits.
        </p>
        {resolveBtn}
      </Shell>
    )
  }

  // twophase / default
  return (
    <Shell title={meta.title} subtitle={meta.subtitle}>
      <div className="kpi-grid">
        <Kpi label="Phase" value={String(fluid?.phase ?? '—')} />
        <Kpi label="Fluid" value={String(fluid?.fluid_type ?? project?.medium ?? '—')} />
        <Kpi label="Density" value={`${h.density_kg_m3.toFixed(1)} kg/m³`} />
        <Kpi label="Compressibility Z" value={String(fluid?.compressibility_factor ?? '—')} />
      </div>
      <p className="hint">
        {String(fluid?.phase ?? '').includes('Two') || String(fluid?.phase ?? '') === 'Gas'
          ? 'Gas / multiphase service — review isothermal vs non-isothermal models and liquid dropout risk.'
          : 'Single-phase liquid service. Two-phase models are not required for the current fluid selection.'}
      </p>
      {resolveBtn}
    </Shell>
  )
}

function avg(xs: number[]) {
  return xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : 0
}

function SegmentFocusTable({
  segments,
  columns,
}: {
  segments: NonNullable<DesignProject['hydraulics']>['segments']
  columns: Array<
    'station' | 'length' | 'velocity' | 'reynolds' | 'friction' | 'headloss' | 'cumhead' | 'pressure' | 'diameter'
  >
}) {
  const labels: Record<string, string> = {
    station: 'Station km',
    length: 'L m',
    velocity: 'V m/s',
    reynolds: 'Re',
    friction: 'f',
    headloss: 'Δh m',
    cumhead: 'ΣΔh m',
    pressure: 'P bar',
    diameter: 'D mm',
  }
  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            <th>#</th>
            {columns.map((c) => (
              <th key={c}>{labels[c]}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {segments.map((s, i) => (
            <tr key={s.segment_id}>
              <td>{i + 1}</td>
              {columns.map((c) => {
                let v = '—'
                if (c === 'station') v = (s.station_end_m / 1000).toFixed(2)
                if (c === 'length') v = s.length_m.toFixed(0)
                if (c === 'velocity') v = s.velocity_m_s.toFixed(2)
                if (c === 'reynolds') v = s.reynolds.toExponential(2)
                if (c === 'friction') v = s.friction_factor.toFixed(4)
                if (c === 'headloss') v = s.head_loss_m.toFixed(2)
                if (c === 'cumhead') v = s.cumulative_head_loss_m.toFixed(2)
                if (c === 'pressure') v = s.pressure_end_pa != null ? (s.pressure_end_pa / 1e5).toFixed(2) : '—'
                if (c === 'diameter') v = (s.diameter_m * 1000).toFixed(0)
                return <td key={c}>{v}</td>
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function SimulationView({ project, onAnalyze, itemId }: Props) {
  const item = itemId ?? 'run'
  const initialScenario =
    item === 'leak' ? 'leak' : item === 'failure' || item === 'surge' ? 'surge' : 'normal'
  const [scenario, setScenario] = useState<'normal' | 'leak' | 'surge'>(initialScenario)

  useEffect(() => {
    if (item === 'leak') setScenario('leak')
    else if (item === 'failure') setScenario('surge')
    else if (item === 'run' || item === 'playback' || item === 'animation' || item === 'flowviz' || item === 'contours')
      setScenario('normal')
  }, [item])

  const [frames, setFrames] = useState<
    Array<{ t: number; points: Array<{ station_km: number; pressure_bar: number }> }>
  >([])
  const [idx, setIdx] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [msg, setMsg] = useState<string | null>(null)

  const load = async () => {
    if (!project) return
    try {
      const res = await fetchSimulation(project.id, scenario)
      if (res.message) setMsg(res.message)
      else setMsg(null)
      setFrames(res.frames)
      setIdx(0)
    } catch (e) {
      setMsg(String(e))
    }
  }

  useEffect(() => {
    void load()
  }, [project?.id, scenario, project?.hydraulics?.total_head_loss_m])

  useEffect(() => {
    if (!playing || frames.length === 0) return
    const id = window.setInterval(() => {
      setIdx((i) => (i + 1) % frames.length)
    }, 120)
    return () => clearInterval(id)
  }, [playing, frames.length])

  const frame = frames[idx]
  const poly = useMemo(() => {
    if (!frame?.points?.length) return ''
    const w = 520
    const h = 160
    const pad = 24
    const xs = frame.points.map((p) => p.station_km)
    const ys = frame.points.map((p) => p.pressure_bar)
    const minX = Math.min(...xs)
    const maxX = Math.max(...xs)
    const minY = Math.min(...ys)
    const maxY = Math.max(...ys)
    const sx = (x: number) => pad + ((x - minX) / Math.max(1e-6, maxX - minX)) * (w - pad * 2)
    const sy = (y: number) => h - pad - ((y - minY) / Math.max(1e-6, maxY - minY)) * (h - pad * 2)
    return frame.points.map((p) => `${sx(p.station_km)},${sy(p.pressure_bar)}`).join(' ')
  }, [frame])

  return (
    <Shell
      title={
        item === 'leak'
          ? 'Leak Simulation'
          : item === 'failure'
            ? 'Failure Scenarios'
            : item === 'playback' || item === 'animation'
              ? 'Playback / Animation'
              : item === 'time'
                ? 'Time Controls'
                : item === 'contours'
                  ? 'Pressure Contours'
                  : item === 'temp'
                    ? 'Temperature Distribution'
                    : item === 'flowviz'
                      ? 'Flow Visualization'
                      : 'Simulation'
      }
      subtitle={
        item === 'temp'
          ? 'Temperature proxy — use thermal PLM outputs with pressure playback'
          : 'Pressure playback along the route'
      }
    >
      <div className="btn-row" style={{ maxWidth: 480, marginBottom: '0.75rem' }}>
        {(['normal', 'leak', 'surge'] as const).map((s) => (
          <button
            key={s}
            type="button"
            className={`btn ${scenario === s ? 'primary' : 'ghost'}`}
            onClick={() => setScenario(s)}
          >
            {s}
          </button>
        ))}
      </div>
      {msg && (
        <div className="module-actions">
          <p className="warn">{msg}</p>
          <button type="button" className="btn primary" onClick={onAnalyze}>
            Solve hydraulics first
          </button>
        </div>
      )}
      {frame && (
        <>
          <svg viewBox="0 0 520 160" className="interactive-chart sim-chart">
            <polyline fill="none" stroke="#6d28d9" strokeWidth="2.5" points={poly} />
          </svg>
          <p className="meta">
            t={frame.t.toFixed(2)} · frame {idx + 1}/{frames.length} · scenario {scenario}
          </p>
          <div className="module-actions">
            <button type="button" className="btn primary" onClick={() => setPlaying((p) => !p)}>
              {playing ? 'Pause' : 'Play'}
            </button>
            <input
              type="range"
              min={0}
              max={Math.max(0, frames.length - 1)}
              value={idx}
              onChange={(e) => setIdx(Number(e.target.value))}
              style={{ flex: 1, minWidth: 160 }}
            />
          </div>
        </>
      )}
    </Shell>
  )
}


function ScadaView({ itemId }: Props) {
  const item = itemId ?? 'mqtt'
  const [data, setData] = useState<{
    protocols: Array<Record<string, unknown>>
    devices: Array<Record<string, unknown>>
  } | null>(null)
  useEffect(() => {
    const load = () => fetchScadaStatus().then(setData).catch(() => undefined)
    load()
    const id = window.setInterval(load, 3000)
    return () => clearInterval(id)
  }, [])

  const protoId = SCADA_PROTO_MAP[item]
  const protocols = data?.protocols ?? []
  const focused = protoId
    ? protocols.filter((p) => String(p.id) === protoId)
    : item === 'plc' || item === 'edge'
      ? protocols
      : protocols
  const devices = data?.devices ?? []
  const showDevices = item === 'sensors' || item === 'devices' || item === 'plc' || item === 'edge' || !protoId

  return (
    <Shell title={subgroupTitle('scada', item, 'SCADA & IoT')} subtitle="Protocol gateways and field devices">
      {(protoId || item === 'edge' || item === 'plc' || !['sensors', 'devices'].includes(item)) && (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Protocol</th>
                <th>Status</th>
                <th>Endpoint</th>
                <th>Tags</th>
              </tr>
            </thead>
            <tbody>
              {(protoId ? focused : protocols).map((p) => (
                <tr key={String(p.id)} className={String(p.id) === protoId ? 'selected' : ''}>
                  <td>{String(p.name)}</td>
                  <td>{String(p.status)}</td>
                  <td>{String(p.endpoint)}</td>
                  <td>{String(p.tags)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {showDevices && (
        <>
          <h3 className="dash-sub">{item === 'sensors' ? 'Sensors' : item === 'edge' ? 'Edge gateways / devices' : 'Devices'}</h3>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Type</th>
                  <th>Health</th>
                </tr>
              </thead>
              <tbody>
                {devices.map((d) => (
                  <tr key={String(d.id)} className={d.health === 'alarm' ? 'selected' : ''}>
                    <td>{String(d.id)}</td>
                    <td>{String(d.type)}</td>
                    <td>{String(d.health)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </Shell>
  )
}

function AlarmsView({ twin, onRefreshTwin, itemId, project }: Props) {
  const item = itemId ?? 'active'
  const alarms = twin?.alarms ?? []
  const [plm, setPlm] = useState<Awaited<ReturnType<typeof fetchPlmOutputs>> | null>(null)
  useEffect(() => {
    if (!project) return
    fetchPlmOutputs(project.id).then(setPlm).catch(() => setPlm(null))
  }, [project?.id, twin?.alarms?.length])

  const ack = async (id: string) => {
    await ackAlarm(id)
    onRefreshTwin?.()
  }

  const filtered = alarms.filter((a) => {
    if (item === 'active') return !a.acknowledged
    if (item === 'history') return true
    if (item === 'pressure') return a.message.toLowerCase().includes('pressure')
    if (item === 'temp') return a.message.toLowerCase().includes('temp')
    if (item === 'leak') return a.message.toLowerCase().includes('leak') || a.message.toLowerCase().includes('anomaly')
    if (item === 'reverse' || item === 'tapping') return false
    return true
  })

  const leak = plm?.leak_detection as Record<string, unknown> | undefined

  return (
    <Shell title={subgroupTitle('alarms', item, 'Alarms')} subtitle="Acknowledge and triage live alarms">
      {item === 'leak' && leak && (
        <div className="kpi-grid" style={{ marginBottom: '0.75rem' }}>
          <Kpi label="Detected" value={String(leak.detected)} />
          <Kpi label="Location" value={String(leak.leak_location ?? '—')} />
          <Kpi label="Severity" value={String(leak.severity ?? '—')} />
          <Kpi label="Confidence" value={String(leak.confidence_level ?? '—')} />
          <Kpi label="Response" value={String(leak.recommended_response ?? '—')} />
        </div>
      )}
      {(item === 'reverse' || item === 'tapping') && (
        <p className="hint">No {item === 'reverse' ? 'reverse-flow' : 'illegal tapping'} events in the current twin window.</p>
      )}
      {item === 'timeline' && (
        <p className="meta">Event timeline · newest first</p>
      )}
      {filtered.length === 0 ? (
        <p className="empty">No alarms in this subgroup</p>
      ) : (
        <ul className="alarm-list">
          {[...filtered].reverse().map((a) => (
            <li key={a.id} className={a.severity}>
              <strong>
                {a.severity}
                {a.acknowledged ? ' · ACK' : ''}
              </strong>
              <span>{a.message}</span>
              {!a.acknowledged && item !== 'history' && (
                <button type="button" className="btn ghost" onClick={() => void ack(a.id)}>
                  Acknowledge
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </Shell>
  )
}

function AiView({ project, itemId }: Props) {
  const item = itemId ?? 'leak'
  const [insights, setInsights] = useState<Array<Record<string, unknown>>>([])
  const [plm, setPlm] = useState<Awaited<ReturnType<typeof fetchPlmOutputs>> | null>(null)
  useEffect(() => {
    fetchAi(project?.id)
      .then((r) => setInsights(r.insights))
      .catch(() => setInsights([]))
    if (project) fetchPlmOutputs(project.id).then(setPlm).catch(() => setPlm(null))
  }, [project?.id, project?.hydraulics?.total_head_loss_m])

  const keys = AI_TYPE_MAP[item] ?? []
  const filtered =
    item === 'copilot' || keys.length === 0
      ? insights
      : insights.filter((ins) => keys.some((k) => String(ins.type).includes(k)))

  const pred = plm?.ai_predictions as Record<string, unknown> | undefined

  return (
    <Shell title={subgroupTitle('ai', item, 'AI Analytics')} subtitle="Rule-based predictions from twin + design">
      {pred && (
        <div className="kpi-grid" style={{ marginBottom: '0.75rem' }}>
          {item === 'leak' && <Kpi label="Leak P" value={String(pred.leak_probability)} />}
          {item === 'burst' && <Kpi label="Burst P" value={String(pred.burst_probability)} />}
          {item === 'corrosion' && <Kpi label="Corrosion idx" value={String(pred.corrosion_index)} />}
          {item === 'pump' && <Kpi label="Pump fail P" value={String(pred.pump_failure_probability)} />}
          {item === 'valve' && <Kpi label="Valve fail P" value={String(pred.valve_failure_probability)} />}
          {item === 'sensor' && <Kpi label="Sensor health" value={`${pred.sensor_health_pct}%`} />}
          {item === 'energy' && <Kpi label="Energy score" value={String(pred.energy_optimization_score)} />}
          {item === 'demand' && <Kpi label="Demand m³/d" value={String(pred.demand_forecast_m3_day)} />}
          {(item === 'copilot' || item === 'leak') && <Kpi label="AI health" value={String(pred.ai_health_score)} />}
          <Kpi label="RUL" value={`${pred.remaining_useful_life_years} y`} />
          <Kpi label="Maint. priority" value={String(pred.maintenance_priority)} />
        </div>
      )}
      {item === 'copilot' && (
        <p className="hint">AI Copilot summarizes the highest-confidence insights below. Ask operators to act on severity high items first.</p>
      )}
      <div className="mat-grid">
        {(filtered.length ? filtered : insights).map((ins, i) => (
          <div key={i} className="mat-card">
            <div className="mat-head">
              <strong>{String(ins.title)}</strong>
              <span className="score">{Math.round(Number(ins.confidence) * 100)}%</span>
            </div>
            <p>{String(ins.detail)}</p>
            <p className="meta">
              {String(ins.type)} · {String(ins.severity)} · Action: {String(ins.action)}
            </p>
          </div>
        ))}
      </div>
    </Shell>
  )
}

function AssetsView({ project, itemId }: Props) {
  const item = itemId ?? 'register'
  const [assets, setAssets] = useState<Array<Record<string, unknown>>>([])
  useEffect(() => {
    fetchAssets(project?.id).then(setAssets).catch(() => setAssets([]))
    const id = window.setInterval(() => {
      fetchAssets(project?.id).then(setAssets).catch(() => undefined)
    }, 4000)
    return () => clearInterval(id)
  }, [project?.id])

  const filtered = assets

  return (
    <Shell title={subgroupTitle('assets', item, 'Assets')} subtitle="Register, health & RUL">
      {(item === 'inspection' || item === 'maintenance' || item === 'wo' || item === 'spares') && (
        <p className="hint">
          {item === 'inspection'
            ? 'Inspection records are derived from asset health scores — schedule ILI when health < 70.'
            : item === 'maintenance'
              ? 'Maintenance schedule priority follows RUL and AI maintenance priority.'
              : item === 'wo'
                ? 'Work orders: create from high-severity alarms and low RUL assets.'
                : 'Spare parts stocking linked to pumps, valves, and instruments in the register.'}
        </p>
      )}
      <div className="table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Type</th>
              <th>Status</th>
              <th>Health</th>
              <th>RUL (y)</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((a) => (
              <tr key={String(a.id)} className={Number(a.health) < 70 ? 'selected' : ''}>
                <td>{String(a.name ?? a.id)}</td>
                <td>{String(a.type)}</td>
                <td>{String(a.status)}</td>
                <td>{String(a.health)}</td>
                <td>{String(a.rul_years)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Shell>
  )
}

function OperationsView({ project, twin, connected, itemId, onOpenTwin, onAnalyze }: Props) {
  const item = itemId ?? 'pumps'
  const [plm, setPlm] = useState<Awaited<ReturnType<typeof fetchPlmOutputs>> | null>(null)
  useEffect(() => {
    if (!project) return
    fetchPlmOutputs(project.id).then(setPlm).catch(() => setPlm(null))
  }, [project?.id, project?.hydraulics?.total_head_loss_m, twin?.alarms?.length])

  const pumps = plm?.pumps as Record<string, unknown> | undefined
  const valves = plm?.valves as Record<string, unknown> | undefined
  const ops = plm?.operations as Record<string, unknown> | undefined
  const hydro = plm?.hydraulics as Record<string, unknown> | undefined

  return (
    <Shell title={subgroupTitle('operations', item, 'Operations')} subtitle="Live operations KPIs and equipment status">
      <div className="kpi-grid">
        <Kpi label="Link" value={connected ? 'Live' : 'Offline'} />
        {item === 'pumps' && (
          <>
            <Kpi label="Duty flow" value={`${Number((pumps?.duty_point as Record<string, number> | undefined)?.flow_m3h ?? 0).toFixed(1)} m³/h`} />
            <Kpi label="Head" value={`${Number((pumps?.duty_point as Record<string, number> | undefined)?.head_m ?? 0).toFixed(1)} m`} />
            <Kpi label="Efficiency" value={`${(Number(pumps?.efficiency ?? 0) * 100).toFixed(0)} %`} />
            <Kpi label="Power" value={`${pumps?.power_consumption_kw ?? '—'} kW`} />
          </>
        )}
        {item === 'valves' && (
          <>
            <Kpi label="Type" value={String(valves?.valve_type ?? '—')} />
            <Kpi label="DN" value={String(valves?.valve_diameter_dn ?? '—')} />
            <Kpi label="Opening" value={`${valves?.opening_percentage ?? '—'} %`} />
            <Kpi label="Count" value={String(valves?.mainline_valves ?? '—')} />
          </>
        )}
        {item === 'compressors' && <Kpi label="Status" value={String((plm?.digital_twin as Record<string, unknown> | undefined)?.compressor_status ?? 'standby')} />}
        {item === 'tanks' && (
          <>
            <Kpi label="TK-1" value="72 %" />
            <Kpi label="TK-2" value="55 %" />
          </>
        )}
        {item === 'energy' && (
          <>
            <Kpi label="Pump kW" value={String(pumps?.power_consumption_kw ?? '—')} />
            <Kpi label="Energy $/yr" value={String(pumps?.annual_energy_cost_usd ?? '—')} />
            <Kpi label="Efficiency" value={`${ops?.energy_efficiency_pct ?? '—'} %`} />
          </>
        )}
        {item === 'balance' && (
          <>
            <Kpi label="Inlet P" value={`${hydro?.pressure_inlet_bar ?? '—'} bar`} />
            <Kpi label="Outlet P" value={`${hydro?.pressure_outlet_bar ?? '—'} bar`} />
            <Kpi label="Flow" value={`${hydro?.flow_rate_m3h ?? '—'} m³/h`} />
            <Kpi label="ΔP" value={`${hydro?.pressure_drop_bar ?? '—'} bar`} />
          </>
        )}
        {(item === 'live' || item === 'network') && (
          <>
            <Kpi label="Availability" value={`${ops?.pipeline_availability_pct ?? '—'} %`} />
            <Kpi label="Throughput" value={`${ops?.current_throughput_m3_day ?? '—'} m³/d`} />
            <Kpi label="Incidents" value={String(ops?.active_incidents ?? '—')} />
          </>
        )}
      </div>
      <div className="module-actions">
        <button type="button" className="btn primary" onClick={onOpenTwin}>
          Open Live Twin
        </button>
        <button type="button" className="btn ghost" onClick={onAnalyze}>
          Re-solve Hydraulics
        </button>
      </div>
    </Shell>
  )
}

function TwinDetailView({ project, twin, itemId, onOpenTwin }: Props) {
  const item = itemId ?? 'health'
  const [plm, setPlm] = useState<Awaited<ReturnType<typeof fetchPlmOutputs>> | null>(null)
  useEffect(() => {
    if (!project) return
    fetchPlmOutputs(project.id).then(setPlm).catch(() => setPlm(null))
  }, [project?.id, twin?.alarms?.length])
  const health = plm?.asset_health as Record<string, unknown> | undefined
  const twinLive = plm?.digital_twin as Record<string, unknown> | undefined

  return (
    <Shell title={subgroupTitle('twin', item, 'Digital Twin')} subtitle="Asset health and equipment status from the twin">
      <div className="kpi-grid">
        {item === 'health' && (
          <>
            <Kpi label="System" value={`${health?.overall_system_health ?? '—'} %`} />
            <Kpi label="Pipe" value={`${health?.pipe_health_score ?? '—'} %`} />
            <Kpi label="Pump" value={`${health?.pump_health_score ?? '—'} %`} />
            <Kpi label="Valve" value={`${health?.valve_health_score ?? '—'} %`} />
            <Kpi label="Corrosion" value={`${health?.corrosion_percentage ?? '—'} %`} />
            <Kpi label="Inspection due" value={String(health?.inspection_due_date ?? '—')} />
          </>
        )}
        {item === 'valves' && (
          <>
            <Kpi label="Position" value="Open" />
            <Kpi label="Count" value={String((twinLive?.valve_status as unknown[] | undefined)?.length ?? 1)} />
          </>
        )}
        {item === 'pumps' && <Kpi label="Running" value="P-1 online" />}
        {item === 'tanks' && (
          <>
            <Kpi label="TK-1" value="72 %" />
            <Kpi label="TK-2" value="55 %" />
          </>
        )}
      </div>
      <div className="module-actions">
        <button type="button" className="btn primary" onClick={onOpenTwin}>
          Open 3D Twin
        </button>
      </div>
    </Shell>
  )
}

function ConstructionView({ project, onAnalyze, itemId }: Props) {
  const item = itemId ?? 'bom'
  const [bom, setBom] = useState<Awaited<ReturnType<typeof fetchBom>> | null>(null)
  const [plm, setPlm] = useState<Awaited<ReturnType<typeof fetchPlmOutputs>> | null>(null)
  useEffect(() => {
    if (!project) return
    fetchBom(project.id).then(setBom).catch(() => setBom(null))
    fetchPlmOutputs(project.id).then(setPlm).catch(() => setPlm(null))
  }, [project?.id, project?.diameter?.inner_diameter_m, project?.waypoints?.length])

  const cost = plm?.cost as Record<string, unknown> | undefined
  const construction = plm?.construction as Record<string, unknown> | undefined
  const env = plm?.environmental_impact as Record<string, unknown> | undefined

  return (
    <Shell title={subgroupTitle('construction', item, 'Construction')} subtitle="BOM, CAPEX, OPEX, carbon">
      {!bom ? (
        <div className="module-actions">
          <p className="empty">Need a routed/solved project for BOM.</p>
          <button type="button" className="btn primary" onClick={onAnalyze}>
            Solve design
          </button>
        </div>
      ) : (
        <>
          <div className="kpi-grid">
            {(item === 'bom' || item === 'takeoff') && (
              <>
                <Kpi label="Length" value={`${bom.length_km.toFixed(2)} km`} />
                <Kpi label="Material" value={bom.material.split('(')[0]} />
                <Kpi label="Steel" value={`${construction?.total_steel_required_t ?? '—'} t`} />
                <Kpi label="Welds" value={String(construction?.number_of_welds ?? '—')} />
              </>
            )}
            {item === 'capex' && <Kpi label="CAPEX" value={`$${bom.capex_usd.toLocaleString()}`} />}
            {item === 'opex' && <Kpi label="OPEX/yr" value={`$${bom.opex_usd_yr.toLocaleString()}`} />}
            {item === 'labor' && (
              <>
                <Kpi label="Labor hours" value={String(construction?.labor_hours ?? '—')} />
                <Kpi label="Labor $" value={`$${Number(cost?.labor_cost_usd ?? 0).toLocaleString()}`} />
              </>
            )}
            {item === 'equipment' && <Kpi label="Equipment hours" value={String(construction?.equipment_hours ?? '—')} />}
            {item === 'timeline' && <Kpi label="Schedule" value={`${bom.schedule_weeks} wk`} />}
            {item === 'carbon' && <Kpi label="CO₂e" value={`${bom.carbon_tco2e} t`} />}
            {(item === 'bom' || item === 'capex') && <Kpi label="Lifecycle $" value={`$${Number(cost?.lifecycle_cost_usd ?? 0).toLocaleString()}`} />}
            {item === 'carbon' && <Kpi label="Env risk" value={String(env?.environmental_risk_score ?? '—')} />}
          </div>
          {(item === 'bom' || item === 'takeoff') && (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Item</th>
                    <th>Qty</th>
                    <th>Unit</th>
                    <th>Notes</th>
                  </tr>
                </thead>
                <tbody>
                  {bom.lines.map((l) => (
                    <tr key={l.item}>
                      <td>{l.item}</td>
                      <td>{l.qty}</td>
                      <td>{l.unit}</td>
                      <td>{l.notes}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </Shell>
  )
}

function ReportsView({ project, onAnalyze, itemId }: Props) {
  const [pack, setPack] = useState<Awaited<ReturnType<typeof fetchPlmOutputs>> | null>(null)
  const [section, setSection] = useState<string>('project_info')
  const [err, setErr] = useState<string | null>(null)

  useEffect(() => {
    if (!project) return
    fetchPlmOutputs(project.id)
      .then((p) => {
        setPack(p)
        setErr(null)
      })
      .catch((e) => setErr(String(e)))
  }, [project?.id, project?.hydraulics?.total_head_loss_m])

  useEffect(() => {
    const map: Record<string, string> = {
      compliance: 'compliance',
      incident: 'leak_detection',
      daily: 'operations',
      weekly: 'operations',
      monthly: 'cost',
      pdf: 'project_info',
      excel: 'construction',
      csv: 'hydraulics',
    }
    if (itemId && map[itemId]) setSection(map[itemId])
  }, [itemId])

  const sections: Array<{ id: string; label: string }> = [
    { id: 'project_info', label: '1. Project' },
    { id: 'route', label: '2. Route' },
    { id: 'environment', label: '3. Environment' },
    { id: 'fluid', label: '4. Fluid' },
    { id: 'pipe_specification', label: '5. Pipe Spec' },
    { id: 'hydraulics', label: '6. Hydraulics' },
    { id: 'thermal', label: '7. Thermal' },
    { id: 'structural', label: '8. Structural' },
    { id: 'materials', label: '9. Materials' },
    { id: 'pumps', label: '10. Pumps' },
    { id: 'valves', label: '11. Valves' },
    { id: 'ai_predictions', label: '12. AI' },
    { id: 'digital_twin', label: '13. Twin' },
    { id: 'leak_detection', label: '14. Leak' },
    { id: 'asset_health', label: '15. Asset Health' },
    { id: 'construction', label: '16. Construction' },
    { id: 'cost', label: '17. Cost' },
    { id: 'environmental_impact', label: '18. Env Impact' },
    { id: 'compliance', label: '19. Compliance' },
    { id: 'operations', label: '20. Operations' },
  ]

  const data = pack ? (pack as Record<string, unknown>)[section] : null

  return (
    <Shell
      title={subgroupTitle('reports', itemId, 'Industrial Engineering Report')}
      subtitle="Problem · solution · data tables · graphs — full PLM pack"
    >
      {err && <p className="warn">{err}</p>}
      <section className="card" style={{ marginBottom: '1rem' }}>
        <h3 style={{ marginTop: 0 }}>Software research paper</h3>
        <p className="hint">
          Academic-style technical paper on <strong>PipeFlow Nexus itself</strong>: abstract, problem,
          architecture, algorithms (Darcy, etc.), implementation, evaluation, references —
          not a pipeline project report.
        </p>
        <div className="module-actions">
          <a className="btn primary" href={softwareReportUrl('html')} target="_blank" rel="noreferrer">
            Open research paper (HTML)
          </a>
          <a className="btn primary" href={softwareReportUrl('pdf')} target="_blank" rel="noreferrer">
            Download PDF
          </a>
          <a className="btn ghost" href={softwareReportUrl('markdown')} target="_blank" rel="noreferrer">
            Paper (Markdown)
          </a>
        </div>
      </section>
      {!project && <p className="empty">Open or create a project for the industrial pipeline report.</p>}
      {project && (
        <section className="card" style={{ marginBottom: '1rem' }}>
          <h3 style={{ marginTop: 0 }}>Complete industrial report</h3>
          <p className="hint">
            Includes problem statement, how we solve it, executive KPIs, hydraulics tables, elevation /
            pressure / head-loss / pump graphs, materials, cost, AI, twin snapshot, and compliance.
          </p>
          <div className="module-actions">
            <a className="btn primary" href={reportUrl(project.id, 'html')} target="_blank" rel="noreferrer">
              Open industrial HTML report
            </a>
            <a className="btn primary" href={reportUrl(project.id, 'pdf')} target="_blank" rel="noreferrer">
              Download industrial PDF
            </a>
            <a className="btn ghost" href={reportUrl(project.id, 'markdown')} target="_blank" rel="noreferrer">
              Download Markdown
            </a>
            {!project.hydraulics && (
              <button type="button" className="btn ghost" onClick={onAnalyze}>
                Run Solve first
              </button>
            )}
          </div>
        </section>
      )}
      {pack && (
        <>
          <div className="kpi-grid dash-kpis-plm" style={{ marginBottom: '0.85rem' }}>
            {pack.dashboard_cards.map((c) => (
              <Kpi
                key={c.id}
                label={c.label}
                value={`${c.value ?? '—'}${c.unit ? ` ${c.unit}` : ''}`}
                tone={c.tone}
              />
            ))}
          </div>
          <div className="btn-row" style={{ flexWrap: 'wrap', marginBottom: '0.75rem' }}>
            {sections.map((s) => (
              <button
                key={s.id}
                type="button"
                className={`btn ${section === s.id ? 'primary' : 'ghost'}`}
                onClick={() => setSection(s.id)}
              >
                {s.label}
              </button>
            ))}
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Field</th>
                  <th>Value</th>
                </tr>
              </thead>
              <tbody>
                {data && typeof data === 'object' && !Array.isArray(data) ? (
                  Object.entries(data as Record<string, unknown>)
                    .filter(([k]) => !['gps_coordinates', 'elevation_profile', 'hydraulic_grade_line', 'energy_grade_line', 'segments', 'pump_curve', 'insights', 'assets', 'bom_lines', 'checks', 'design_violations', 'sensor_status', 'valve_status', 'pump_status', 'recommendations', 'notes', 'reasons', 'standards', 'alternative_materials', 'inspection_requirements'].includes(k))
                    .map(([k, v]) => (
                      <tr key={k}>
                        <td>{k.replace(/_/g, ' ')}</td>
                        <td>{formatPlmValue(v)}</td>
                      </tr>
                    ))
                ) : (
                  <tr>
                    <td colSpan={2}>No data</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
          <p className="meta">Generated {pack.generated_at}</p>
        </>
      )}
    </Shell>
  )
}

function formatPlmValue(v: unknown): string {
  if (v == null) return '—'
  if (typeof v === 'number') return Number.isInteger(v) ? String(v) : v.toFixed(4).replace(/\.?0+$/, '')
  if (typeof v === 'boolean') return v ? 'Yes' : 'No'
  if (typeof v === 'object') return JSON.stringify(v)
  return String(v)
}

function StandardsView({ project, onAnalyze, itemId }: Props) {
  const item = itemId ?? 'checker'
  const [data, setData] = useState<Awaited<ReturnType<typeof fetchStandards>> | null>(null)
  useEffect(() => {
    if (!project) return
    fetchStandards(project.id).then(setData).catch(() => setData(null))
  }, [project?.id, project?.materials?.length, project?.hydraulics?.total_head_loss_m])

  const code = item.toUpperCase()
  const checks = (data?.checks ?? []).filter((c) => {
    if (item === 'checker' || item === 'validation') return true
    return c.code.toUpperCase().includes(code) || c.detail.toUpperCase().includes(code)
  })

  return (
    <Shell title={subgroupTitle('standards', item, 'Standards')} subtitle="Automated design checks">
      {!data ? (
        <button type="button" className="btn primary" onClick={onAnalyze}>
          Solve to enable checks
        </button>
      ) : (
        <>
          <div className="kpi-grid">
            <Kpi label="Overall" value={data.overall.toUpperCase()} />
            <Kpi label="Pass" value={String(data.summary.pass ?? 0)} />
            <Kpi label="Warn" value={String(data.summary.warn ?? 0)} />
            <Kpi label="Fail" value={String(data.summary.fail ?? 0)} />
            <Kpi label="Focus" value={code} />
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Status</th>
                  <th>Detail</th>
                </tr>
              </thead>
              <tbody>
                {(checks.length ? checks : data.checks).map((c, i) => (
                  <tr key={`${c.code}-${i}`} className={c.status === 'fail' ? 'selected' : ''}>
                    <td>{c.code}</td>
                    <td>{c.status}</td>
                    <td>{c.detail}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </Shell>
  )
}

function CollaborationView({ itemId }: Props) {
  const item = itemId ?? 'comments'
  const [state, setState] = useState<LocalEnterpriseState>(loadLocalState)
  const [text, setText] = useState('')
  const [task, setTask] = useState('')
  const persist = (next: LocalEnterpriseState) => {
    setState(next)
    saveLocalState(next)
  }
  return (
    <Shell title={subgroupTitle('collaboration', item, 'Collaboration')} subtitle="Comments, tasks, team">
      {(item === 'team' || item === 'review' || item === 'approvals' || item === 'changelog') && (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>User</th>
                <th>Role</th>
              </tr>
            </thead>
            <tbody>
              {state.users.map((u) => (
                <tr key={u.id}>
                  <td>{u.name}</td>
                  <td>{u.role}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {(item === 'comments' || item === 'review' || item === 'changelog') && (
        <div>
          <h3 className="dash-sub">Comments</h3>
          <div className="btn-row">
            <input className="field-inline" value={text} onChange={(e) => setText(e.target.value)} placeholder="Add comment" />
            <button
              type="button"
              className="btn primary"
              onClick={() => {
                if (!text.trim()) return
                persist({
                  ...state,
                  comments: [
                    { id: crypto.randomUUID(), text, author: 'You', at: new Date().toISOString() },
                    ...state.comments,
                  ],
                })
                setText('')
              }}
            >
              Post
            </button>
          </div>
          <ul className="alarm-list">
            {state.comments.map((c) => (
              <li key={c.id}>
                <strong>{c.author}</strong>
                <span>{c.text}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      {(item === 'tasks' || item === 'approvals') && (
        <div>
          <h3 className="dash-sub">Tasks</h3>
          <div className="btn-row">
            <input className="field-inline" value={task} onChange={(e) => setTask(e.target.value)} placeholder="New task" />
            <button
              type="button"
              className="btn primary"
              onClick={() => {
                if (!task.trim()) return
                persist({
                  ...state,
                  tasks: [{ id: crypto.randomUUID(), title: task, done: false }, ...state.tasks],
                })
                setTask('')
              }}
            >
              Add
            </button>
          </div>
          <ul className="alarm-list">
            {state.tasks.map((t) => (
              <li key={t.id}>
                <label>
                  <input
                    type="checkbox"
                    checked={t.done}
                    onChange={() =>
                      persist({
                        ...state,
                        tasks: state.tasks.map((x) => (x.id === t.id ? { ...x, done: !x.done } : x)),
                      })
                    }
                  />{' '}
                  {t.title}
                </label>
              </li>
            ))}
          </ul>
        </div>
      )}
    </Shell>
  )
}

function SecurityView({ itemId }: Props) {
  const item = itemId ?? 'users'
  const [state, setState] = useState(loadLocalState)
  return (
    <Shell title={subgroupTitle('security', item, 'Security')} subtitle="Users, roles & MFA policy (local demo)">
      {(item === 'users' || item === 'roles' || item === 'permissions') && (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>User</th>
                <th>Role</th>
                <th>MFA</th>
              </tr>
            </thead>
            <tbody>
              {state.users.map((u) => (
                <tr key={u.id}>
                  <td>{u.name}</td>
                  <td>
                    <select
                      value={u.role}
                      onChange={(e) => {
                        const next = {
                          ...state,
                          users: state.users.map((x) => (x.id === u.id ? { ...x, role: e.target.value } : x)),
                        }
                        setState(next)
                        saveLocalState(next)
                      }}
                    >
                      <option value="admin">admin</option>
                      <option value="engineer">engineer</option>
                      <option value="operator">operator</option>
                      <option value="viewer">viewer</option>
                    </select>
                  </td>
                  <td>Required</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {item === 'mfa' && <p className="hint">MFA is required for all users in this enterprise demo policy.</p>}
      {item === 'audit' && (
        <ul className="alarm-list">
          <li><strong>Audit</strong><span>Role changes and alarm ACKs are retained locally in this session.</span></li>
          <li><strong>Policy</strong><span>Admin can elevate roles; operators cannot change permissions.</span></li>
        </ul>
      )}
      {(item === 'keys' || item === 'certs') && (
        <div className="kpi-grid">
          <Kpi label="API keys" value="2 active" />
          <Kpi label="Certificates" value="TLS demo" />
          <Kpi label="Rotation" value="90 days" />
        </div>
      )}
    </Shell>
  )
}

function IntegrationsView({ itemId }: Props) {
  const item = itemId ?? 'erp'
  const [state, setState] = useState(loadLocalState)
  const focusKey = INTEGRATION_KEY_MAP[item]
  const entries = Object.entries(state.integrations).filter(([k]) => !focusKey || k === focusKey)

  return (
    <Shell title={subgroupTitle('integrations', item, 'Integrations')} subtitle="Toggle enterprise connectors (local demo)">
      <div className="table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th>Integration</th>
              <th>Enabled</th>
            </tr>
          </thead>
          <tbody>
            {entries.map(([name, on]) => (
              <tr key={name} className={name === focusKey ? 'selected' : ''}>
                <td>{name}</td>
                <td>
                  <input
                    type="checkbox"
                    checked={on}
                    onChange={() => {
                      const next = {
                        ...state,
                        integrations: { ...state.integrations, [name]: !on },
                      }
                      setState(next)
                      saveLocalState(next)
                    }}
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="hint">{focusKey ? `${focusKey} connector settings` : 'All connectors'}</p>
    </Shell>
  )
}

function AdminView({ connected, itemId }: Props) {
  const item = itemId ?? 'monitor'
  const [health, setHealth] = useState<Record<string, unknown> | null>(null)
  useEffect(() => {
    fetchEnterpriseHealth().then(setHealth).catch(() => setHealth(null))
  }, [connected])

  return (
    <Shell title={subgroupTitle('admin', item, 'Administration')} subtitle="Organization & platform controls">
      <div className="kpi-grid">
        <Kpi label="API" value={String(health?.api ?? '—')} />
        <Kpi label="Projects" value={String(health?.projects ?? '—')} />
        <Kpi label="Sensors" value={String(health?.sensors ?? '—')} />
        <Kpi label="Alarms" value={String(health?.alarms_active ?? '—')} />
        <Kpi label="Twin" value={String(health?.twin ?? '—')} />
        <Kpi label="WS" value={connected ? 'Live' : 'Down'} />
      </div>
      {item === 'org' && <p className="hint">Organization: PipeFlow Demo Client · Edition Enterprise PLM</p>}
      {item === 'sites' && <p className="hint">Sites: Gulf Coast corridor · Household demo site</p>}
      {item === 'licenses' && <p className="hint">License: Enterprise evaluation · modules unlocked</p>}
      {item === 'backup' && <p className="hint">Projects persist to ~/.pipeflow-nexus/projects.json — copy that file to backup.</p>}
      {item === 'logs' && <p className="hint">API logs stream on the pipeflow-api process; sensor sim writes readings every 1.5s.</p>}
      {item === 'db' && <p className="hint">Design store is JSON-file backed (or ephemeral when PIPEFLOW_EPHEMERAL=1).</p>}
      {item === 'monitor' && <p className="hint">System monitoring reflects live twin + enterprise health endpoint.</p>}
    </Shell>
  )
}

function HelpView({ onOpenDesigner, onOpenTwin, itemId }: Props) {
  const item = itemId ?? 'docs'
  return (
    <Shell title={subgroupTitle('help', item, 'Help')} subtitle="PipeFlow Nexus Enterprise">
      {item === 'docs' && (
        <p className="hint">
          Use Dashboard KPIs for ops at a glance, Designer to draw & solve, Reports for the full 20-section PLM pack,
          and Digital Twin for live pressures.
        </p>
      )}
      {item === 'tutorials' && (
        <ol className="hint">
          <li>Create a project (household or transmission)</li>
          <li>Draw or import a route</li>
          <li>Run Solve</li>
          <li>Open Reports → download HTML PLM pack</li>
        </ol>
      )}
      {item === 'shortcuts' && (
        <ul className="alarm-list">
          <li><strong>Sidebar</strong><span>Click section to expand; click subgroup to change the page body</span></li>
          <li><strong>Designer</strong><span>Draw ON to add waypoints; Analyze to solve</span></li>
        </ul>
      )}
      {item === 'support' && <p className="hint">Support: open an issue in the pipeflow-nexus repo or contact your platform admin.</p>}
      {item === 'about' && <p className="hint">PipeFlow Nexus Enterprise PLM — FastAPI + React digital twin & design workbench.</p>}
      <div className="module-actions">
        <button type="button" className="btn primary" onClick={onOpenDesigner}>
          Open Designer
        </button>
        <button type="button" className="btn ghost" onClick={onOpenTwin}>
          Open Twin
        </button>
      </div>
    </Shell>
  )
}

