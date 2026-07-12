export type FluidMedium =
  | 'water'
  | 'crude_oil'
  | 'diesel'
  | 'natural_gas'
  | 'hydrogen'
  | 'lng'
  | 'lpg'
  | 'steam'
  | 'co2'
  | 'slurry'
  | 'chemical'
  | 'wastewater'

export type BudgetTier = 'low' | 'medium' | 'high'

export type ProjectScale = 'transmission' | 'distribution' | 'household'

export interface RouteWaypoint {
  lon: number
  lat: number
  elev_m?: number | null
  label?: string | null
}

export interface FluidInfo {
  id: FluidMedium
  label: string
  description: string
  density_kg_m3: number
  kin_visc_m2s: number
  velocity_min_m_s: number
  velocity_max_m_s: number
  typical_standards: string[]
}

export interface MaterialRecommendation {
  material_id: string
  name: string
  score: number
  reasons: string[]
  corrosion_resistance: string
  relative_cost: number
  expected_life_years: number
  standards: string[]
}

export interface DiameterRecommendation {
  inner_diameter_m: number
  outer_diameter_m: number
  wall_thickness_m: number
  nominal_size_in: number | null
  schedule: string | null
  sdr: string | null
  velocity_m_s: number
  weight_kg_per_m: number
  notes: string[]
}

export interface ElevationProfile {
  points: RouteWaypoint[]
  total_length_m: number
  min_elev_m: number
  max_elev_m: number
  rise_m: number
  fall_m: number
  max_slope_pct: number
}

export interface SegmentHydraulics {
  segment_id: string
  from_index: number
  to_index: number
  length_m: number
  diameter_m: number
  velocity_m_s: number
  reynolds: number
  friction_factor: number
  head_loss_m: number
  pressure_drop_pa: number
  station_start_m: number
  station_end_m: number
  cumulative_head_loss_m: number
  pressure_end_pa: number | null
  slope_pct: number
  warnings: string[]
}

export interface HydraulicAnalysis {
  total_length_m: number
  total_head_loss_m: number
  total_pressure_drop_pa: number
  density_kg_m3: number
  kin_visc_m2s: number
  warnings: string[]
  segments: SegmentHydraulics[]
}

export interface DesignProject {
  id: string
  name: string
  scale: ProjectScale
  medium: FluidMedium
  flow_m3s: number
  pressure_pa: number
  temperature_k: number
  lifetime_years: number
  budget_tier: BudgetTier
  waypoints: RouteWaypoint[]
  materials: MaterialRecommendation[]
  diameter: DiameterRecommendation | null
  hydraulics: HydraulicAnalysis | null
  elevation: ElevationProfile | null
  updated_at?: string
  created_at?: string
}

const API = import.meta.env.VITE_API_URL ?? ''

async function json<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API}/api${path}`, init)
  if (!res.ok) {
    const text = await res.text()
    throw new Error(text || `HTTP ${res.status}`)
  }
  return res.json()
}

/** Matches twin Gulf Coast corridor — used when bootstrapping a design. */
export const DEMO_WAYPOINTS: RouteWaypoint[] = [
  { lon: -94.9774, lat: 29.7355, elev_m: 8, label: 'Baytown Terminal' },
  { lon: -94.8908, lat: 29.8477, elev_m: 15, label: 'Mont Belvieu' },
  { lon: -94.8874, lat: 30.0466, elev_m: 22, label: 'Dayton Junction' },
  { lon: -94.7955, lat: 30.058, elev_m: 18, label: 'Liberty Pump' },
  { lon: -94.1266, lat: 30.0802, elev_m: 6, label: 'Beaumont Receipt' },
]

export function fetchFluids(): Promise<FluidInfo[]> {
  return json('/design/fluids')
}

export function listProjects(): Promise<DesignProject[]> {
  return json('/design/projects')
}

export function createProject(
  body: Partial<DesignProject> & { seed_route?: boolean },
): Promise<DesignProject> {
  return json('/design/projects', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export function getProject(id: string): Promise<DesignProject> {
  return json(`/design/projects/${id}`)
}

export function updateProject(
  id: string,
  body: Partial<DesignProject>,
): Promise<DesignProject> {
  return json(`/design/projects/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export function setRoute(id: string, waypoints: RouteWaypoint[]) {
  return json<{ ok: boolean; length_m: number; project: DesignProject }>(
    `/design/projects/${id}/route`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ waypoints }),
    },
  )
}

export async function importRouteFile(id: string, file: File) {
  const form = new FormData()
  form.append('file', file)
  const res = await fetch(`${API}/api/design/projects/${id}/import`, {
    method: 'POST',
    body: form,
  })
  if (!res.ok) throw new Error(await res.text())
  return res.json() as Promise<{ project: DesignProject; length_m: number }>
}

export function analyzeProject(id: string) {
  return json<{
    materials: MaterialRecommendation[]
    diameter: DiameterRecommendation
    hydraulics: HydraulicAnalysis
    elevation: ElevationProfile
    project: DesignProject
  }>(`/design/projects/${id}/analyze`, { method: 'POST' })
}

export function reportUrl(id: string, format: 'markdown' | 'html' | 'pdf' = 'markdown') {
  return `${API}/api/design/projects/${id}/report?format=${format}`
}

/** Software product / production report (about the app itself). */
export function softwareReportUrl(format: 'html' | 'markdown' | 'pdf' = 'html') {
  return `${API}/api/docs/software-report?format=${format}`
}
