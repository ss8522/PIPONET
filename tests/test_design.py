"""Phase 1 design / materials / GIS tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pipeflow_nexus.design.models import (
    BudgetTier,
    DesignProject,
    DesignProjectCreate,
    FluidMedium,
    RouteWaypoint,
)
from pipeflow_nexus.design import store
from pipeflow_nexus.gis.elevation import build_elevation_profile
from pipeflow_nexus.gis.import_geojson import import_geojson
from pipeflow_nexus.gis.import_kml import import_kml
from pipeflow_nexus.hydraulics.design_analysis import analyze_route
from pipeflow_nexus.materials.recommender import recommend_materials, size_pipe
from pipeflow_nexus.reporting.report import build_report

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def _clear_store(monkeypatch, tmp_path):
    monkeypatch.setenv("PIPEFLOW_EPHEMERAL", "1")
    monkeypatch.delenv("PIPEFLOW_PROJECT_STORE", raising=False)
    store.clear_projects()
    # Force reload flag so next call stays ephemeral
    store._loaded = False  # noqa: SLF001
    yield
    store.clear_projects()
    store._loaded = False  # noqa: SLF001


def test_import_geojson():
    geo = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": [
                        [-94.98, 29.74],
                        [-94.89, 29.85],
                        [-94.13, 30.08],
                    ],
                },
                "properties": {},
            }
        ],
    }
    pts = import_geojson(json.dumps(geo))
    assert len(pts) == 3
    assert pts[0].lon == pytest.approx(-94.98)


def test_import_kml():
    kml = """<?xml version="1.0" encoding="UTF-8"?>
    <kml xmlns="http://www.opengis.net/kml/2.2">
      <Document>
        <Placemark>
          <LineString>
            <coordinates>
              -94.98,29.74,0 -94.89,29.85,10 -94.13,30.08,5
            </coordinates>
          </LineString>
        </Placemark>
      </Document>
    </kml>"""
    pts = import_kml(kml)
    assert len(pts) == 3


def test_recommend_water_prefers_hdpe_or_cs():
    mats = recommend_materials(FluidMedium.WATER, 8e5, 293.15, 30, BudgetTier.LOW)
    ids = [m.material_id for m in mats]
    assert "hdpe" in ids or "cs" in ids
    assert "pvc" in ids or "hdpe" in ids


def test_recommend_hydrogen_not_pvc():
    mats = recommend_materials(FluidMedium.HYDROGEN, 5e6, 300.0, 25, BudgetTier.HIGH)
    ids = [m.material_id for m in mats]
    assert "pvc" not in ids
    assert "hdpe" not in ids
    assert any(i in ids for i in ("cs_h2", "cs", "duplex"))


def test_recommend_chemical_ss316():
    mats = recommend_materials(FluidMedium.CHEMICAL, 1e6, 310.0, 30, BudgetTier.HIGH)
    assert mats
    assert mats[0].material_id in ("ss316", "ss304", "duplex", "frp", "gre")


def test_size_pipe_velocity_band():
    d = size_pipe(0.1, FluidMedium.WATER, 1e6, "cs")
    assert d.inner_diameter_m > 0
    assert 0.3 < d.velocity_m_s < 5.0


def test_analyze_and_report():
    project = store.create_project(
        DesignProjectCreate(name="Test Line", medium=FluidMedium.WATER, flow_m3s=0.12)
    )
    project.waypoints = [
        RouteWaypoint(lon=-94.98, lat=29.74),
        RouteWaypoint(lon=-94.89, lat=29.85),
        RouteWaypoint(lon=-94.13, lat=30.08),
    ]
    project.elevation = build_elevation_profile(project.waypoints, use_api=False)
    project.waypoints[0].elev_m = project.elevation.points[0].elev_m
    project.waypoints[-1].elev_m = project.elevation.points[-1].elev_m
    mats = recommend_materials(
        project.medium, project.pressure_pa, project.temperature_k,
        project.lifetime_years, project.budget_tier,
    )
    project.materials = mats
    project.diameter = size_pipe(
        project.flow_m3s, project.medium, project.pressure_pa, mats[0].material_id
    )
    hydro = analyze_route(project, diameter_m=project.diameter.inner_diameter_m)
    assert hydro.total_length_m > 0
    assert hydro.total_head_loss_m != 0
    report = build_report(project)
    assert "Industrial Engineering Report" in report.markdown or "Problem Statement" in report.markdown
    assert "<html" in report.html.lower()
    assert "Hydraulic" in report.html or "Hydraulics" in report.markdown
    assert "svg" in report.html.lower() or "chart" in report.html.lower()
def test_api_analyze_flow():
    from fastapi.testclient import TestClient
    from pipeflow_nexus.api.app import app

    client = TestClient(app)
    r = client.post("/design/projects", json={"name": "API Line", "medium": "crude_oil", "flow_m3s": 0.2})
    assert r.status_code == 200
    pid = r.json()["id"]
    r = client.post(
        f"/design/projects/{pid}/route",
        json={
            "waypoints": [
                {"lon": -94.98, "lat": 29.74},
                {"lon": -94.5, "lat": 30.0},
            ]
        },
    )
    assert r.status_code == 200
    r = client.post(f"/design/projects/{pid}/analyze")
    assert r.status_code == 200
    body = r.json()
    assert body["hydraulics"]["total_length_m"] > 0
    assert len(body["materials"]) >= 1
    assert body["diameter"]["inner_diameter_m"] > 0
    r = client.get(f"/design/projects/{pid}/report?format=markdown")
    assert r.status_code == 200
    assert "Report" in r.text
    assert "Problem" in r.text or "Industrial" in r.text or "PLM" in r.text
    r = client.get(f"/design/projects/{pid}/report?format=html")
    assert r.status_code == 200
    assert "svg" in r.text.lower() or "chart" in r.text.lower()
    # Clear route persists and wipes analysis
    r = client.put(f"/design/projects/{pid}", json={"waypoints": []})
    assert r.status_code == 200
    cleared = r.json()
    assert cleared["waypoints"] == []
    assert cleared["hydraulics"] is None
    assert cleared["elevation"] is None
    assert cleared["materials"] == []
    assert cleared["diameter"] is None
