/** Helpers for sidebar subgroup (itemId) focusing across enterprise modules. */

import { findSection, type NavSectionId } from './nav'

export function subgroupTitle(section: NavSectionId, itemId: string | null | undefined, fallback: string) {
  if (!itemId) return fallback
  return findSection(section).items.find((i) => i.id === itemId)?.label ?? fallback
}

export const FLUID_ITEM_MAP: Record<string, string> = {
  water: 'water',
  crude: 'crude_oil',
  gas: 'natural_gas',
  h2: 'hydrogen',
  lpg: 'lpg',
  lng: 'lng',
  steam: 'steam',
  chem: 'chemical',
  slurry: 'slurry',
}

export const MATERIAL_TYPE_MAP: Record<string, string> = {
  pipe: 'pipe',
  schedules: 'pipe',
  coatings: 'coating',
  insulation: 'insulation',
  cp: 'cp',
  pumps: 'pump',
  valves: 'valve',
  compressors: 'compressor',
  tanks: 'tank',
  fittings: 'fitting',
  instruments: 'instrument',
}

export const AI_TYPE_MAP: Record<string, string[]> = {
  leak: ['leak_prediction'],
  corrosion: ['corrosion_prediction'],
  burst: ['burst'],
  pump: ['pump'],
  valve: ['valve'],
  sensor: ['sensor_fault'],
  energy: ['energy_optimization'],
  demand: ['demand'],
  copilot: [],
}

export const SCADA_PROTO_MAP: Record<string, string> = {
  opcua: 'opcua',
  mqtt: 'mqtt',
  modbus: 'modbus',
  dnp3: 'dnp3',
  bacnet: 'bacnet',
}

export const INTEGRATION_KEY_MAP: Record<string, string> = {
  erp: 'ERP',
  cmms: 'CMMS',
  sap: 'SAP',
  gis: 'GIS Services',
  weather: 'Weather APIs',
  cad: 'CAD Import',
  bim: 'BIM',
  db: 'External Databases',
}

export function filterByType(
  rows: Array<Record<string, unknown>>,
  type: string | undefined,
  key = 'type',
) {
  if (!type) return rows
  return rows.filter((r) => String(r[key] ?? '').toLowerCase().includes(type.toLowerCase()))
}
