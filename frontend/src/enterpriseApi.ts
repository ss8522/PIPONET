const API = import.meta.env.VITE_API_URL ?? ''

async function json<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API}/api${path}`, init)
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export function fetchPlmOutputs(projectId: string) {
  return json<{
    generated_at: string
    dashboard_cards: Array<{ id: string; label: string; value: string | number; unit: string; tone?: string }>
    project_info: Record<string, unknown>
    route: Record<string, unknown>
    environment: Record<string, unknown>
    fluid: Record<string, unknown>
    pipe_specification: Record<string, unknown>
    hydraulics: Record<string, unknown>
    thermal: Record<string, unknown>
    structural: Record<string, unknown>
    materials: Record<string, unknown>
    pumps: Record<string, unknown>
    valves: Record<string, unknown>
    ai_predictions: Record<string, unknown>
    digital_twin: Record<string, unknown>
    leak_detection: Record<string, unknown>
    asset_health: Record<string, unknown>
    construction: Record<string, unknown>
    cost: Record<string, unknown>
    environmental_impact: Record<string, unknown>
    compliance: Record<string, unknown>
    operations: Record<string, unknown>
  }>(`/enterprise/projects/${projectId}/plm-outputs`)
}

export function fetchEnvironment(projectId: string) {
  return json<Record<string, unknown>>(`/enterprise/projects/${projectId}/environment`)
}

export function fetchBom(projectId: string) {
  return json<{
    length_km: number
    material: string
    lines: Array<{ item: string; qty: number; unit: string; notes: string }>
    capex_usd: number
    opex_usd_yr: number
    carbon_tco2e: number
    schedule_weeks: number
  }>(`/enterprise/projects/${projectId}/bom`)
}

export function fetchStandards(projectId: string) {
  return json<{
    overall: string
    summary: Record<string, number>
    checks: Array<{ code: string; status: string; detail: string }>
  }>(`/enterprise/projects/${projectId}/standards`)
}

export function fetchSimulation(projectId: string, scenario: string) {
  return json<{
    scenario: string
    frames: Array<{ t: number; points: Array<{ station_km: number; pressure_bar: number }> }>
    message?: string
  }>(`/enterprise/projects/${projectId}/simulation?scenario=${scenario}`)
}

export function fetchAi(projectId?: string) {
  const q = projectId ? `?project_id=${projectId}` : ''
  return json<{ insights: Array<Record<string, unknown>> }>(`/enterprise/ai${q}`)
}

export function fetchAssets(projectId?: string) {
  const q = projectId ? `?project_id=${projectId}` : ''
  return json<Array<Record<string, unknown>>>(`/enterprise/assets${q}`)
}

export function fetchScadaStatus() {
  return json<{
    protocols: Array<Record<string, unknown>>
    devices: Array<Record<string, unknown>>
  }>('/enterprise/scada/status')
}

export function fetchComponents() {
  return json<Array<Record<string, unknown>>>('/enterprise/components')
}

export function fetchEnterpriseHealth() {
  return json<Record<string, unknown>>('/enterprise/health')
}

export function ackAlarm(alarmId: string) {
  return json(`/enterprise/alarms/${alarmId}/ack`, { method: 'POST' })
}

export function listDesignProjects() {
  return json<Array<Record<string, unknown>>>('/design/projects')
}

// Local collaboration / security / integrations store
const LS_KEY = 'pipeflow-nexus-enterprise'

export type LocalEnterpriseState = {
  comments: Array<{ id: string; text: string; author: string; at: string }>
  tasks: Array<{ id: string; title: string; done: boolean }>
  users: Array<{ id: string; name: string; role: string }>
  integrations: Record<string, boolean>
}

export function loadLocalState(): LocalEnterpriseState {
  try {
    const raw = localStorage.getItem(LS_KEY)
    if (raw) return JSON.parse(raw)
  } catch {
    /* ignore */
  }
  return {
    comments: [],
    tasks: [],
    users: [
      { id: 'u1', name: 'Admin', role: 'admin' },
      { id: 'u2', name: 'Engineer', role: 'engineer' },
      { id: 'u3', name: 'Operator', role: 'operator' },
    ],
    integrations: {
      ERP: false,
      CMMS: false,
      SAP: false,
      'GIS Services': true,
      'Weather APIs': true,
      'CAD Import': true,
      BIM: false,
      'External Databases': false,
    },
  }
}

export function saveLocalState(state: LocalEnterpriseState) {
  localStorage.setItem(LS_KEY, JSON.stringify(state))
}
