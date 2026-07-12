"""Design project REST API."""

from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse

from pipeflow_nexus.design import store
from pipeflow_nexus.design.models import (
    DesignProjectCreate,
    DesignProjectUpdate,
    RouteUpdate,
    fluid_catalog,
)
from pipeflow_nexus.gis.elevation import build_elevation_profile
from pipeflow_nexus.gis.geometry import path_length_m
from pipeflow_nexus.gis.import_dxf import import_dxf
from pipeflow_nexus.gis.import_geojson import import_geojson
from pipeflow_nexus.gis.import_kml import import_kml
from pipeflow_nexus.hydraulics.design_analysis import analyze_route
from pipeflow_nexus.materials.recommender import recommend_materials, size_pipe
from pipeflow_nexus.reporting.report import build_report, render_report_pdf
from pathlib import Path

router = APIRouter(prefix="/design", tags=["design"])


@router.get("/fluids")
def get_fluids():
    return [f.model_dump(mode="json") for f in fluid_catalog()]


@router.post("/projects")
def create_project(body: DesignProjectCreate):
    return store.create_project(body).model_dump(mode="json")


@router.get("/projects")
def list_projects():
    return [p.model_dump(mode="json") for p in store.list_projects()]


@router.get("/projects/{project_id}")
def get_project(project_id: str):
    project = store.get_project(project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    return project.model_dump(mode="json")


@router.put("/projects/{project_id}")
def put_project(project_id: str, body: DesignProjectUpdate):
    project = store.update_project(project_id, body)
    if not project:
        raise HTTPException(404, "Project not found")
    return project.model_dump(mode="json")


@router.post("/projects/{project_id}/route")
def set_route(project_id: str, body: RouteUpdate):
    project = store.get_project(project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    if len(body.waypoints) < 2:
        raise HTTPException(400, "Need at least 2 waypoints")
    project.waypoints = body.waypoints
    project.elevation = None
    project.hydraulics = None
    store.save_project(project)
    return {
        "ok": True,
        "waypoint_count": len(project.waypoints),
        "length_m": path_length_m(project.waypoints),
        "project": project.model_dump(mode="json"),
    }


@router.post("/projects/{project_id}/import")
async def import_route(project_id: str, file: UploadFile = File(...)):
    project = store.get_project(project_id)
    if not project:
        raise HTTPException(404, "Project not found")

    raw = await file.read()
    name = (file.filename or "").lower()
    try:
        if name.endswith((".geojson", ".json")):
            waypoints = import_geojson(raw)
        elif name.endswith(".kml"):
            waypoints = import_kml(raw)
        elif name.endswith(".dxf"):
            waypoints = import_dxf(raw)
        else:
            text = raw.decode("utf-8", errors="ignore").lstrip()
            if text.startswith("{") or text.startswith("["):
                waypoints = import_geojson(raw)
            elif "<kml" in text.lower() or "<?xml" in text[:40].lower():
                waypoints = import_kml(raw)
            else:
                waypoints = import_dxf(raw)
    except Exception as exc:
        raise HTTPException(400, f"Import failed: {exc}") from exc

    project.waypoints = waypoints
    project.elevation = None
    project.hydraulics = None
    store.save_project(project)
    return {
        "ok": True,
        "filename": file.filename,
        "waypoint_count": len(waypoints),
        "length_m": path_length_m(waypoints),
        "project": project.model_dump(mode="json"),
    }


@router.post("/projects/{project_id}/elevation")
def sample_elevation(project_id: str, use_api: bool = Query(True)):
    project = store.get_project(project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    if len(project.waypoints) < 2:
        raise HTTPException(400, "Set a route first")
    try:
        profile = build_elevation_profile(project.waypoints, use_api=use_api)
    except Exception as exc:
        raise HTTPException(500, str(exc)) from exc
    if profile.points:
        project.waypoints[0].elev_m = profile.points[0].elev_m
        project.waypoints[-1].elev_m = profile.points[-1].elev_m
    project.elevation = profile
    store.save_project(project)
    return profile.model_dump(mode="json")


@router.post("/projects/{project_id}/analyze")
def analyze_project(project_id: str):
    project = store.get_project(project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    if len(project.waypoints) < 2:
        raise HTTPException(400, "Set a route with at least 2 waypoints")

    if project.elevation is None:
        project.elevation = build_elevation_profile(project.waypoints, use_api=False)
        if project.elevation.points:
            project.waypoints[0].elev_m = project.elevation.points[0].elev_m
            project.waypoints[-1].elev_m = project.elevation.points[-1].elev_m

    materials = recommend_materials(
        project.medium,
        project.pressure_pa,
        project.temperature_k,
        project.lifetime_years,
        project.budget_tier,
        scale=project.scale,
    )
    project.materials = materials
    top_mat = materials[0].material_id if materials else ("pex" if project.scale.value == "household" else "cs")
    diameter = size_pipe(
        project.flow_m3s,
        project.medium,
        project.pressure_pa,
        top_mat,
        scale=project.scale,
    )
    project.diameter = diameter
    hydraulics = analyze_route(project, diameter_m=diameter.inner_diameter_m)
    store.save_project(project)
    return {
        "materials": [m.model_dump(mode="json") for m in materials],
        "diameter": diameter.model_dump(mode="json"),
        "hydraulics": hydraulics.model_dump(mode="json"),
        "elevation": project.elevation.model_dump(mode="json") if project.elevation else None,
        "project": project.model_dump(mode="json"),
    }


@router.get("/projects/{project_id}/report")
def get_report(project_id: str, format: str = Query("markdown")):
    project = store.get_project(project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    if project.hydraulics is None:
        analyze_project(project_id)
        project = store.get_project(project_id)
        if not project:
            raise HTTPException(404, "Project not found")

    twin_payload = None
    try:
        from pipeflow_nexus.api.app import get_default_state

        twin_payload = get_default_state().model_dump(mode="json")
    except Exception:
        twin_payload = None

    report = build_report(project, twin_payload=twin_payload)
    if format == "html":
        return HTMLResponse(
            report.html,
            headers={"Content-Disposition": f'inline; filename="industrial-report-{project_id}.html"'},
        )
    if format == "pdf":
        docs = Path(__file__).resolve().parents[3] / "docs"
        safe = "".join(c if c.isalnum() or c in "-_" else "-" for c in project.name)[:48] or "project"
        pdf_path = docs / f"Industrial-Report-{safe}-{project_id[:8]}.pdf"
        rendered = render_report_pdf(report.html, pdf_path)
        if rendered is None:
            raise HTTPException(
                503,
                "PDF generation unavailable. Open HTML report and print to PDF, or install Chrome.",
            )
        return FileResponse(
            rendered,
            media_type="application/pdf",
            filename=f"Industrial-Report-{safe}.pdf",
            content_disposition_type="inline",
        )
    return PlainTextResponse(
        report.markdown,
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="industrial-report-{project_id}.md"'},
    )
