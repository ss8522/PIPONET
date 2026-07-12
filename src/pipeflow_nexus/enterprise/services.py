"""Enterprise lifecycle services — rule-based working implementations."""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any

from pipeflow_nexus.design.models import DesignProject, fluid_info
from pipeflow_nexus.gis.geometry import path_length_m
from pipeflow_nexus.materials.recommender import load_catalog


def environment_analysis(project: DesignProject) -> dict[str, Any]:
    if not project.waypoints:
        # default Gulf Coast
        lat, lon = 29.9, -94.6
    else:
        lat = sum(w.lat for w in project.waypoints) / len(project.waypoints)
        lon = sum(w.lon for w in project.waypoints) / len(project.waypoints)

    # Deterministic synthetic climate/soil from coordinates
    coastal = abs(lon + 94.5) < 2 and 28 < lat < 31
    arid = lat > 32 or (lon < -100)
    temp_c = 18 + 12 * math.sin(math.radians(lat)) + (4 if coastal else 0)
    rainfall_mm = 1200 if coastal else (250 if arid else 700)
    soil = "clay-silt alluvial" if coastal else ("sandy desert" if arid else "loam")
    resistivity = 15 if coastal else (80 if arid else 40)
    corrosion = "high" if resistivity < 25 else ("moderate" if resistivity < 60 else "low")
    flood = "high" if coastal else "low"
    seismic = "moderate" if 29 < lat < 36 else "low"
    landslide = "elevated" if project.elevation and project.elevation.max_slope_pct > 8 else "low"

    return {
        "location": {"lat": round(lat, 4), "lon": round(lon, 4)},
        "climate": {
            "mean_temp_c": round(temp_c, 1),
            "temp_min_c": round(temp_c - 15, 1),
            "temp_max_c": round(temp_c + 18, 1),
            "rainfall_mm_yr": rainfall_mm,
            "humidity_pct": 78 if coastal else (35 if arid else 55),
            "wind_m_s": 6.5 if coastal else 4.0,
            "uv_index": 8 if arid else 6,
        },
        "soil": {
            "type": soil,
            "resistivity_ohm_m": resistivity,
            "ph": 7.8 if coastal else 7.2,
            "salinity": "high" if coastal else "low",
            "water_table_m": 1.5 if coastal else 8.0,
        },
        "risks": {
            "corrosion_index": corrosion,
            "flood_risk": flood,
            "earthquake_zones": seismic,
            "landslide_risk": landslide,
            "hurricane_exposure": "high" if coastal else "none",
        },
        "recommendations": [
            "Specify coating + cathodic protection" if corrosion != "low" else "Standard coating adequate",
            "Elevate valve stations above flood plain" if flood == "high" else "Standard burial depth OK",
            "Check seismic restraints on pump skids" if seismic != "low" else "Standard supports OK",
        ],
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def construction_bom(project: DesignProject) -> dict[str, Any]:
    length_m = path_length_m(project.waypoints) if project.waypoints else 0.0
    if project.elevation:
        length_m = max(length_m, project.elevation.total_length_m)
    d = project.diameter
    mat = project.materials[0] if project.materials else None
    od = d.outer_diameter_m if d else 0.3239
    wall = d.wall_thickness_m if d else 0.01
    kg_m = d.weight_kg_per_m if d else 80.0
    steel_t = kg_m * length_m / 1000.0
    unit_steel = 900.0  # USD/ton rough
    coating_m2 = math.pi * od * length_m
    valves = max(2, int(length_m / 8000) + 1)
    pumps = 1 if length_m > 5000 else 0
    labor_days = max(10, int(length_m / 500))
    capex = (
        steel_t * unit_steel
        + coating_m2 * 25
        + valves * 18000
        + pumps * 250000
        + labor_days * 1200 * 8
    )
    opex_yr = capex * 0.035
    return {
        "length_m": length_m,
        "length_km": length_m / 1000,
        "material": mat.name if mat else "Carbon Steel (assumed)",
        "lines": [
            {"item": "Line pipe", "qty": round(length_m, 1), "unit": "m", "notes": f"OD {od*1000:.0f} mm × {wall*1000:.1f} mm wall"},
            {"item": "Steel mass", "qty": round(steel_t, 2), "unit": "t", "notes": f"{kg_m:.1f} kg/m"},
            {"item": "External coating", "qty": round(coating_m2, 1), "unit": "m²", "notes": "3LPE assumed"},
            {"item": "Mainline valves", "qty": valves, "unit": "ea", "notes": "~1 per 8 km"},
            {"item": "Pump stations", "qty": pumps, "unit": "ea", "notes": "Based on length"},
            {"item": "Field labor", "qty": labor_days, "unit": "crew-days", "notes": "Rough productivity"},
            {"item": "Cathodic protection anodes", "qty": max(4, int(length_m / 2000)), "unit": "ea", "notes": "Sacrificial"},
        ],
        "capex_usd": round(capex, 0),
        "opex_usd_yr": round(opex_yr, 0),
        "carbon_tco2e": round(steel_t * 1.9 + length_m * 0.002, 1),
        "schedule_weeks": max(4, int(labor_days / 5)),
    }


def standards_check(project: DesignProject) -> dict[str, Any]:
    fluid = fluid_info(project.medium)
    checks: list[dict[str, Any]] = []
    mats = {m["id"]: m for m in load_catalog()}
    top = project.materials[0] if project.materials else None
    mat = mats.get(top.material_id) if top else None

    def add(code: str, status: str, detail: str) -> None:
        checks.append({"code": code, "status": status, "detail": detail})

    for std in fluid.typical_standards:
        add(std, "info", f"Applicable to {fluid.label} service")

    if mat:
        if project.pressure_pa <= mat["max_pressure_pa"]:
            add("Pressure rating", "pass", f"{project.pressure_pa/1e5:.1f} bar ≤ {mat['max_pressure_pa']/1e5:.0f} bar")
        else:
            add("Pressure rating", "fail", "Operating pressure exceeds material rating")
        if mat["min_temp_k"] <= project.temperature_k <= mat["max_temp_k"]:
            add("Temperature rating", "pass", "Within material temperature envelope")
        else:
            add("Temperature rating", "fail", "Outside material temperature envelope")
        for s in mat.get("standards") or []:
            add(s, "pass", f"Material {mat['name']} references {s}")
    else:
        add("Material selection", "warn", "Run Solve to select material")

    if project.diameter:
        v = project.diameter.velocity_m_s
        if fluid.velocity_min_m_s <= v <= fluid.velocity_max_m_s:
            add("Velocity criterion", "pass", f"{v:.2f} m/s within {fluid.velocity_min_m_s}–{fluid.velocity_max_m_s}")
        else:
            add("Velocity criterion", "warn", f"{v:.2f} m/s outside recommended band")

    if project.hydraulics and project.hydraulics.total_pressure_drop_pa > project.pressure_pa * 0.5:
        add("Hydraulic margin", "warn", "ΔP > 50% of inlet pressure — review pump staging")
    elif project.hydraulics:
        add("Hydraulic margin", "pass", "Pressure drop within preliminary margin")

    passed = sum(1 for c in checks if c["status"] == "pass")
    failed = sum(1 for c in checks if c["status"] == "fail")
    return {
        "summary": {"pass": passed, "fail": failed, "warn": sum(1 for c in checks if c["status"] == "warn"), "info": sum(1 for c in checks if c["status"] == "info")},
        "checks": checks,
        "overall": "fail" if failed else ("warn" if any(c["status"] == "warn" for c in checks) else "pass"),
    }


def ai_insights(project: DesignProject | None, twin_payload: dict[str, Any] | None) -> dict[str, Any]:
    insights: list[dict[str, Any]] = []
    if twin_payload:
        readings = twin_payload.get("sensor_readings") or {}
        for sid, r in readings.items():
            val = r.get("value", 0)
            if val < 1e5:
                insights.append({
                    "type": "leak_prediction",
                    "confidence": 0.82,
                    "severity": "high",
                    "title": f"Leak likelihood near {sid}",
                    "detail": f"Pressure {val/1e5:.2f} bar suggests breach or major draw-off",
                    "action": "Dispatch patrol + isolate nearest valves",
                })
            elif val < 2e6:
                insights.append({
                    "type": "pressure_anomaly",
                    "confidence": 0.61,
                    "severity": "medium",
                    "title": f"Soft pressure on {sid}",
                    "detail": "Below typical operating band for transmission",
                    "action": "Compare to hydraulic model setpoints",
                })
        alarms = twin_payload.get("alarms") or []
        if len(alarms) > 5:
            insights.append({
                "type": "sensor_fault",
                "confidence": 0.55,
                "severity": "medium",
                "title": "Alarm flood pattern",
                "detail": f"{len(alarms)} alarms — possible common-mode sensor issue",
                "action": "Validate PT calibration on affected tags",
            })

    if project and project.materials:
        mat = project.materials[0]
        if mat.corrosion_resistance == "moderate":
            insights.append({
                "type": "corrosion_prediction",
                "confidence": 0.7,
                "severity": "medium",
                "title": f"Corrosion watch — {mat.name}",
                "detail": "Moderate corrosion resistance for selected service",
                "action": "Plan ILI / coupon monitoring within 24 months",
            })
        if project.lifetime_years > mat.expected_life_years:
            insights.append({
                "type": "rul",
                "confidence": 0.75,
                "severity": "high",
                "title": "Life target exceeds material expectation",
                "detail": f"Design {project.lifetime_years:.0f}y > material {mat.expected_life_years:.0f}y",
                "action": "Upgrade material class or reduce design life",
            })

    if project and project.hydraulics:
        v = project.diameter.velocity_m_s if project.diameter else 0
        if v > 0:
            insights.append({
                "type": "energy_optimization",
                "confidence": 0.66,
                "severity": "low",
                "title": "Pump energy opportunity",
                "detail": f"Velocity {v:.2f} m/s — evaluate diameter +1 NPS for OPEX tradeoff",
                "action": "Run sensitivity on diameter vs CAPEX",
            })

    if not insights:
        insights.append({
            "type": "status",
            "confidence": 0.9,
            "severity": "low",
            "title": "Network nominal",
            "detail": "No high-severity AI flags from current twin/design state",
            "action": "Continue monitoring",
        })

    return {"generated_at": datetime.now(timezone.utc).isoformat(), "insights": insights}


def simulation_frames(project: DesignProject, scenario: str = "normal", steps: int = 40) -> dict[str, Any]:
    """Generate pressure-along-pipe animation frames for playback."""
    segs = project.hydraulics.segments if project.hydraulics else []
    if not segs:
        return {"scenario": scenario, "frames": [], "message": "Run hydraulic Solve first"}

    base = [
        {
            "station_km": s.station_end_m / 1000,
            "pressure_bar": (s.pressure_end_pa or 0) / 1e5,
            "head_loss_m": s.cumulative_head_loss_m,
        }
        for s in segs
    ]
    frames = []
    for i in range(steps):
        t = i / max(1, steps - 1)
        pts = []
        for j, p in enumerate(base):
            pressure = p["pressure_bar"]
            if scenario == "leak" and j >= len(base) // 2:
                # collapse downstream of mid-point over time
                pressure *= max(0.15, 1.0 - 0.85 * t)
            elif scenario == "surge":
                pressure *= 1.0 + 0.25 * math.sin(2 * math.pi * t + j * 0.4)
            else:
                pressure *= 1.0 + 0.03 * math.sin(2 * math.pi * t + j * 0.2)
            pts.append({**p, "pressure_bar": round(pressure, 3)})
        frames.append({"t": round(t, 3), "points": pts})
    return {"scenario": scenario, "frames": frames, "dt_s": 1.0}


def component_catalog() -> list[dict[str, Any]]:
    return [
        {"id": "pump-cent-1", "type": "pump", "name": "Centrifugal Pump 500 m³/h", "power_kw": 250, "cost_usd": 180000},
        {"id": "pump-cent-2", "type": "pump", "name": "Centrifugal Pump 200 m³/h", "power_kw": 90, "cost_usd": 75000},
        {"id": "valve-ball-12", "type": "valve", "name": "Ball Valve 12 in ESD", "cost_usd": 22000},
        {"id": "valve-gate-16", "type": "valve", "name": "Gate Valve 16 in", "cost_usd": 18000},
        {"id": "valve-check-12", "type": "valve", "name": "Check Valve 12 in", "cost_usd": 9000},
        {"id": "comp-1", "type": "compressor", "name": "Recip Compressor Skid", "power_kw": 1000, "cost_usd": 850000},
        {"id": "tank-1", "type": "tank", "name": "Storage Tank 5000 m³", "cost_usd": 420000},
        {"id": "fit-elbow", "type": "fitting", "name": "90° Elbow Sch40", "cost_usd": 400},
        {"id": "fit-tee", "type": "fitting", "name": "Equal Tee Sch40", "cost_usd": 650},
        {"id": "inst-pt", "type": "instrument", "name": "Pressure Transmitter", "cost_usd": 2500},
        {"id": "inst-ft", "type": "instrument", "name": "Flow Meter Ultrasonic", "cost_usd": 18000},
        {"id": "coat-3lpe", "type": "coating", "name": "3LPE Coating", "cost_usd_per_m2": 25},
        {"id": "insul-pu", "type": "insulation", "name": "PU Foam Insulation", "cost_usd_per_m2": 40},
        {"id": "cp-anode", "type": "cp", "name": "Sacrificial Anode", "cost_usd": 350},
    ]


def asset_register(twin_payload: dict[str, Any] | None, project: DesignProject | None) -> list[dict[str, Any]]:
    assets: list[dict[str, Any]] = []
    if twin_payload:
        net = twin_payload.get("network") or {}
        for j in net.get("junctions") or []:
            assets.append({
                "id": j.get("id"),
                "name": j.get("label"),
                "type": "junction",
                "status": j.get("status", "ok"),
                "health": 92 if j.get("status") == "ok" else 55,
                "rul_years": 18 if j.get("status") == "ok" else 4,
            })
        for s in net.get("segments") or []:
            assets.append({
                "id": s.get("id"),
                "name": s.get("label"),
                "type": "pipe",
                "status": s.get("status", "ok"),
                "health": 88,
                "rul_years": 22,
            })
        for p in net.get("pumps") or []:
            assets.append({**p, "type": "pump", "health": 80, "rul_years": 10})
        for v in net.get("valves") or []:
            assets.append({**v, "type": "valve", "health": 85, "rul_years": 12})
    if project and project.diameter:
        assets.append({
            "id": f"design-line-{project.id[:8]}",
            "name": project.name,
            "type": "design_pipeline",
            "status": "ok",
            "health": 100,
            "rul_years": project.lifetime_years,
            "length_km": (project.elevation.total_length_m if project.elevation else path_length_m(project.waypoints)) / 1000,
        })
    return assets
