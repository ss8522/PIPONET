"""Enterprise API tests."""

from pipeflow_nexus.design import store
from pipeflow_nexus.design.models import DesignProjectCreate, FluidMedium, RouteWaypoint
from pipeflow_nexus.gis.elevation import build_elevation_profile
from pipeflow_nexus.hydraulics.design_analysis import analyze_route
from pipeflow_nexus.materials.recommender import recommend_materials, size_pipe
from pipeflow_nexus.design.models import BudgetTier


def test_enterprise_endpoints(monkeypatch):
    from fastapi.testclient import TestClient
    from pipeflow_nexus.api.app import app

    monkeypatch.setenv("PIPEFLOW_EPHEMERAL", "1")
    store._loaded = False  # noqa: SLF001
    store.clear_projects()
    client = TestClient(app)

    r = client.post(
        "/design/projects",
        json={"name": "Ent", "medium": "water", "flow_m3s": 0.2, "pressure_pa": 2e6},
    )
    assert r.status_code == 200
    pid = r.json()["id"]

    client.post(
        f"/design/projects/{pid}/route",
        json={"waypoints": [{"lon": -94.98, "lat": 29.74}, {"lon": -94.5, "lat": 30.0}]},
    )
    client.post(f"/design/projects/{pid}/analyze")

    assert client.get(f"/enterprise/projects/{pid}/environment").status_code == 200
    bom = client.get(f"/enterprise/projects/{pid}/bom").json()
    assert bom["capex_usd"] > 0
    std = client.get(f"/enterprise/projects/{pid}/standards").json()
    assert "checks" in std
    sim = client.get(f"/enterprise/projects/{pid}/simulation?scenario=leak").json()
    assert len(sim["frames"]) > 0
    assert client.get(f"/enterprise/ai?project_id={pid}").status_code == 200
    assert client.get("/enterprise/assets").status_code == 200
    assert client.get("/enterprise/scada/status").status_code == 200
    assert client.get("/enterprise/components").status_code == 200
    assert client.get("/enterprise/health").json()["api"] == "ok"

    plm = client.get(f"/enterprise/projects/{pid}/plm-outputs").json()
    assert len(plm["dashboard_cards"]) == 12
    assert "hydraulics" in plm
    assert "cost" in plm
    assert "ai_predictions" in plm
    assert "operations" in plm

    plm = client.get(f"/enterprise/projects/{pid}/plm-outputs")
    assert plm.status_code == 200
    body = plm.json()
    assert "dashboard_cards" in body
    assert len(body["dashboard_cards"]) >= 12
    for key in (
        "project_info",
        "route",
        "environment",
        "fluid",
        "pipe_specification",
        "hydraulics",
        "thermal",
        "structural",
        "materials",
        "pumps",
        "valves",
        "ai_predictions",
        "digital_twin",
        "leak_detection",
        "asset_health",
        "construction",
        "cost",
        "environmental_impact",
        "compliance",
        "operations",
    ):
        assert key in body, key
    assert body["hydraulics"]["flow_rate_m3s"] > 0
    assert body["cost"]["total_capex_usd"] > 0
