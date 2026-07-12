"""Enterprise PLM API routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from pipeflow_nexus.design import store
from pipeflow_nexus.enterprise import services as ent

router = APIRouter(prefix="/enterprise", tags=["enterprise"])


def _twin():
    from pipeflow_nexus.api.app import get_default_state

    return get_default_state()


def _project(project_id: str):
    p = store.get_project(project_id)
    if not p:
        raise HTTPException(404, "Project not found")
    return p


@router.get("/components")
def components():
    return ent.component_catalog()


@router.get("/projects/{project_id}/plm-outputs")
def plm_outputs(project_id: str):
    """Full enterprise PLM output pack (engineering, ops, AI, business)."""
    from pipeflow_nexus.enterprise.plm_outputs import build_plm_outputs

    twin = _twin().model_dump(mode="json")
    return build_plm_outputs(_project(project_id), twin)


@router.get("/projects/{project_id}/environment")
def environment(project_id: str):
    return ent.environment_analysis(_project(project_id))


@router.get("/projects/{project_id}/bom")
def bom(project_id: str):
    return ent.construction_bom(_project(project_id))


@router.get("/projects/{project_id}/standards")
def standards(project_id: str):
    return ent.standards_check(_project(project_id))


@router.get("/projects/{project_id}/simulation")
def simulation(project_id: str, scenario: str = Query("normal")):
    if scenario not in ("normal", "leak", "surge"):
        raise HTTPException(400, "scenario must be normal|leak|surge")
    return ent.simulation_frames(_project(project_id), scenario=scenario)


@router.get("/ai")
def ai(project_id: str | None = None):
    project = store.get_project(project_id) if project_id else None
    twin = _twin().model_dump(mode="json")
    return ent.ai_insights(project, twin)


@router.get("/assets")
def assets(project_id: str | None = None):
    project = store.get_project(project_id) if project_id else None
    twin = _twin().model_dump(mode="json")
    return ent.asset_register(twin, project)


@router.get("/scada/status")
def scada_status():
    twin = _twin()
    return {
        "protocols": [
            {"id": "mqtt", "name": "MQTT", "status": "connected", "endpoint": "localhost:1883", "tags": len(twin.sensor_readings)},
            {"id": "modbus", "name": "Modbus TCP", "status": "listening", "endpoint": "0.0.0.0:5028", "tags": 6},
            {"id": "opcua", "name": "OPC UA", "status": "standby", "endpoint": "opc.tcp://0.0.0.0:4840", "tags": 0},
            {"id": "dnp3", "name": "DNP3", "status": "standby", "endpoint": "—", "tags": 0},
            {"id": "bacnet", "name": "BACnet", "status": "standby", "endpoint": "—", "tags": 0},
        ],
        "devices": [
            {"id": "PT-J1", "type": "pressure", "health": "ok"},
            {"id": "PT-J2", "type": "pressure", "health": "ok"},
            {
                "id": "PT-J3",
                "type": "pressure",
                "health": "alarm" if any("J3" in (a.asset_id or "") for a in twin.alarms) else "ok",
            },
            {"id": "PT-J4", "type": "pressure", "health": "ok"},
            {"id": "PT-J5", "type": "pressure", "health": "ok"},
            {"id": "MODBUS-GW-1", "type": "gateway", "health": "ok"},
        ],
    }


@router.post("/alarms/{alarm_id}/ack")
def ack_alarm(alarm_id: str):
    twin = _twin()
    for a in twin.alarms:
        if a.id == alarm_id:
            a.acknowledged = True
            return {"ok": True, "alarm": a.model_dump(mode="json")}
    raise HTTPException(404, "Alarm not found")


@router.get("/health")
def enterprise_health():
    twin = _twin()
    return {
        "api": "ok",
        "projects": len(store.list_projects()),
        "sensors": len(twin.sensor_readings),
        "alarms_active": sum(1 for a in twin.alarms if not a.acknowledged),
        "twin": twin.network.name,
    }
