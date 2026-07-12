"""FastAPI REST layer for PipeFlow Nexus."""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, Response
from pydantic import BaseModel

from pipeflow_nexus.design.routes import router as design_router
from pipeflow_nexus.enterprise.routes import router as enterprise_router
from pipeflow_nexus.hydraulics.jeppson_solver import head_loss_single_pipe, solve_from_inp
from pipeflow_nexus.twin.models import (
    DigitalTwinState,
    PipelineNetwork,
    PipelineSegment,
    Junction,
    SensorReading,
)

FIXTURES = Path(__file__).resolve().parents[3] / "tests" / "fixtures"

_state: DigitalTwinState | None = None
_ws_clients: set[WebSocket] = set()


def get_default_state() -> DigitalTwinState:
    global _state
    if _state is None:
        # Demo corridor: Houston Ship Channel–style coastal pipeline (approx)
        _state = DigitalTwinState(
            network=PipelineNetwork(
                name="Gulf Coast Demo Pipeline",
                segments=[
                    PipelineSegment(
                        label="P1",
                        length_m=12500,
                        diameter_m=0.61,
                        from_junction="J1",
                        to_junction="J2",
                    ),
                    PipelineSegment(
                        label="P2",
                        length_m=18200,
                        diameter_m=0.61,
                        from_junction="J2",
                        to_junction="J3",
                    ),
                    PipelineSegment(
                        label="P3",
                        length_m=9800,
                        diameter_m=0.508,
                        from_junction="J3",
                        to_junction="J4",
                    ),
                    PipelineSegment(
                        label="P4",
                        length_m=15400,
                        diameter_m=0.508,
                        from_junction="J4",
                        to_junction="J5",
                    ),
                ],
                junctions=[
                    Junction(id="J1", label="Baytown Terminal", lat=29.7355, lon=-94.9774, elevation_m=8.0),
                    Junction(id="J2", label="Mont Belvieu", lat=29.8477, lon=-94.8908, elevation_m=15.0),
                    Junction(id="J3", label="Dayton Junction", lat=30.0466, lon=-94.8874, elevation_m=22.0),
                    Junction(id="J4", label="Liberty Pump", lat=30.0580, lon=-94.7955, elevation_m=18.0),
                    Junction(id="J5", label="Beaumont Receipt", lat=30.0802, lon=-94.1266, elevation_m=6.0),
                ],
            )
        )
    return _state


async def broadcast_twin() -> None:
    """Push current twin snapshot to all WebSocket clients."""
    if not _ws_clients:
        return
    payload = json.dumps(get_default_state().model_dump(mode="json"))
    dead: list[WebSocket] = []
    for ws in _ws_clients:
        try:
            await ws.send_text(payload)
        except Exception:
            dead.append(ws)
    for ws in dead:
        _ws_clients.discard(ws)


app = FastAPI(
    title="PipeFlow Nexus",
    description="Pipeline digital twin API — hydraulics + sensors + alarms",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(design_router)
app.include_router(enterprise_router)


@app.on_event("startup")
def _seed_demo_design() -> None:
    """Ensure a Gulf Coast design project exists after restart."""
    from pipeflow_nexus.design import store as design_store

    design_store.ensure_demo_project()


class HeadLossRequest(BaseModel):
    vol_flow_m3s: float
    length_m: float
    diameter_m: float
    roughness_m: float = 0.00015
    kin_visc_m2s: float = 1e-6


class SensorPayload(BaseModel):
    sensor_id: str
    tag: str
    value: float
    unit: str = "Pa"
    junction_id: str | None = None


@app.get("/health")
def health():
    return {"status": "ok", "service": "pipeflow-nexus"}


@app.get("/docs/software-report")
def software_production_report(format: str = "html"):
    """Software research paper (HTML / Markdown / PDF).

    Distinct from the per-project industrial engineering report.
    """
    from pipeflow_nexus.reporting.software_report import (
        build_software_report_html,
        build_software_report_markdown,
        ensure_software_report_pdf,
    )

    fmt = format.lower()
    if fmt in {"md", "markdown", "text"}:
        return PlainTextResponse(
            build_software_report_markdown(),
            media_type="text/markdown; charset=utf-8",
        )
    if fmt == "pdf":
        pdf_path = ensure_software_report_pdf()
        if pdf_path is None or not pdf_path.is_file():
            raise HTTPException(
                status_code=503,
                detail="PDF generation unavailable. Open HTML and print to PDF, or install Chrome.",
            )
        return FileResponse(
            pdf_path,
            media_type="application/pdf",
            filename="PipeFlow-Nexus-Software-Research-Paper.pdf",
            content_disposition_type="inline",
        )
    return HTMLResponse(build_software_report_html())


@app.get("/twin")
def get_twin():
    return get_default_state().model_dump(mode="json")


@app.get("/twin/ngsi-ld")
def get_twin_ngsi_ld():
    return get_default_state().to_ngsi_ld()


@app.get("/twin/geojson")
def get_twin_geojson() -> dict[str, Any]:
    """Pipeline network as GeoJSON for map overlays."""
    state = get_default_state()
    features: list[dict[str, Any]] = []
    junc_map = {j.id: j for j in state.network.junctions}

    for seg in state.network.segments:
        a = junc_map.get(seg.from_junction)
        b = junc_map.get(seg.to_junction)
        if not a or not b or a.lon is None or a.lat is None or b.lon is None or b.lat is None:
            continue
        pressure_a = a.pressure_pa
        status = seg.status.value
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[a.lon, a.lat], [b.lon, b.lat]],
                },
                "properties": {
                    "id": seg.id,
                    "label": seg.label,
                    "kind": "segment",
                    "length_m": seg.length_m,
                    "diameter_m": seg.diameter_m,
                    "flow_m3s": seg.flow_m3s,
                    "head_loss_m": seg.head_loss_m,
                    "status": status,
                },
            }
        )

    for j in state.network.junctions:
        if j.lon is None or j.lat is None:
            continue
        reading = None
        for r in state.sensor_readings.values():
            if r.sensor_id.endswith(j.id) or j.id in r.sensor_id:
                reading = r
                break
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [j.lon, j.lat]},
                "properties": {
                    "id": j.id,
                    "label": j.label,
                    "kind": "junction",
                    "elevation_m": j.elevation_m,
                    "pressure_pa": j.pressure_pa,
                    "status": j.status.value,
                    "sensor_value": reading.value if reading else None,
                    "sensor_unit": reading.unit if reading else None,
                    "sensor_tag": reading.tag if reading else None,
                },
            }
        )

    return {"type": "FeatureCollection", "features": features}


@app.post("/sensors/reading")
async def post_sensor_reading(payload: SensorPayload):
    state = get_default_state()
    reading = SensorReading(
        sensor_id=payload.sensor_id,
        tag=payload.tag,
        value=payload.value,
        unit=payload.unit,
    )
    state.apply_sensor_reading(reading)

    # Map pressure readings onto junctions when junction_id provided
    if payload.junction_id and "pressure" in payload.tag.lower():
        j = state.network.junction_by_id(payload.junction_id)
        if j:
            j.pressure_pa = payload.value
            if payload.value < 1e5:
                from pipeflow_nexus.twin.models import AssetStatus

                j.status = AssetStatus.WARNING if payload.value >= 0 else AssetStatus.ALARM

    await broadcast_twin()
    return {"accepted": True, "alarms": len(state.alarms)}


@app.get("/alarms")
def get_alarms():
    return get_default_state().alarms


@app.post("/hydraulics/head-loss")
def api_head_loss(req: HeadLossRequest):
    return head_loss_single_pipe(**req.model_dump())


@app.post("/hydraulics/solve/{solver}")
async def api_solve(solver: str, inp_file: str = "ch6b_test1.inp"):
    path = FIXTURES / inp_file
    if not path.exists():
        raise HTTPException(404, f"Fixture not found: {inp_file}")
    try:
        results = solve_from_inp(path, solver=solver)
    except ImportError as exc:
        raise HTTPException(503, f"jeppson-python not installed: {exc}") from exc
    except Exception as exc:
        raise HTTPException(500, str(exc)) from exc
    state = get_default_state()
    state.apply_hydraulic_results(results)
    await broadcast_twin()
    return results


@app.post("/hydraulics/solve-upload")
async def api_solve_upload(solver: str = "ch6b"):
    """Solve default bundled test case."""
    return await api_solve(solver=solver)


@app.websocket("/ws/twin")
async def ws_twin(websocket: WebSocket):
    await websocket.accept()
    _ws_clients.add(websocket)
    try:
        await websocket.send_text(json.dumps(get_default_state().model_dump(mode="json")))
        while True:
            try:
                await asyncio.wait_for(websocket.receive_text(), timeout=25.0)
            except asyncio.TimeoutError:
                # keepalive ping
                await websocket.send_text(json.dumps(get_default_state().model_dump(mode="json")))
    except WebSocketDisconnect:
        pass
    finally:
        _ws_clients.discard(websocket)


def main() -> None:
    host = os.environ.get("API_HOST", "0.0.0.0")
    port = int(os.environ.get("API_PORT", "8000"))
    uvicorn.run("pipeflow_nexus.api.app:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
