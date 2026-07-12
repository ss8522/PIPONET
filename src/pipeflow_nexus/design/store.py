"""Design project store with optional disk persistence."""

from __future__ import annotations

import json
import os
from pathlib import Path

from pipeflow_nexus.design.models import (
    BudgetTier,
    DesignProject,
    DesignProjectCreate,
    DesignProjectUpdate,
    FluidMedium,
    ProjectScale,
    RouteWaypoint,
)

_projects: dict[str, DesignProject] = {}
_loaded = False

# Gulf Coast demo corridor (matches twin junctions) — transmission scale
DEMO_WAYPOINTS = [
    RouteWaypoint(lon=-94.9774, lat=29.7355, elev_m=8.0, label="Baytown Terminal"),
    RouteWaypoint(lon=-94.8908, lat=29.8477, elev_m=15.0, label="Mont Belvieu"),
    RouteWaypoint(lon=-94.8874, lat=30.0466, elev_m=22.0, label="Dayton Junction"),
    RouteWaypoint(lon=-94.7955, lat=30.0580, elev_m=18.0, label="Liberty Pump"),
    RouteWaypoint(lon=-94.1266, lat=30.0802, elev_m=6.0, label="Beaumont Receipt"),
]

# Neighborhood distribution (~1.2 km)
DISTRIBUTION_WAYPOINTS = [
    RouteWaypoint(lon=-95.3698, lat=29.7604, elev_m=12.0, label="Main tap"),
    RouteWaypoint(lon=-95.3650, lat=29.7615, elev_m=12.5, label="Block A"),
    RouteWaypoint(lon=-95.3605, lat=29.7628, elev_m=13.0, label="Block B"),
    RouteWaypoint(lon=-95.3560, lat=29.7640, elev_m=13.5, label="End hydrant"),
]

# House plumbing footprint (~18 m × 12 m) near Houston — household scale
# ~1e-5 deg ≈ 1.1 m latitude
HOUSEHOLD_WAYPOINTS = [
    RouteWaypoint(lon=-95.37000, lat=29.76000, elev_m=12.0, label="Meter / main"),
    RouteWaypoint(lon=-95.36995, lat=29.76002, elev_m=12.0, label="Kitchen"),
    RouteWaypoint(lon=-95.36990, lat=29.76005, elev_m=12.2, label="Bathroom"),
    RouteWaypoint(lon=-95.36988, lat=29.76008, elev_m=12.4, label="Upstairs"),
]


def defaults_for_scale(scale: ProjectScale) -> dict:
    if scale == ProjectScale.HOUSEHOLD:
        return {
            "flow_m3s": 0.0004,  # ~24 L/min peak fixture demand
            "pressure_pa": 3.5e5,  # ~3.5 bar domestic
            "lifetime_years": 25.0,
            "budget_tier": BudgetTier.MEDIUM,
            "medium": FluidMedium.WATER,
        }
    if scale == ProjectScale.DISTRIBUTION:
        return {
            "flow_m3s": 0.02,
            "pressure_pa": 6.0e5,
            "lifetime_years": 40.0,
            "budget_tier": BudgetTier.MEDIUM,
            "medium": FluidMedium.WATER,
        }
    return {
        "flow_m3s": 0.15,
        "pressure_pa": 1.0e6,
        "lifetime_years": 30.0,
        "budget_tier": BudgetTier.MEDIUM,
        "medium": FluidMedium.WATER,
    }


def seed_waypoints_for_scale(scale: ProjectScale) -> list[RouteWaypoint]:
    if scale == ProjectScale.HOUSEHOLD:
        return list(HOUSEHOLD_WAYPOINTS)
    if scale == ProjectScale.DISTRIBUTION:
        return list(DISTRIBUTION_WAYPOINTS)
    return list(DEMO_WAYPOINTS)


def _store_path() -> Path | None:
    """Return persistence path, or None for ephemeral (tests)."""
    if os.environ.get("PIPEFLOW_EPHEMERAL", "").lower() in ("1", "true", "yes"):
        return None
    raw = os.environ.get("PIPEFLOW_PROJECT_STORE")
    if raw:
        return Path(raw)
    return Path.home() / ".pipeflow-nexus" / "projects.json"


def _ensure_loaded() -> None:
    global _loaded
    if _loaded:
        return
    _loaded = True
    path = _store_path()
    if not path or not path.exists():
        return
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        for item in raw.get("projects", []):
            # Backfill scale for older saved projects
            if "scale" not in item:
                item["scale"] = ProjectScale.TRANSMISSION.value
            project = DesignProject.model_validate(item)
            _projects[project.id] = project
    except Exception:
        pass


def _persist() -> None:
    path = _store_path()
    if not path:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "projects": [p.model_dump(mode="json") for p in _projects.values()],
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def create_project(data: DesignProjectCreate) -> DesignProject:
    _ensure_loaded()
    payload = data.model_dump()
    seed = payload.pop("seed_route", True)
    defaults = defaults_for_scale(data.scale)
    # Apply scale defaults when create used stock transmission numbers
    if data.scale != ProjectScale.TRANSMISSION:
        if data.flow_m3s in (0.1, 0.15):
            payload["flow_m3s"] = defaults["flow_m3s"]
        if data.pressure_pa == 1.0e6:
            payload["pressure_pa"] = defaults["pressure_pa"]
        if data.lifetime_years == 30.0:
            payload["lifetime_years"] = defaults["lifetime_years"]

    project = DesignProject(**payload)
    if seed and len(project.waypoints) < 2:
        project.waypoints = seed_waypoints_for_scale(project.scale)
    _projects[project.id] = project
    _persist()
    return project


def get_project(project_id: str) -> DesignProject | None:
    _ensure_loaded()
    return _projects.get(project_id)


def list_projects() -> list[DesignProject]:
    _ensure_loaded()
    return sorted(_projects.values(), key=lambda p: p.updated_at, reverse=True)


def update_project(project_id: str, data: DesignProjectUpdate) -> DesignProject | None:
    _ensure_loaded()
    project = _projects.get(project_id)
    if not project:
        return None
    patch = data.model_dump(exclude_unset=True)
    for key, value in patch.items():
        setattr(project, key, value)
    # Clearing or shrinking the route invalidates analysis results
    if "waypoints" in patch and len(patch["waypoints"] or []) < 2:
        project.elevation = None
        project.hydraulics = None
        project.materials = []
        project.diameter = None
    project.touch()
    _persist()
    return project


def save_project(project: DesignProject) -> DesignProject:
    _ensure_loaded()
    project.touch()
    _projects[project.id] = project
    _persist()
    return project


def clear_projects() -> None:
    global _loaded
    _projects.clear()
    _loaded = True
    path = _store_path()
    if path and path.exists():
        try:
            path.unlink()
        except OSError:
            pass


def ensure_demo_project() -> DesignProject:
    """Create or return a seeded Gulf Coast design project with a route."""
    _ensure_loaded()
    for project in _projects.values():
        if project.name.startswith("Gulf Coast") or project.name.startswith("Phase 1"):
            if getattr(project, "scale", None) is None:
                project.scale = ProjectScale.TRANSMISSION
            if len(project.waypoints) < 2:
                project.waypoints = list(DEMO_WAYPOINTS)
                save_project(project)
            return project

    project = create_project(
        DesignProjectCreate(
            name="Gulf Coast Demo Design",
            scale=ProjectScale.TRANSMISSION,
            medium=FluidMedium.WATER,
            flow_m3s=0.15,
            pressure_pa=1.0e6,
            temperature_k=293.15,
            lifetime_years=30,
            budget_tier=BudgetTier.MEDIUM,
            seed_route=True,
        )
    )
    return project
