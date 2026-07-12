export type AssetStatus = 'ok' | 'warning' | 'alarm' | 'offline'

export interface Junction {
  id: string
  label: string
  pressure_pa: number | null
  elevation_m: number
  lat: number | null
  lon: number | null
  status: AssetStatus
}

export interface Segment {
  id: string
  label: string
  length_m: number
  diameter_m: number
  from_junction: string
  to_junction: string
  flow_m3s: number | null
  head_loss_m: number | null
  status: AssetStatus
}

export interface SensorReading {
  sensor_id: string
  tag: string
  value: number
  unit: string
  timestamp: string
}

export interface Alarm {
  id: string
  severity: string
  message: string
  asset_id: string | null
  timestamp: string
  acknowledged: boolean
}

export interface TwinState {
  network: {
    id: string
    name: string
    segments: Segment[]
    junctions: Junction[]
    updated_at: string
  }
  sensor_readings: Record<string, SensorReading>
  alarms: Alarm[]
  simulation_snapshot: Record<string, unknown>
}

export interface GeoJSONFeatureCollection {
  type: 'FeatureCollection'
  features: Array<{
    type: 'Feature'
    geometry: {
      type: 'Point' | 'LineString'
      coordinates: number[] | number[][]
    }
    properties: Record<string, unknown>
  }>
}

const API = import.meta.env.VITE_API_URL ?? ''

export async function fetchTwin(): Promise<TwinState> {
  const res = await fetch(`${API}/api/twin`)
  if (!res.ok) throw new Error(`twin fetch failed: ${res.status}`)
  return res.json()
}

export async function fetchGeoJSON(): Promise<GeoJSONFeatureCollection> {
  const res = await fetch(`${API}/api/twin/geojson`)
  if (!res.ok) throw new Error(`geojson fetch failed: ${res.status}`)
  return res.json()
}

export function twinWebSocketUrl(): string {
  const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
  const host = import.meta.env.VITE_WS_HOST ?? window.location.host
  // Dev: vite proxies /ws → backend
  if (!import.meta.env.VITE_API_URL) {
    return `${proto}://${window.location.host}/ws/twin`
  }
  return `${proto}://${host}/ws/twin`
}

export function bar(pa: number | null | undefined): string {
  if (pa == null) return '—'
  return `${(pa / 1e5).toFixed(2)} bar`
}
