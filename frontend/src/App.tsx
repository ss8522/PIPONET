import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  bar,
  fetchGeoJSON,
  fetchTwin,
  twinWebSocketUrl,
  type GeoJSONFeatureCollection,
  type TwinState,
} from './api'
import {
  analyzeProject,
  createProject,
  DEMO_WAYPOINTS,
  fetchFluids,
  getProject,
  importRouteFile,
  listProjects,
  reportUrl,
  setRoute,
  updateProject,
  type DesignProject,
  type FluidInfo,
  type ProjectScale,
  type RouteWaypoint,
} from './designApi'
import { DesignPanel } from './DesignPanel'
import { DesignerMap } from './DesignerMap'
import { EnterpriseSidebar } from './EnterpriseSidebar'
import { ModuleWorkspace } from './ModuleWorkspace'
import { findSection, type NavSectionId } from './nav'
import { PipelineGlobe } from './PipelineGlobe'
import { ResultsDock } from './ResultsDock'
import './App.css'

export default function App() {
  const [section, setSection] = useState<NavSectionId>('dashboard')
  const [itemId, setItemId] = useState<string | null>('overview')
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)

  const [twin, setTwin] = useState<TwinState | null>(null)
  const [geojson, setGeojson] = useState<GeoJSONFeatureCollection | null>(null)
  const [connected, setConnected] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const [fluids, setFluids] = useState<FluidInfo[]>([])
  const [project, setProject] = useState<DesignProject | null>(null)
  const [waypoints, setWaypoints] = useState<RouteWaypoint[]>([])
  const [busy, setBusy] = useState(false)
  const [lengthKm, setLengthKm] = useState<number | null>(null)
  const [drawMode, setDrawMode] = useState(true)
  const [selectedIndex, setSelectedIndex] = useState<number | null>(null)
  const [selectedSegment, setSelectedSegment] = useState<number | null>(null)

  const opsSections = section === 'twin' || section === 'operations' || section === 'alarms' || section === 'gis'

  const refreshGeo = useCallback(async () => {
    try {
      const g = await fetchGeoJSON()
      setGeojson(g)
      setError(null)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load geojson')
    }
  }, [])

  useEffect(() => {
    fetchFluids()
      .then(setFluids)
      .catch(() => undefined)

    const bootstrap = async () => {
      try {
        const existing = await listProjects()
        let p =
          existing[0] ??
          (await createProject({
            name: 'Gulf Coast Demo Design',
            scale: 'transmission',
            medium: 'water',
            flow_m3s: 0.15,
            pressure_pa: 1.0e6,
            temperature_k: 293.15,
            lifetime_years: 30,
            budget_tier: 'medium',
            seed_route: true,
          }))

        if ((p.waypoints?.length ?? 0) < 2 && (p.scale ?? 'transmission') === 'transmission') {
          const routed = await setRoute(p.id, DEMO_WAYPOINTS)
          p = routed.project
          setLengthKm(routed.length_m / 1000)
        } else if (p.elevation?.total_length_m) {
          setLengthKm(p.elevation.total_length_m / 1000)
        } else {
          setLengthKm(null)
        }

        if (!p.hydraulics && (p.waypoints?.length ?? 0) >= 2) {
          try {
            const analyzed = await analyzeProject(p.id)
            p = analyzed.project
            if (analyzed.elevation) setLengthKm(analyzed.elevation.total_length_m / 1000)
          } catch {
            /* route may still be incomplete */
          }
        }

        setProject(p)
        setWaypoints(p.waypoints ?? [])
      } catch (e) {
        setError(e instanceof Error ? e.message : 'Design API offline')
      }
    }
    void bootstrap()
  }, [])

  useEffect(() => {
    fetchTwin()
      .then(setTwin)
      .catch(() => undefined)
    refreshGeo()
  }, [refreshGeo])

  useEffect(() => {
    let ws: WebSocket | null = null
    let closed = false
    let retry: number | undefined
    const connect = () => {
      if (closed) return
      try {
        ws = new WebSocket(twinWebSocketUrl())
      } catch {
        retry = window.setTimeout(connect, 2000)
        return
      }
      ws.onopen = () => setConnected(true)
      ws.onclose = () => {
        setConnected(false)
        retry = window.setTimeout(connect, 3000)
      }
      ws.onerror = () => ws?.close()
      ws.onmessage = (ev) => {
        try {
          setTwin(JSON.parse(ev.data) as TwinState)
          refreshGeo()
        } catch {
          /* ignore */
        }
      }
    }
    connect()
    const poll = window.setInterval(() => {
      fetchTwin()
        .then(setTwin)
        .catch(() => undefined)
      if (opsSections) refreshGeo()
    }, 2500)
    return () => {
      closed = true
      if (retry) clearTimeout(retry)
      clearInterval(poll)
      ws?.close()
    }
  }, [opsSections, refreshGeo])

  const persistRoute = useCallback(
    async (pts: RouteWaypoint[]) => {
      if (!project || pts.length < 2) return
      const res = await setRoute(project.id, pts)
      setProject(res.project)
      setLengthKm(res.length_m / 1000)
    },
    [project],
  )

  const onAddWaypoint = useCallback(
    (wp: RouteWaypoint) => {
      setWaypoints((prev) => {
        const next = [...prev, wp]
        setSelectedIndex(next.length - 1)
        if (next.length >= 2 && project) {
          void persistRoute(next).catch((e) =>
            setError(e instanceof Error ? e.message : 'Route save failed'),
          )
        }
        return next
      })
    },
    [persistRoute, project],
  )

  const onDesignChange = async (patch: Partial<DesignProject>) => {
    if (!project) return
    setProject({ ...project, ...patch })
    try {
      const updated = await updateProject(project.id, patch)
      setProject((p) => (p ? { ...p, ...updated, waypoints: p.waypoints } : updated))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Update failed')
    }
  }

  const onImport = async (file: File) => {
    if (!project) return
    setBusy(true)
    try {
      const res = await importRouteFile(project.id, file)
      setProject(res.project)
      setWaypoints(res.project.waypoints)
      setLengthKm(res.length_m / 1000)
      setSelectedIndex(null)
      setSelectedSegment(null)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Import failed')
    } finally {
      setBusy(false)
    }
  }

  const onAnalyze = async () => {
    if (!project) return
    setBusy(true)
    try {
      if (waypoints.length >= 2) await persistRoute(waypoints)
      const res = await analyzeProject(project.id)
      setProject(res.project)
      setWaypoints(res.project.waypoints)
      if (res.elevation) setLengthKm(res.elevation.total_length_m / 1000)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Analyze failed')
    } finally {
      setBusy(false)
    }
  }

  const onSaveProject = async () => {
    if (!project) return
    setBusy(true)
    try {
      if (waypoints.length >= 2) {
        const routed = await setRoute(project.id, waypoints)
        setLengthKm(routed.length_m / 1000)
      }
      const saved = await updateProject(project.id, {
        name: project.name,
        scale: project.scale,
        medium: project.medium,
        flow_m3s: project.flow_m3s,
        pressure_pa: project.pressure_pa,
        temperature_k: project.temperature_k,
        lifetime_years: project.lifetime_years,
        budget_tier: project.budget_tier,
      })
      setProject({ ...saved, waypoints, hydraulics: project.hydraulics, diameter: project.diameter, materials: project.materials, elevation: project.elevation })
      setError(null)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Save failed')
    } finally {
      setBusy(false)
    }
  }

  const loadProjectById = async (id: string) => {
    try {
      const p = await getProject(id)
      setProject(p)
      setWaypoints(p.waypoints ?? [])
      if (p.elevation?.total_length_m) setLengthKm(p.elevation.total_length_m / 1000)
      else setLengthKm(null)
      setSelectedIndex(null)
      setSelectedSegment(null)
      setError(null)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not open project')
    }
  }

  const onCreateProject = async (opts: { name: string; scale: ProjectScale }) => {
    setBusy(true)
    try {
      const p = await createProject({
        name: opts.name,
        scale: opts.scale,
        medium: 'water',
        seed_route: true,
      })
      setProject(p)
      setWaypoints(p.waypoints ?? [])
      setSelectedIndex(null)
      setSelectedSegment(null)
      if ((p.waypoints?.length ?? 0) >= 2) {
        try {
          const analyzed = await analyzeProject(p.id)
          setProject(analyzed.project)
          setWaypoints(analyzed.project.waypoints)
          if (analyzed.elevation) setLengthKm(analyzed.elevation.total_length_m / 1000)
        } catch {
          setLengthKm(null)
        }
      }
      navigate('designer', 'draw')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Create failed')
    } finally {
      setBusy(false)
    }
  }

  const applyWaypoints = async (next: RouteWaypoint[]) => {
    setWaypoints(next)
    setProject((p) => (p ? { ...p, waypoints: next, hydraulics: null, elevation: null } : p))
    if (next.length >= 2) {
      try {
        await persistRoute(next)
      } catch (e) {
        setError(e instanceof Error ? e.message : 'Route save failed')
      }
    } else {
      setLengthKm(null)
    }
  }

  const navigate = (sec: NavSectionId, item?: string) => {
    setSection(sec)
    setItemId(item ?? findSection(sec).items[0]?.id ?? null)
  }

  const subtitle = useMemo(() => {
    const sec = findSection(section)
    const item = sec.items.find((i) => i.id === itemId)?.label
    return item ? `${sec.label} · ${item}` : sec.label
  }, [section, itemId])

  const junctions = twin?.network.junctions ?? []
  const readings = twin?.sensor_readings ?? {}
  const alarms = twin?.alarms ?? []
  const critical = alarms.filter((a) => a.severity === 'critical' || a.severity === 'warning')

  useEffect(() => {
    if (section === 'designer') {
      if (itemId === 'draw' || itemId === 'snap' || itemId === 'editor') setDrawMode(true)
      if (itemId === 'junctions' || itemId === 'branches' || itemId === 'loops') setDrawMode(false)
    }
    if (section === 'gis' && itemId === 'import') setDrawMode(false)
  }, [section, itemId])

  const item = itemId ?? ''
  const showDesigner =
    section === 'designer' ||
    (section === 'gis' && !['3d', 'satellite'].includes(item))
  const showTwin =
    (section === 'twin' && ['', 'live3d', 'sensors', 'flow', 'heatmap'].includes(item)) ||
    (section === 'operations' && ['', 'live', 'network'].includes(item)) ||
    (section === 'gis' && ['3d', 'satellite'].includes(item))

  return (
    <div className="shell enterprise">
      <EnterpriseSidebar
        collapsed={sidebarCollapsed}
        section={section}
        itemId={itemId}
        onToggleCollapsed={() => setSidebarCollapsed((c) => !c)}
        onNavigate={navigate}
      />

      <div className="ent-main">
        <header className="topbar">
          <div className="brand">
            <span className="brand-mark" />
            <div>
              <h1>PipeFlow Nexus Enterprise</h1>
              <p>{subtitle}</p>
            </div>
          </div>
          <div className="status-cluster">
            <span className={`pill ${connected ? 'live' : 'down'}`}>
              {connected ? 'LIVE' : 'OFFLINE'}
            </span>
            {showDesigner && (
              <span className={`pill ${drawMode ? 'live' : 'muted'}`}>
                {drawMode ? 'DRAW' : 'SELECT'}
              </span>
            )}
            {(showTwin || section === 'alarms') && (
              <>
                <span className="pill muted">{junctions.length} junctions</span>
                <span className={`pill ${critical.length ? 'alarm' : 'muted'}`}>
                  {critical.length} alarms
                </span>
              </>
            )}
          </div>
        </header>

        {error && (
          <div className="banner">
            {error}
            <button type="button" className="banner-close" onClick={() => setError(null)}>
              dismiss
            </button>
          </div>
        )}

        {showDesigner ? (
          <main className="workbench">
            <DesignPanel
              fluids={fluids}
              project={project ? { ...project, waypoints } : null}
              waypoints={waypoints}
              busy={busy}
              drawMode={drawMode}
              selectedIndex={selectedIndex}
              selectedSegment={selectedSegment}
              lengthKm={lengthKm}
              onChange={onDesignChange}
              onImport={onImport}
              onAnalyze={onAnalyze}
              onSave={() => void onSaveProject()}
              onToggleDraw={() => setDrawMode((d) => !d)}
              onSelectWaypoint={setSelectedIndex}
              onSelectSegment={setSelectedSegment}
              onUndoLast={() => {
                const next = waypoints.slice(0, -1)
                setSelectedIndex(null)
                void applyWaypoints(next)
              }}
              onDeleteSelected={() => {
                if (selectedIndex == null) return
                const next = waypoints.filter((_, i) => i !== selectedIndex)
                setSelectedIndex(null)
                void applyWaypoints(next)
              }}
              onClearRoute={() => {
                setWaypoints([])
                setLengthKm(null)
                setSelectedIndex(null)
                setSelectedSegment(null)
                setProject((p) =>
                  p
                    ? {
                        ...p,
                        waypoints: [],
                        elevation: null,
                        hydraulics: null,
                        materials: [],
                        diameter: null,
                      }
                    : p,
                )
                if (project) {
                  void updateProject(project.id, { waypoints: [] })
                    .then((saved) => {
                      setProject({
                        ...saved,
                        waypoints: [],
                        elevation: null,
                        hydraulics: null,
                        materials: [],
                        diameter: null,
                      })
                    })
                    .catch((e) =>
                      setError(e instanceof Error ? e.message : 'Clear route failed'),
                    )
                }
              }}
              onReport={(format) => {
                if (!project) return
                window.open(reportUrl(project.id, format), '_blank')
              }}
            />
            <section className="workbench-center">
              <DesignerMap
                waypoints={waypoints}
                segments={project?.hydraulics?.segments}
                selectedIndex={selectedIndex}
                selectedSegment={selectedSegment}
                drawMode={drawMode}
                scale={project?.scale ?? 'transmission'}
                onAddWaypoint={onAddWaypoint}
                onSelectWaypoint={setSelectedIndex}
                onSelectSegment={setSelectedSegment}
              />
              <ResultsDock
                project={project ? { ...project, waypoints } : null}
                selectedSegment={selectedSegment}
                onSelectSegment={setSelectedSegment}
                focusTab={
                  item === 'elevation' || item === 'terrain'
                    ? 'charts'
                    : item === 'layers' || item === 'measure' || item === 'coords'
                      ? 'table'
                      : item === 'import'
                        ? 'summary'
                        : undefined
                }
              />
            </section>
          </main>
        ) : showTwin ? (
          <main className="layout">
            <section className="map-panel">
              <PipelineGlobe twin={twin} geojson={geojson} />
            </section>
            <aside className="side">
              <section className="card">
                <h2>
                  {item === 'sensors'
                    ? 'Sensor overlay'
                    : item === 'valves'
                      ? 'Valve status'
                      : item === 'pumps'
                        ? 'Pump status'
                        : item === 'tanks'
                          ? 'Tank levels'
                          : item === 'heatmap' || item === 'flow'
                            ? 'Live pressures'
                            : section === 'operations'
                              ? 'Operations live'
                              : 'Live pressures'}
                </h2>
                <ul className="sensor-list">
                  {junctions.map((j) => {
                    const reading =
                      readings[`PT-${j.id}`] ??
                      Object.values(readings).find((r) => r.sensor_id.includes(j.id))
                    const pa = reading?.value ?? j.pressure_pa
                    return (
                      <li key={j.id} className={`sensor ${j.status}`}>
                        <div>
                          <strong>{j.label}</strong>
                          <span>{j.id}</span>
                        </div>
                        <div className="value">{bar(pa)}</div>
                      </li>
                    )
                  })}
                </ul>
              </section>
              {(item === 'tanks' || section === 'operations') && (
                <section className="card">
                  <h2>Tank levels</h2>
                  <div className="kpi-grid">
                    <KpiLite label="TK-1" value="72%" />
                    <KpiLite label="TK-2" value="55%" />
                  </div>
                </section>
              )}
              <section className="card">
                <h2>Alarms</h2>
                {alarms.length === 0 ? (
                  <p className="empty">No active alarms</p>
                ) : (
                  <ul className="alarm-list">
                    {[...alarms].reverse().slice(0, 8).map((a) => (
                      <li key={a.id} className={a.severity}>
                        <strong>{a.severity}</strong>
                        <span>{a.message}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            </aside>
          </main>
        ) : (
          <ModuleWorkspace
            section={section}
            itemId={itemId}
            fluids={fluids}
            project={project ? { ...project, waypoints } : null}
            twin={twin}
            connected={connected}
            onOpenDesigner={() => navigate('designer', 'draw')}
            onOpenTwin={() => navigate('twin', 'live3d')}
            onAnalyze={onAnalyze}
            onRefreshTwin={() => {
              fetchTwin().then(setTwin).catch(() => undefined)
            }}
            onProjectPatched={(p) => {
              setProject(p)
              setWaypoints(p.waypoints ?? [])
            }}
            onSelectProject={(id) => {
              void loadProjectById(id).then(() => navigate('designer', 'draw'))
            }}
            onCreateProject={onCreateProject}
          />
        )}
      </div>
    </div>
  )
}

function KpiLite({ label, value }: { label: string; value: string }) {
  return (
    <div className="kpi">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  )
}
