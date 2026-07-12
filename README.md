# PIPONET

**AI-assisted pipeline digital twin & lifecycle workbench**

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/UI-React%20%2B%20TypeScript-61DAFB.svg)](https://react.dev/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-pytest-informational.svg)](tests/)

> **PIPONET** (PipeFlow Nexus) unifies GIS route design, Darcy–Weisbach hydraulics, materials sizing, a live digital twin, SCADA-style ingest, and industrial / research reporting in one open MVP platform.

---

## Features

| Area | What you get |
|------|----------------|
| **Pipeline designer** | Draw or import GeoJSON / KML / DXF routes on a Leaflet map |
| **Hydraulics** | Steady-state Darcy–Weisbach solve; optional Jeppson network solvers |
| **Materials & sizing** | Rule-based catalog ranking + NPS / copper / plastic tables |
| **Digital twin** | Live junctions & pressures via WebSocket; Cesium 3D globe |
| **Enterprise PLM UI** | 20+ sidebar modules (fluids, alarms, AI heuristics, construction, standards…) |
| **Reports** | Industrial engineering HTML/PDF · software research paper HTML/PDF |
| **IoT bridges** | MQTT + Modbus optional; Docker Compose for Mosquitto / Influx / Grafana |

---

## Quick start

### Backend

```bash
git clone https://github.com/ss8522/PIPONET.git
cd PIPONET
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[hydraulics,dev]"

pipeflow-api
# → http://127.0.0.1:8000/docs
```

### Frontend

```bash
cd frontend
npm install
npm run dev
# → http://127.0.0.1:5173  (proxies /api → :8000)
```

### Optional sensor simulator

```bash
python scripts/sensor_sim.py --http-only
```

### Tests

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest tests/ -q
```

---

## Architecture

```mermaid
flowchart LR
  UI["React SPA :5173"] --> API["FastAPI :8000"]
  API --> Design["design / GIS / materials"]
  API --> Hydro["Darcy · Jeppson"]
  API --> Twin["Digital twin · WS"]
  API --> PLM["Enterprise PLM pack"]
  API --> Reports["Industrial + research reports"]
  IoT["MQTT / Modbus / sim"] --> Twin
```

| Layer | Stack |
|-------|--------|
| API | Python 3.10+, FastAPI, Pydantic v2, Uvicorn |
| UI | React 19, TypeScript, Vite, Leaflet, Cesium |
| Numerics | `fluids`, SciPy; optional sibling `jeppson-python` |
| IoT | paho-mqtt, pymodbus, InfluxDB client |

---

## Design workflow

1. Create a project (transmission / distribution / household)
2. Draw waypoints or **Import GIS**
3. Set fluid, flow, pressure, temperature, lifetime, budget
4. Click **Solve / Analyze**
5. Review elevation, materials, diameter, head loss
6. Open **Reports** → industrial HTML/PDF, or the software research paper

---

## Key API routes

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/health` | Service health |
| `GET/POST` | `/design/projects` | Project CRUD |
| `POST` | `/design/projects/{id}/analyze` | Full design solve |
| `GET` | `/design/projects/{id}/report?format=html\|pdf\|markdown` | Industrial report |
| `GET` | `/docs/software-report?format=html\|pdf\|markdown` | Software research paper |
| `GET` | `/enterprise/projects/{id}/plm-outputs` | 20-section PLM pack |
| `GET` | `/twin` · `WS /ws/twin` | Live digital twin |
| `POST` | `/sensors/reading` | Sensor ingest |

Interactive docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## Repository layout

```
PIPONET/
├── src/pipeflow_nexus/     # Python package
│   ├── api/                # FastAPI app, twin, WebSocket
│   ├── design/             # Projects & design REST
│   ├── gis/                # Geometry, elevation, import
│   ├── hydraulics/         # Darcy analysis, Jeppson bridge
│   ├── materials/          # Catalog + recommender
│   ├── enterprise/         # PLM outputs & lifecycle services
│   ├── reporting/          # Industrial + software reports
│   ├── twin/               # Digital twin models
│   ├── ingest/             # MQTT bridge
│   └── scada/              # Modbus bridge
├── frontend/               # React enterprise workbench
├── tests/                  # Pytest suite
├── scripts/                # Sensor simulator
├── config/                 # Mosquitto / Grafana provisioning
├── docs/                   # Sample PDF reports
├── docker-compose.yml      # Optional IoT stack
└── pyproject.toml
```

---

## Sample documents

| Document | Path |
|----------|------|
| Industrial sample report (PDF) | [`docs/PipeFlow-Nexus-Sample-Industrial-Report.pdf`](docs/PipeFlow-Nexus-Sample-Industrial-Report.pdf) |
| Software research paper (PDF) | [`docs/PipeFlow-Nexus-Software-Research-Paper.pdf`](docs/PipeFlow-Nexus-Software-Research-Paper.pdf) |

Live HTML equivalents:

- Industrial: `/design/projects/{id}/report?format=html`
- Research paper: `/docs/software-report`

---

## Docker (optional IoT)

```bash
docker compose up -d
# Mosquitto · InfluxDB · Grafana
pipeflow-mqtt
pipeflow-modbus
```

---

## Maturity note

This is a **research / demo MVP**. The design → Darcy → materials → twin → report spine is real and test-backed. Several enterprise nav modules are UI shells with rule-based backends—not full ERP/OPC-UA/ML production integrations. Hydraulic and AI outputs are engineering models and heuristics; verify against applicable codes before construction decisions.

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Issues and PRs welcome.

## License

[MIT](LICENSE) © 2026 PIPONET contributors
