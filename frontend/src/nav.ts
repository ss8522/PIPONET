export type NavSectionId =
  | 'dashboard'
  | 'projects'
  | 'gis'
  | 'designer'
  | 'fluids'
  | 'materials'
  | 'environment'
  | 'hydraulics'
  | 'simulation'
  | 'twin'
  | 'scada'
  | 'alarms'
  | 'ai'
  | 'assets'
  | 'operations'
  | 'construction'
  | 'reports'
  | 'standards'
  | 'collaboration'
  | 'security'
  | 'integrations'
  | 'admin'
  | 'help'

export type ModuleStatus = 'live' | 'partial' | 'planned'

export interface NavItem {
  id: string
  label: string
}

export interface NavSection {
  id: NavSectionId
  label: string
  icon: string
  status: ModuleStatus
  items: NavItem[]
}

/** Full pipeline lifecycle navigation (enterprise PLM). */
export const NAV_SECTIONS: NavSection[] = [
  {
    id: 'dashboard',
    label: 'Dashboard',
    icon: '⌂',
    status: 'live',
    items: [
      { id: 'overview', label: 'Overview' },
      { id: 'health', label: 'System Health' },
      { id: 'projects', label: 'Active Projects' },
      { id: 'kpis', label: 'KPIs' },
      { id: 'notifications', label: 'Notifications' },
      { id: 'actions', label: 'Quick Actions' },
      { id: 'activity', label: 'Recent Activity' },
    ],
  },
  {
    id: 'projects',
    label: 'Projects',
    icon: '▣',
    status: 'live',
    items: [
      { id: 'create', label: 'Create Project' },
      { id: 'open', label: 'Open Project' },
      { id: 'templates', label: 'Templates' },
      { id: 'versions', label: 'Version History' },
      { id: 'archive', label: 'Archive' },
    ],
  },
  {
    id: 'gis',
    label: 'GIS & Mapping',
    icon: '◎',
    status: 'live',
    items: [
      { id: '2d', label: '2D Map' },
      { id: '3d', label: '3D Globe' },
      { id: 'satellite', label: 'Satellite View' },
      { id: 'terrain', label: 'Terrain' },
      { id: 'elevation', label: 'Elevation Profile' },
      { id: 'layers', label: 'Layers' },
      { id: 'coords', label: 'Coordinate Tools' },
      { id: 'measure', label: 'Measure Distance' },
      { id: 'import', label: 'Import GIS (KML, GeoJSON, SHP, DXF)' },
    ],
  },
  {
    id: 'designer',
    label: 'Pipeline Designer',
    icon: '◇',
    status: 'live',
    items: [
      { id: 'draw', label: 'Draw Pipeline' },
      { id: 'junctions', label: 'Junctions' },
      { id: 'branches', label: 'Branches' },
      { id: 'loops', label: 'Loops' },
      { id: 'supports', label: 'Supports' },
      { id: 'crossings', label: 'Crossings' },
      { id: 'editor', label: 'Drag-and-Drop Editor' },
      { id: 'snap', label: 'Snap Tools' },
    ],
  },
  {
    id: 'fluids',
    label: 'Fluids',
    icon: '◉',
    status: 'live',
    items: [
      { id: 'water', label: 'Water' },
      { id: 'crude', label: 'Crude Oil' },
      { id: 'gas', label: 'Natural Gas' },
      { id: 'h2', label: 'Hydrogen' },
      { id: 'lpg', label: 'LPG' },
      { id: 'lng', label: 'LNG' },
      { id: 'steam', label: 'Steam' },
      { id: 'chem', label: 'Chemicals' },
      { id: 'slurry', label: 'Slurry' },
      { id: 'custom', label: 'Custom Fluid Database' },
    ],
  },
  {
    id: 'materials',
    label: 'Materials',
    icon: '▣',
    status: 'live',
    items: [
      { id: 'pipe', label: 'Pipe Materials' },
      { id: 'schedules', label: 'Pipe Schedules' },
      { id: 'coatings', label: 'Coatings' },
      { id: 'insulation', label: 'Insulation' },
      { id: 'cp', label: 'Cathodic Protection' },
      { id: 'pumps', label: 'Pumps' },
      { id: 'valves', label: 'Valves' },
      { id: 'compressors', label: 'Compressors' },
      { id: 'tanks', label: 'Tanks' },
      { id: 'fittings', label: 'Fittings' },
      { id: 'instruments', label: 'Instruments' },
    ],
  },
  {
    id: 'environment',
    label: 'Environment',
    icon: '☁',
    status: 'live',
    items: [
      { id: 'climate', label: 'Climate' },
      { id: 'weather', label: 'Weather' },
      { id: 'soil', label: 'Soil' },
      { id: 'corrosion', label: 'Corrosion Index' },
      { id: 'flood', label: 'Flood Risk' },
      { id: 'quake', label: 'Earthquake Zones' },
      { id: 'landslide', label: 'Landslide Risk' },
      { id: 'wind', label: 'Wind Analysis' },
      { id: 'temp', label: 'Temperature Profile' },
    ],
  },
  {
    id: 'hydraulics',
    label: 'Hydraulic Analysis',
    icon: '≡',
    status: 'live',
    items: [
      { id: 'solver', label: 'Flow Solver' },
      { id: 'pressure', label: 'Pressure Profile' },
      { id: 'velocity', label: 'Velocity' },
      { id: 'reynolds', label: 'Reynolds Number' },
      { id: 'darcy', label: 'Darcy-Weisbach' },
      { id: 'hazen', label: 'Hazen-Williams' },
      { id: 'headloss', label: 'Head Loss' },
      { id: 'pumps', label: 'Pump Curves' },
      { id: 'cavitation', label: 'Cavitation' },
      { id: 'npsh', label: 'NPSH' },
      { id: 'hammer', label: 'Water Hammer' },
      { id: 'surge', label: 'Surge Analysis' },
      { id: 'twophase', label: 'Two-Phase Flow' },
    ],
  },
  {
    id: 'simulation',
    label: 'Simulation',
    icon: '▶',
    status: 'live',
    items: [
      { id: 'run', label: 'Run Simulation' },
      { id: 'time', label: 'Time Controls' },
      { id: 'playback', label: 'Playback' },
      { id: 'animation', label: 'Animation' },
      { id: 'flowviz', label: 'Flow Visualization' },
      { id: 'contours', label: 'Pressure Contours' },
      { id: 'temp', label: 'Temperature Distribution' },
      { id: 'leak', label: 'Leak Simulation' },
      { id: 'failure', label: 'Failure Scenarios' },
    ],
  },
  {
    id: 'twin',
    label: 'Digital Twin',
    icon: '⬡',
    status: 'live',
    items: [
      { id: 'live3d', label: 'Live 3D Twin' },
      { id: 'sensors', label: 'Sensor Overlay' },
      { id: 'flow', label: 'Flow Animation' },
      { id: 'heatmap', label: 'Pressure Heatmap' },
      { id: 'valves', label: 'Valve Status' },
      { id: 'pumps', label: 'Pump Status' },
      { id: 'tanks', label: 'Tank Levels' },
      { id: 'health', label: 'Asset Health' },
    ],
  },
  {
    id: 'scada',
    label: 'SCADA & IoT',
    icon: '⌁',
    status: 'live',
    items: [
      { id: 'opcua', label: 'OPC UA' },
      { id: 'mqtt', label: 'MQTT' },
      { id: 'modbus', label: 'Modbus' },
      { id: 'dnp3', label: 'DNP3' },
      { id: 'bacnet', label: 'BACnet' },
      { id: 'plc', label: 'PLC Connections' },
      { id: 'sensors', label: 'Sensor Management' },
      { id: 'devices', label: 'Device Health' },
      { id: 'edge', label: 'Edge Gateways' },
    ],
  },
  {
    id: 'alarms',
    label: 'Alarms',
    icon: '⚠',
    status: 'live',
    items: [
      { id: 'active', label: 'Active Alarms' },
      { id: 'history', label: 'Alarm History' },
      { id: 'leak', label: 'Leak Detection' },
      { id: 'pressure', label: 'Pressure Alerts' },
      { id: 'temp', label: 'Temperature Alerts' },
      { id: 'reverse', label: 'Reverse Flow' },
      { id: 'tapping', label: 'Illegal Tapping' },
      { id: 'timeline', label: 'Event Timeline' },
    ],
  },
  {
    id: 'ai',
    label: 'AI Analytics',
    icon: '✦',
    status: 'live',
    items: [
      { id: 'leak', label: 'Leak Prediction' },
      { id: 'corrosion', label: 'Corrosion Prediction' },
      { id: 'burst', label: 'Burst Prediction' },
      { id: 'pump', label: 'Pump Failure' },
      { id: 'valve', label: 'Valve Failure' },
      { id: 'sensor', label: 'Sensor Fault Detection' },
      { id: 'energy', label: 'Energy Optimization' },
      { id: 'demand', label: 'Demand Forecast' },
      { id: 'copilot', label: 'AI Copilot' },
    ],
  },
  {
    id: 'assets',
    label: 'Assets',
    icon: '☰',
    status: 'live',
    items: [
      { id: 'register', label: 'Asset Register' },
      { id: 'inspection', label: 'Inspection Records' },
      { id: 'maintenance', label: 'Maintenance Schedule' },
      { id: 'rul', label: 'Remaining Useful Life' },
      { id: 'wo', label: 'Work Orders' },
      { id: 'spares', label: 'Spare Parts' },
      { id: 'score', label: 'Asset Health Score' },
    ],
  },
  {
    id: 'operations',
    label: 'Operations',
    icon: '◉',
    status: 'live',
    items: [
      { id: 'live', label: 'Live Dashboard' },
      { id: 'pumps', label: 'Pumps' },
      { id: 'valves', label: 'Valves' },
      { id: 'compressors', label: 'Compressors' },
      { id: 'tanks', label: 'Tanks' },
      { id: 'energy', label: 'Energy Usage' },
      { id: 'balance', label: 'Flow Balance' },
      { id: 'network', label: 'Network Status' },
    ],
  },
  {
    id: 'construction',
    label: 'Construction',
    icon: '▤',
    status: 'live',
    items: [
      { id: 'bom', label: 'Bill of Materials' },
      { id: 'takeoff', label: 'Quantity Takeoff' },
      { id: 'capex', label: 'CAPEX' },
      { id: 'opex', label: 'OPEX' },
      { id: 'labor', label: 'Labor Estimation' },
      { id: 'equipment', label: 'Equipment Planning' },
      { id: 'timeline', label: 'Project Timeline' },
      { id: 'carbon', label: 'Carbon Footprint' },
    ],
  },
  {
    id: 'reports',
    label: 'Reports',
    icon: '▤',
    status: 'live',
    items: [
      { id: 'daily', label: 'Daily Reports' },
      { id: 'weekly', label: 'Weekly Reports' },
      { id: 'monthly', label: 'Monthly Reports' },
      { id: 'incident', label: 'Incident Reports' },
      { id: 'compliance', label: 'Compliance Reports' },
      { id: 'pdf', label: 'Export PDF / HTML' },
      { id: 'excel', label: 'Export Excel' },
      { id: 'csv', label: 'Export CSV' },
    ],
  },
  {
    id: 'standards',
    label: 'Standards',
    icon: '☰',
    status: 'live',
    items: [
      { id: 'asme', label: 'ASME' },
      { id: 'api', label: 'API' },
      { id: 'iso', label: 'ISO' },
      { id: 'astm', label: 'ASTM' },
      { id: 'nace', label: 'NACE' },
      { id: 'awwa', label: 'AWWA' },
      { id: 'checker', label: 'Compliance Checker' },
      { id: 'validation', label: 'Design Validation' },
    ],
  },
  {
    id: 'collaboration',
    label: 'Collaboration',
    icon: '☰',
    status: 'live',
    items: [
      { id: 'team', label: 'Team Members' },
      { id: 'comments', label: 'Comments' },
      { id: 'tasks', label: 'Tasks' },
      { id: 'review', label: 'Review Requests' },
      { id: 'changelog', label: 'Change Log' },
      { id: 'approvals', label: 'Approvals' },
    ],
  },
  {
    id: 'security',
    label: 'Security',
    icon: '⊘',
    status: 'live',
    items: [
      { id: 'users', label: 'Users' },
      { id: 'roles', label: 'Roles' },
      { id: 'permissions', label: 'Permissions' },
      { id: 'mfa', label: 'MFA' },
      { id: 'audit', label: 'Audit Logs' },
      { id: 'keys', label: 'API Keys' },
      { id: 'certs', label: 'Certificates' },
    ],
  },
  {
    id: 'integrations',
    label: 'Integrations',
    icon: '⟷',
    status: 'live',
    items: [
      { id: 'erp', label: 'ERP' },
      { id: 'cmms', label: 'CMMS' },
      { id: 'sap', label: 'SAP' },
      { id: 'gis', label: 'GIS Services' },
      { id: 'weather', label: 'Weather APIs' },
      { id: 'cad', label: 'CAD Import' },
      { id: 'bim', label: 'BIM' },
      { id: 'db', label: 'External Databases' },
    ],
  },
  {
    id: 'admin',
    label: 'Administration',
    icon: '⚙',
    status: 'live',
    items: [
      { id: 'org', label: 'Organization Settings' },
      { id: 'sites', label: 'Sites' },
      { id: 'licenses', label: 'Licenses' },
      { id: 'backup', label: 'Backup & Restore' },
      { id: 'monitor', label: 'System Monitoring' },
      { id: 'logs', label: 'Logs' },
      { id: 'db', label: 'Database Management' },
    ],
  },
  {
    id: 'help',
    label: 'Help',
    icon: '?',
    status: 'live',
    items: [
      { id: 'docs', label: 'Documentation' },
      { id: 'tutorials', label: 'Tutorials' },
      { id: 'shortcuts', label: 'Keyboard Shortcuts' },
      { id: 'support', label: 'Support' },
      { id: 'about', label: 'About' },
    ],
  },
]

export function findSection(id: NavSectionId): NavSection {
  return NAV_SECTIONS.find((s) => s.id === id) ?? NAV_SECTIONS[0]
}
