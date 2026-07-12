"""Unified enterprise PLM outputs — engineering, ops, AI, and business metrics."""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Any

from pipeflow_nexus.design.models import DesignProject, FluidMedium, fluid_info, fluid_props_at_temperature
from pipeflow_nexus.enterprise import services as ent
from pipeflow_nexus.gis.geometry import path_length_m

G = 9.80665
STEEL_E_PA = 2.0e11
STEEL_ALPHA = 1.2e-5
STEEL_SMYS_PA = 3.59e8  # API 5L X52 approx


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _length_m(project: DesignProject) -> float:
    if project.elevation:
        return project.elevation.total_length_m
    if project.hydraulics:
        return project.hydraulics.total_length_m
    return path_length_m(project.waypoints) if project.waypoints else 0.0


def _avg(xs: list[float], default: float = 0.0) -> float:
    return sum(xs) / len(xs) if xs else default


def _phase(medium: FluidMedium) -> str:
    if medium in (FluidMedium.NATURAL_GAS, FluidMedium.HYDROGEN, FluidMedium.STEAM):
        return "Gas"
    if medium in (FluidMedium.LNG, FluidMedium.LPG, FluidMedium.CO2):
        return "Dense / two-phase capable"
    return "Liquid"


def _design_standard(project: DesignProject) -> str:
    meta = getattr(project, "design_standard", None)
    if meta:
        return meta
    fluid = fluid_info(project.medium)
    return fluid.typical_standards[0] if fluid.typical_standards else "ASME B31.3"


def _status(project: DesignProject) -> str:
    return getattr(project, "pipeline_status", None) or (
        "Operational" if project.hydraulics else "Design"
    )


def project_information(project: DesignProject) -> dict[str, Any]:
    return {
        "project_name": project.name,
        "client": getattr(project, "client", None) or "PipeFlow Demo Client",
        "pipeline_name": getattr(project, "pipeline_name", None) or project.name,
        "pipeline_id": project.id,
        "engineer": getattr(project, "engineer", None) or "Lead Pipeline Engineer",
        "design_standard": _design_standard(project),
        "revision_number": getattr(project, "revision", None) or "A",
        "date": project.updated_at.date().isoformat(),
        "design_life_years": project.lifetime_years,
        "pipeline_status": _status(project),
        "scale": project.scale.value if hasattr(project.scale, "value") else project.scale,
        "budget_tier": project.budget_tier.value if hasattr(project.budget_tier, "value") else project.budget_tier,
    }


def route_information(project: DesignProject) -> dict[str, Any]:
    length = _length_m(project)
    segs = project.hydraulics.segments if project.hydraulics else []
    elev = project.elevation
    coords = [{"lon": w.lon, "lat": w.lat, "elev_m": w.elev_m, "label": w.label} for w in project.waypoints]
    avg_slope = 0.0
    if elev and elev.total_length_m > 0:
        avg_slope = abs(elev.rise_m - elev.fall_m) / elev.total_length_m * 100.0
    elif segs:
        avg_slope = _avg([abs(s.slope_pct) for s in segs])

    # Heuristic crossing counts from length / terrain
    river = max(0, int(length / 25000))
    road = max(0, int(length / 8000))
    rail = max(0, int(length / 40000))
    tunnel = 1 if elev and elev.max_slope_pct > 12 else 0
    bridge = max(0, river)

    return {
        "total_pipeline_length_km": round(length / 1000.0, 4),
        "total_pipeline_length_m": round(length, 2),
        "number_of_segments": len(segs) or max(0, len(project.waypoints) - 1),
        "gps_coordinates": coords,
        "elevation_profile": {
            "points": [
                {"lon": p.lon, "lat": p.lat, "elev_m": p.elev_m, "label": p.label}
                for p in (elev.points if elev else [])
            ],
            "min_elev_m": elev.min_elev_m if elev else None,
            "max_elev_m": elev.max_elev_m if elev else None,
            "rise_m": elev.rise_m if elev else None,
            "fall_m": elev.fall_m if elev else None,
            "max_slope_pct": elev.max_slope_pct if elev else None,
        },
        "highest_elevation_m": elev.max_elev_m if elev else None,
        "lowest_elevation_m": elev.min_elev_m if elev else None,
        "average_slope_pct": round(avg_slope, 3),
        "river_crossings": river,
        "road_crossings": road,
        "railway_crossings": rail,
        "tunnel_sections": tunnel,
        "bridge_sections": bridge,
    }


def environmental_results(project: DesignProject) -> dict[str, Any]:
    env = ent.environment_analysis(project)
    climate = env["climate"]
    soil = env["soil"]
    risks = env["risks"]
    return {
        "climate_zone": (
            "Humid subtropical coastal"
            if risks.get("hurricane_exposure") == "high"
            else ("Arid / semi-arid" if climate["humidity_pct"] < 40 else "Temperate continental")
        ),
        "soil_type": soil["type"],
        "soil_ph": soil["ph"],
        "soil_resistivity_ohm_m": soil["resistivity_ohm_m"],
        "flood_risk": risks["flood_risk"],
        "landslide_risk": risks["landslide_risk"],
        "earthquake_zone": risks["earthquake_zones"],
        "corrosion_risk": risks["corrosion_index"],
        "ambient_temperature_c": climate["mean_temp_c"],
        "ambient_temperature_min_c": climate["temp_min_c"],
        "ambient_temperature_max_c": climate["temp_max_c"],
        "groundwater_level_m": soil["water_table_m"],
        "wind_load_m_s": climate["wind_m_s"],
        "uv_exposure_index": climate["uv_index"],
        "rainfall_mm_yr": climate["rainfall_mm_yr"],
        "humidity_pct": climate["humidity_pct"],
        "recommendations": env["recommendations"],
        "location": env["location"],
    }


def fluid_properties(project: DesignProject) -> dict[str, Any]:
    info = fluid_info(project.medium)
    props = fluid_props_at_temperature(project.medium, project.temperature_k)
    rho = props["density_kg_m3"]
    nu = props["kin_visc_m2s"]
    mu = rho * nu
    sg = rho / 1000.0
    # Approximate vapor pressure / Cp / k from fluid class
    vapor = {
        FluidMedium.WATER: 2339.0,
        FluidMedium.CRUDE_OIL: 5000.0,
        FluidMedium.DIESEL: 300.0,
        FluidMedium.LPG: 8.0e5,
        FluidMedium.LNG: 1.0e5,
    }.get(project.medium, 2000.0)
    cp = {
        FluidMedium.WATER: 4182.0,
        FluidMedium.CRUDE_OIL: 2100.0,
        FluidMedium.NATURAL_GAS: 2200.0,
        FluidMedium.HYDROGEN: 14300.0,
        FluidMedium.STEAM: 2010.0,
    }.get(project.medium, 2000.0)
    k_th = {
        FluidMedium.WATER: 0.6,
        FluidMedium.CRUDE_OIL: 0.13,
        FluidMedium.NATURAL_GAS: 0.03,
        FluidMedium.HYDROGEN: 0.18,
        FluidMedium.STEAM: 0.025,
    }.get(project.medium, 0.15)
    z = 1.0 if _phase(project.medium) == "Liquid" else 0.9
    return {
        "fluid_type": info.label,
        "fluid_id": project.medium.value,
        "density_kg_m3": round(rho, 3),
        "dynamic_viscosity_pa_s": float(f"{mu:.6e}"),
        "kinematic_viscosity_m2s": float(f"{nu:.6e}"),
        "specific_gravity": round(sg, 4),
        "vapor_pressure_pa": vapor,
        "compressibility_factor": z,
        "heat_capacity_j_kg_k": cp,
        "thermal_conductivity_w_m_k": k_th,
        "phase": _phase(project.medium),
        "temperature_k": project.temperature_k,
        "temperature_c": round(project.temperature_k - 273.15, 2),
        "standards": info.typical_standards,
    }


def pipe_specification(project: DesignProject) -> dict[str, Any]:
    d = project.diameter
    mat = project.materials[0] if project.materials else None
    length = _length_m(project)
    if not d:
        return {
            "material": mat.name if mat else None,
            "status": "pending_solve",
            "message": "Run Analyze to size pipe",
        }
    od = d.outer_diameter_m
    id_ = d.inner_diameter_m
    wall = d.wall_thickness_m
    weight = d.weight_kg_per_m
    dn = round(id_ * 1000) if id_ else None
    roughness = 4.5e-5 if (mat and "steel" in mat.name.lower()) else 1.5e-6
    coating = "3LPE" if length > 100 else ("FBE" if mat else "None")
    lining = "Epoxy" if project.medium in (FluidMedium.WATER, FluidMedium.WASTEWATER) else "None"
    insulation = 0.05 if project.medium in (FluidMedium.STEAM, FluidMedium.LNG) else 0.0
    return {
        "material": mat.name if mat else "TBD",
        "material_id": mat.material_id if mat else None,
        "pipe_schedule": d.schedule or d.sdr or "—",
        "pipe_class": "Class 600" if project.pressure_pa > 5e6 else ("Class 300" if project.pressure_pa > 2e6 else "Class 150"),
        "nominal_diameter_dn": dn,
        "nominal_size_in": d.nominal_size_in,
        "internal_diameter_m": id_,
        "internal_diameter_mm": round(id_ * 1000, 2),
        "outer_diameter_m": od,
        "outer_diameter_mm": round(od * 1000, 2),
        "wall_thickness_m": wall,
        "wall_thickness_mm": round(wall * 1000, 2),
        "roughness_m": roughness,
        "coating_type": coating,
        "lining_type": lining,
        "insulation_thickness_m": insulation,
        "weight_per_meter_kg": round(weight, 2),
        "total_pipe_weight_t": round(weight * length / 1000.0, 3),
        "notes": d.notes,
    }


def hydraulic_results(project: DesignProject) -> dict[str, Any]:
    h = project.hydraulics
    d = project.diameter
    if not h:
        return {"status": "pending_solve", "message": "Run Analyze for hydraulics"}

    segs = h.segments
    v = d.velocity_m_s if d else (_avg([s.velocity_m_s for s in segs]) if segs else 0.0)
    re = _avg([s.reynolds for s in segs]) if segs else 0.0
    f = _avg([s.friction_factor for s in segs]) if segs else 0.0
    rho = h.density_kg_m3
    q = project.flow_m3s
    m_dot = q * rho
    p_in = project.pressure_pa
    p_out = segs[-1].pressure_end_pa if segs and segs[-1].pressure_end_pa is not None else p_in - h.total_pressure_drop_pa
    elev = project.elevation
    static_head = (elev.max_elev_m - elev.min_elev_m) if elev else 0.0
    dynamic_head = h.total_head_loss_m
    total_head = static_head + dynamic_head
    pump_eff = 0.78
    pump_power_w = (rho * G * q * total_head) / max(pump_eff, 0.1) if total_head > 0 else 0.0
    # NPSHa approx: atmospheric + static suction - vapor - losses
    vapor = fluid_properties(project)["vapor_pressure_pa"]
    npsha = max(0.5, (101325 + 5 * rho * G - vapor) / (rho * G) - 1.0)
    npshr = 3.5 if q > 0.05 else 2.0
    a_wave = 1000.0  # m/s approximate acoustic velocity in liquid-filled steel pipe
    water_hammer_pa = rho * a_wave * v
    surge_pa = water_hammer_pa * 0.6
    transit = (h.total_length_m / max(v, 1e-6)) if v > 0 else None
    id_m = d.inner_diameter_m if d else (segs[0].diameter_m if segs else 0.1)
    volume = math.pi * (id_m / 2) ** 2 * h.total_length_m
    residence = volume / max(q, 1e-12)

    hgl = [
        {
            "station_m": s.station_end_m,
            "pressure_pa": s.pressure_end_pa,
            "head_m": ((s.pressure_end_pa or 0) / (rho * G)) if s.pressure_end_pa is not None else None,
            "cumulative_head_loss_m": s.cumulative_head_loss_m,
        }
        for s in segs
    ]
    egl = [
        {
            "station_m": s.station_end_m,
            "energy_head_m": (
                ((s.pressure_end_pa or 0) / (rho * G)) + (s.velocity_m_s**2) / (2 * G)
                if s.pressure_end_pa is not None
                else None
            ),
        }
        for s in segs
    ]

    return {
        "flow_rate_m3s": q,
        "flow_rate_m3h": round(q * 3600, 3),
        "mass_flow_rate_kg_s": round(m_dot, 3),
        "velocity_m_s": round(v, 4),
        "reynolds_number": round(re, 1),
        "friction_factor": round(f, 6),
        "pressure_inlet_pa": p_in,
        "pressure_inlet_bar": round(p_in / 1e5, 3),
        "pressure_outlet_pa": p_out,
        "pressure_outlet_bar": round((p_out or 0) / 1e5, 3),
        "pressure_drop_pa": h.total_pressure_drop_pa,
        "pressure_drop_bar": round(h.total_pressure_drop_pa / 1e5, 3),
        "head_loss_m": round(h.total_head_loss_m, 3),
        "static_head_m": round(static_head, 3),
        "dynamic_head_m": round(dynamic_head, 3),
        "total_head_m": round(total_head, 3),
        "hydraulic_grade_line": hgl,
        "energy_grade_line": egl,
        "pump_head_m": round(total_head, 3),
        "pump_efficiency": pump_eff,
        "pump_power_kw": round(pump_power_w / 1000.0, 2),
        "npsh_available_m": round(npsha, 2),
        "npsh_required_m": npshr,
        "cavitation_risk": "high" if npsha < npshr else ("moderate" if npsha < npshr * 1.3 else "low"),
        "water_hammer_pressure_pa": round(water_hammer_pa, 0),
        "water_hammer_pressure_bar": round(water_hammer_pa / 1e5, 2),
        "surge_pressure_pa": round(surge_pa, 0),
        "surge_pressure_bar": round(surge_pa / 1e5, 2),
        "transit_time_s": round(transit, 1) if transit is not None else None,
        "residence_time_s": round(residence, 1),
        "warnings": h.warnings,
        "segments": [s.model_dump(mode="json") for s in segs],
    }


def thermal_analysis(project: DesignProject, env: dict[str, Any] | None = None) -> dict[str, Any]:
    env = env or environmental_results(project)
    fluid = fluid_properties(project)
    t_f = fluid["temperature_c"]
    t_amb = env["ambient_temperature_c"]
    length = _length_m(project)
    d = project.diameter
    od = d.outer_diameter_m if d else 0.324
    insul = 0.05 if project.medium in (FluidMedium.STEAM, FluidMedium.LNG) else 0.0
    u = 2.5 if insul == 0 else 0.8  # W/m²K overall
    area = math.pi * od * length
    q_loss = u * area * (t_f - t_amb)  # W, signed
    wall_t = t_f - 0.15 * (t_f - t_amb)
    eff = 0.0 if insul == 0 else min(0.95, 1.0 - 0.8 / 2.5)
    return {
        "fluid_temperature_c": round(t_f, 2),
        "pipe_wall_temperature_c": round(wall_t, 2),
        "heat_loss_w": round(max(0.0, q_loss), 1),
        "heat_gain_w": round(max(0.0, -q_loss), 1),
        "insulation_efficiency": round(eff, 3),
        "ambient_temperature_c": t_amb,
        "temperature_gradient_c_per_km": round((t_f - t_amb) * 0.02, 3),
        "overall_u_w_m2_k": u,
        "insulation_thickness_m": insul,
    }


def structural_results(project: DesignProject) -> dict[str, Any]:
    d = project.diameter
    if not d:
        return {"status": "pending_solve", "message": "Run Analyze for structural estimates"}
    p = project.pressure_pa
    od = d.outer_diameter_m
    id_ = d.inner_diameter_m
    t = max(d.wall_thickness_m, 1e-6)
    # Barlow hoop stress
    hoop = p * id_ / (2 * t)
    long = hoop / 2.0
    von = math.sqrt(hoop**2 + long**2 - hoop * long)
    allow = STEEL_SMYS_PA / 1.5  # design factor ~0.67 → SF 1.5
    sf = allow / max(von, 1.0)
    dt = 20.0  # design ΔT °C
    expansion = STEEL_ALPHA * dt * _length_m(project)
    # Buried span estimate
    span = 6.0
    ei = STEEL_E_PA * (math.pi / 64) * (od**4 - id_**4)
    w = d.weight_kg_per_m * G
    deflection = (5 * w * span**4) / (384 * ei) if ei > 0 else 0.0
    anchor = hoop * math.pi * ((od / 2) ** 2 - (id_ / 2) ** 2) * 0.2
    support = w * span
    return {
        "hoop_stress_pa": round(hoop, 0),
        "hoop_stress_mpa": round(hoop / 1e6, 2),
        "longitudinal_stress_pa": round(long, 0),
        "longitudinal_stress_mpa": round(long / 1e6, 2),
        "von_mises_stress_pa": round(von, 0),
        "von_mises_stress_mpa": round(von / 1e6, 2),
        "maximum_allowable_stress_pa": round(allow, 0),
        "maximum_allowable_stress_mpa": round(allow / 1e6, 2),
        "safety_factor": round(sf, 2),
        "thermal_expansion_m": round(expansion, 4),
        "anchor_loads_n": round(anchor, 0),
        "support_loads_n": round(support, 0),
        "pipe_deflection_m": float(f"{deflection:.6e}"),
        "design_delta_t_c": dt,
    }


def material_recommendation_output(project: DesignProject) -> dict[str, Any]:
    mats = project.materials
    if not mats:
        return {"status": "pending_solve", "message": "Run Analyze for material recommendations"}
    top = mats[0]
    alts = mats[1:5]
    corr_map = {"excellent": 5, "high": 4, "good": 4, "moderate": 3, "fair": 2, "low": 1, "poor": 1}
    corr = corr_map.get(top.corrosion_resistance.lower(), 3)
    strength = 5 if top.relative_cost >= 1.2 else (4 if top.relative_cost >= 0.9 else 3)
    cost = 5 if top.relative_cost <= 0.8 else (3 if top.relative_cost <= 1.2 else 1)
    env = environmental_results(project)
    cp = "Impressed current CP recommended" if env["corrosion_risk"] in ("high", "moderate") else "Sacrificial anodes adequate"
    coating = "3LPE + FBE dual layer" if env["corrosion_risk"] == "high" else "3LPE or FBE"
    return {
        "recommended_material": top.name,
        "recommended_material_id": top.material_id,
        "score": top.score,
        "alternative_materials": [{"name": m.name, "score": m.score, "life_years": m.expected_life_years} for m in alts],
        "corrosion_resistance_rating": corr,
        "corrosion_resistance": top.corrosion_resistance,
        "strength_rating": strength,
        "cost_rating": cost,
        "expected_life_years": top.expected_life_years,
        "maintenance_interval_years": max(1.0, top.expected_life_years / 10.0),
        "coating_recommendation": coating,
        "cathodic_protection_recommendation": cp,
        "reasons": top.reasons,
        "standards": top.standards,
    }


def pump_results(project: DesignProject, hydro: dict[str, Any] | None = None) -> dict[str, Any]:
    hydro = hydro or hydraulic_results(project)
    if hydro.get("status") == "pending_solve":
        return {"status": "pending_solve", "message": "Run Analyze for pump sizing"}
    q_m3h = hydro["flow_rate_m3h"]
    head = hydro["total_head_m"]
    power_kw = hydro["pump_power_kw"]
    eff = hydro["pump_efficiency"]
    motor = math.ceil(power_kw * 1.15 / 5) * 5 if power_kw > 0 else 0
    energy_kwh_yr = power_kw * 8760 * 0.65  # 65% load factor
    cost_yr = energy_kwh_yr * 0.12
    # Simple duty curve points
    curve = [
        {"flow_m3h": round(q_m3h * x, 2), "head_m": round(head * (1.2 - 0.2 * x), 2)}
        for x in (0.0, 0.5, 0.8, 1.0, 1.2)
    ]
    return {
        "pump_type": "Centrifugal (horizontal)",
        "pump_curve": curve,
        "duty_point": {"flow_m3h": q_m3h, "head_m": head, "efficiency": eff},
        "efficiency": eff,
        "motor_size_kw": motor,
        "rpm": 1780 if q_m3h < 500 else 1180,
        "power_consumption_kw": power_kw,
        "annual_energy_cost_usd": round(cost_yr, 0),
        "npsh_available_m": hydro.get("npsh_available_m"),
        "npsh_required_m": hydro.get("npsh_required_m"),
        "cavitation_risk": hydro.get("cavitation_risk"),
    }


def valve_results(project: DesignProject) -> dict[str, Any]:
    length = _length_m(project)
    d = project.diameter
    dn = round((d.inner_diameter_m if d else 0.3) * 1000)
    n_main = max(2, int(length / 8000) + 1)
    dp_valve = project.pressure_pa * 0.02
    return {
        "mainline_valves": n_main,
        "valve_type": "Full-bore ball (ESD capable)",
        "valve_diameter_dn": dn,
        "valve_position": "Open",
        "opening_percentage": 100.0,
        "pressure_drop_across_valve_pa": round(dp_valve, 0),
        "pressure_drop_across_valve_bar": round(dp_valve / 1e5, 3),
        "closing_time_s": 15.0 if dn >= 300 else 8.0,
        "recommended_actuator": "Electro-hydraulic fail-safe" if dn >= 300 else "Electric quarter-turn",
        "check_valves": max(1, n_main // 2),
        "control_valves": 1 if length > 2000 else 0,
    }


def ai_predictions(project: DesignProject, twin_payload: dict[str, Any] | None) -> dict[str, Any]:
    insights = ent.ai_insights(project, twin_payload)
    env = environmental_results(project)
    hydro = hydraulic_results(project) if project.hydraulics else {}
    mats = project.materials

    leak_p = 0.08
    burst_p = 0.02
    if twin_payload:
        for r in (twin_payload.get("sensor_readings") or {}).values():
            if r.get("value", 1e9) < 1e5:
                leak_p = max(leak_p, 0.78)
                burst_p = max(burst_p, 0.25)
    corr_idx = {"high": 0.82, "moderate": 0.55, "low": 0.25}.get(str(env["corrosion_risk"]), 0.4)
    rul = mats[0].expected_life_years if mats else project.lifetime_years
    if project.lifetime_years and mats:
        rul = min(rul, mats[0].expected_life_years)

    sensor_health = 95.0
    if twin_payload:
        alarms = twin_payload.get("alarms") or []
        sensor_health = max(40.0, 100.0 - 5.0 * len([a for a in alarms if not a.get("acknowledged")]))

    energy_score = 80.0
    if hydro.get("velocity_m_s"):
        v = hydro["velocity_m_s"]
        energy_score = max(40.0, 100.0 - abs(v - 1.5) * 15)

    demand = project.flow_m3s * 3600 * 24  # m³/day baseline
    maint = "High" if leak_p > 0.5 or corr_idx > 0.7 else ("Medium" if corr_idx > 0.45 else "Low")

    return {
        "leak_probability": round(leak_p, 3),
        "burst_probability": round(burst_p, 3),
        "corrosion_index": round(corr_idx, 3),
        "remaining_useful_life_years": round(rul, 1),
        "pump_failure_probability": round(0.05 + (0.1 if hydro.get("cavitation_risk") == "high" else 0), 3),
        "valve_failure_probability": 0.04,
        "sensor_health_pct": round(sensor_health, 1),
        "energy_optimization_score": round(energy_score, 1),
        "demand_forecast_m3_day": round(demand, 1),
        "maintenance_priority": maint,
        "ai_health_score": round((sensor_health + energy_score + (100 - leak_p * 100)) / 3, 1),
        "insights": insights["insights"],
        "generated_at": insights["generated_at"],
    }


def digital_twin_live(twin_payload: dict[str, Any] | None, project: DesignProject) -> dict[str, Any]:
    if not twin_payload:
        return {"status": "offline", "message": "Digital twin not connected"}
    net = twin_payload.get("network") or {}
    readings = twin_payload.get("sensor_readings") or {}
    pressures = [r.get("value", 0) for r in readings.values()]
    junctions = net.get("junctions") or []
    pumps = net.get("pumps") or []
    valves = net.get("valves") or []
    avg_p = _avg(pressures) if pressures else project.pressure_pa
    geo = None
    if junctions:
        with_geo = [j for j in junctions if j.get("lat") is not None]
        if with_geo:
            geo = {"lat": with_geo[0]["lat"], "lon": with_geo[0]["lon"]}
    elif project.waypoints:
        geo = {"lat": project.waypoints[0].lat, "lon": project.waypoints[0].lon}

    return {
        "live_pressure_pa": avg_p,
        "live_pressure_bar": round(avg_p / 1e5, 3),
        "live_temperature_c": round(project.temperature_k - 273.15, 2),
        "live_velocity_m_s": project.diameter.velocity_m_s if project.diameter else None,
        "live_flow_rate_m3s": project.flow_m3s,
        "valve_status": [{"id": v.get("id"), "position_pct": v.get("position_pct"), "status": v.get("status")} for v in valves]
        or [{"id": "mainline", "position_pct": 100, "status": "open"}],
        "pump_status": [{"id": p.get("id"), "running": p.get("running"), "status": p.get("status")} for p in pumps]
        or [{"id": "P-1", "running": True, "status": "ok"}],
        "tank_levels_pct": [72.0, 55.0],
        "compressor_status": "standby",
        "sensor_status": {
            sid: {"value": r.get("value"), "unit": r.get("unit"), "tag": r.get("tag")}
            for sid, r in readings.items()
        },
        "alarm_status": {
            "active": sum(1 for a in (twin_payload.get("alarms") or []) if not a.get("acknowledged")),
            "total": len(twin_payload.get("alarms") or []),
        },
        "gps_location": geo,
        "flow_direction": "forward",
        "network_name": net.get("name"),
    }


def leak_detection(project: DesignProject, twin_payload: dict[str, Any] | None, ai: dict[str, Any]) -> dict[str, Any]:
    leak_p = ai.get("leak_probability", 0)
    if leak_p < 0.2:
        return {
            "detected": False,
            "leak_probability": leak_p,
            "severity": "none",
            "confidence_level": round(1 - leak_p, 2),
            "recommended_response": "Continue routine monitoring",
        }

    # Locate near lowest-pressure sensor or mid-route
    location = "Mid-route (estimated)"
    station_km = (_length_m(project) / 2000.0) if _length_m(project) else 0.0
    if twin_payload:
        readings = twin_payload.get("sensor_readings") or {}
        if readings:
            worst = min(readings.items(), key=lambda kv: kv[1].get("value", 1e99))
            location = f"Near sensor {worst[0]}"
            # map sensor index roughly
            keys = list(readings.keys())
            idx = keys.index(worst[0])
            station_km = (_length_m(project) / 1000.0) * (idx / max(1, len(keys) - 1))

    rate = project.flow_m3s * 0.15 * leak_p
    size_mm = 5 + 40 * leak_p
    loss_m3_h = rate * 3600
    return {
        "detected": True,
        "leak_location": location,
        "station_km": round(station_km, 2),
        "estimated_leak_size_mm": round(size_mm, 1),
        "leak_rate_m3s": round(rate, 5),
        "leak_rate_m3h": round(loss_m3_h, 3),
        "severity": "critical" if leak_p > 0.6 else "warning",
        "confidence_level": round(min(0.95, 0.5 + leak_p / 2), 2),
        "estimated_product_loss_m3_h": round(loss_m3_h, 3),
        "time_since_detection_min": 3,
        "recommended_response": "Isolate nearest block valves, dispatch response team, notify control room",
    }


def asset_health(project: DesignProject, twin_payload: dict[str, Any] | None, ai: dict[str, Any]) -> dict[str, Any]:
    assets = ent.asset_register(twin_payload, project)
    by_type: dict[str, list[float]] = {}
    for a in assets:
        by_type.setdefault(str(a.get("type")), []).append(float(a.get("health", 80)))
    pipe_h = _avg(by_type.get("pipe", []) + by_type.get("design_pipeline", []), 90)
    pump_h = _avg(by_type.get("pump", []), 85)
    valve_h = _avg(by_type.get("valve", []), 88)
    comp_h = _avg(by_type.get("compressor", []), 90)
    overall = _avg([pipe_h, pump_h, valve_h, comp_h], 88)
    corr = ai.get("corrosion_index", 0.4) * 100
    d = project.diameter
    wall = d.wall_thickness_m if d else 0.01
    remaining = wall * (1 - corr / 200.0)
    due = (_now() + timedelta(days=365)).date().isoformat()
    return {
        "pipe_health_score": round(pipe_h, 1),
        "pump_health_score": round(pump_h, 1),
        "valve_health_score": round(valve_h, 1),
        "compressor_health_score": round(comp_h, 1),
        "overall_system_health": round(overall, 1),
        "corrosion_percentage": round(corr, 1),
        "wall_thickness_remaining_m": round(remaining, 5),
        "wall_thickness_remaining_mm": round(remaining * 1000, 2),
        "inspection_due_date": due,
        "assets": assets,
    }


def construction_outputs(project: DesignProject) -> dict[str, Any]:
    bom = ent.construction_bom(project)
    length = bom["length_m"]
    d = project.diameter
    od = d.outer_diameter_m if d else 0.324
    weld_spacing = 12.0  # m typical joint
    n_welds = max(0, int(length / weld_spacing))
    trench_w = od + 0.6
    trench_d = od + 1.2
    excav = length * trench_w * trench_d
    return {
        "total_steel_required_t": next((x["qty"] for x in bom["lines"] if x["item"] == "Steel mass"), 0),
        "total_pipe_length_m": round(length, 1),
        "welding_length_m": round(n_welds * math.pi * od, 1),
        "number_of_welds": n_welds,
        "excavation_volume_m3": round(excav, 1),
        "backfill_volume_m3": round(excav * 0.95, 1),
        "concrete_volume_m3": round(max(2.0, length / 500.0) * 1.5, 1),
        "labor_hours": round(bom["schedule_weeks"] * 5 * 8 * 6, 0),
        "equipment_hours": round(bom["schedule_weeks"] * 5 * 8 * 2, 0),
        "construction_duration_weeks": bom["schedule_weeks"],
        "bom_lines": bom["lines"],
    }


def cost_outputs(project: DesignProject) -> dict[str, Any]:
    bom = ent.construction_bom(project)
    hydro = hydraulic_results(project) if project.hydraulics else {}
    pump = pump_results(project, hydro) if project.hydraulics else {}
    length = bom["length_m"]
    steel_line = next((x for x in bom["lines"] if x["item"] == "Steel mass"), None)
    pipe_cost = (steel_line["qty"] * 900) if steel_line else bom["capex_usd"] * 0.4
    valve_cost = next((x["qty"] for x in bom["lines"] if x["item"] == "Mainline valves"), 0) * 18000
    pump_cost = next((x["qty"] for x in bom["lines"] if x["item"] == "Pump stations"), 0) * 250000
    labor = next((x["qty"] for x in bom["lines"] if x["item"] == "Field labor"), 0) * 1200 * 8
    coating = next((x["qty"] for x in bom["lines"] if x["item"] == "External coating"), 0) * 25
    transport = length * 2.5
    construction = labor + coating * 0.3
    material = pipe_cost + valve_cost + pump_cost + coating
    capex = bom["capex_usd"]
    energy = pump.get("annual_energy_cost_usd", 0) if isinstance(pump, dict) else 0
    maint = capex * 0.015
    opex = bom["opex_usd_yr"]
    life = project.lifetime_years
    lcc = capex + (opex + energy + maint) * life
    return {
        "pipe_cost_usd": round(pipe_cost, 0),
        "valve_cost_usd": round(valve_cost, 0),
        "pump_cost_usd": round(pump_cost, 0),
        "construction_cost_usd": round(construction, 0),
        "labor_cost_usd": round(labor, 0),
        "material_cost_usd": round(material, 0),
        "transportation_cost_usd": round(transport, 0),
        "total_capex_usd": round(capex, 0),
        "annual_opex_usd": round(opex, 0),
        "maintenance_cost_usd_yr": round(maint, 0),
        "energy_cost_usd_yr": round(energy, 0),
        "lifecycle_cost_usd": round(lcc, 0),
    }


def environmental_outputs(project: DesignProject) -> dict[str, Any]:
    bom = ent.construction_bom(project)
    env = environmental_results(project)
    co2 = bom["carbon_tco2e"]
    water = bom["length_m"] * 0.05  # hydrostatic test approx m³
    risk = {"high": 80, "moderate": 55, "elevated": 60, "low": 25, "none": 10}
    score = _avg(
        [
            risk.get(str(env["flood_risk"]), 40),
            risk.get(str(env["landslide_risk"]), 40),
            risk.get(str(env["corrosion_risk"]), 40),
            risk.get(str(env["earthquake_zone"]), 40),
        ],
        40,
    )
    return {
        "carbon_footprint_tco2e": co2,
        "co2_emissions_t": co2,
        "water_usage_m3": round(water, 1),
        "noise_impact_db": 65 if bom["length_km"] > 5 else 55,
        "land_disturbance_ha": round(bom["length_km"] * 0.02, 3),
        "environmental_risk_score": round(score, 1),
    }


def compliance_outputs(project: DesignProject) -> dict[str, Any]:
    std = ent.standards_check(project)
    struct = structural_results(project)
    codes = {c["code"]: c for c in std["checks"]}
    def flag(prefix: str) -> str:
        hits = [c for k, c in codes.items() if prefix.lower() in k.lower() or prefix.lower() in str(c.get("detail", "")).lower()]
        if any(h["status"] == "fail" for h in hits):
            return "fail"
        if any(h["status"] == "warn" for h in hits):
            return "warn"
        if hits:
            return "pass"
        return "info"

    violations = [c for c in std["checks"] if c["status"] in ("fail", "warn")]
    return {
        "asme_compliance": flag("ASME"),
        "api_compliance": flag("API"),
        "iso_compliance": flag("ISO"),
        "nace_compliance": flag("NACE"),
        "safety_margin": struct.get("safety_factor"),
        "design_violations": violations,
        "inspection_requirements": [
            "Visual + dimensional QC on welds",
            "Hydrostatic test at 1.25 × MAOP",
            "Coating holiday detection",
            "CP commissioning survey",
            f"Next ILI / inspection by {(_now() + timedelta(days=365)).date().isoformat()}",
        ],
        "overall": std["overall"],
        "summary": std["summary"],
        "checks": std["checks"],
    }


def operations_kpis(project: DesignProject, twin_payload: dict[str, Any] | None, ai: dict[str, Any], health: dict[str, Any]) -> dict[str, Any]:
    q = project.flow_m3s
    throughput_today = q * 3600 * 24
    alarms = (twin_payload or {}).get("alarms") or []
    active = sum(1 for a in alarms if not a.get("acknowledged"))
    availability = max(85.0, 99.5 - active * 0.5)
    downtime_h = (100 - availability) / 100 * 24
    pump = pump_results(project) if project.hydraulics else {}
    return {
        "total_throughput_m3_day_design": round(throughput_today, 1),
        "current_throughput_m3_day": round(throughput_today * 0.92, 1),
        "pipeline_availability_pct": round(availability, 2),
        "downtime_h_today": round(downtime_h, 2),
        "mtbf_h": 7200,
        "mttr_h": 4.5,
        "energy_efficiency_pct": ai.get("energy_optimization_score"),
        "pump_efficiency_pct": round((pump.get("efficiency") or 0) * 100, 1) if pump else None,
        "system_utilization_pct": 78.0,
        "alarm_count": len(alarms),
        "active_incidents": active,
        "maintenance_backlog": 3 if ai.get("maintenance_priority") == "High" else 1,
        "overall_system_health": health.get("overall_system_health"),
    }


def dashboard_cards(bundle: dict[str, Any]) -> list[dict[str, Any]]:
    """Top-row operator/engineer cards."""
    twin = bundle.get("digital_twin") or {}
    route = bundle.get("route") or {}
    hydro = bundle.get("hydraulics") or {}
    ai = bundle.get("ai_predictions") or {}
    health = bundle.get("asset_health") or {}
    ops = bundle.get("operations") or {}
    pump = bundle.get("pumps") or {}
    fluid = bundle.get("fluid") or {}

    def card(id_: str, label: str, value: Any, unit: str = "", tone: str = "neutral") -> dict[str, Any]:
        return {"id": id_, "label": label, "value": value, "unit": unit, "tone": tone}

    leak = ai.get("leak_probability")
    return [
        card("system_health", "System Health", health.get("overall_system_health", "—"), "%", "ok" if (health.get("overall_system_health") or 0) >= 80 else "warn"),
        card("length", "Pipeline Length", route.get("total_pipeline_length_km", "—"), "km"),
        card("flow", "Flow Rate", hydro.get("flow_rate_m3h") if hydro.get("flow_rate_m3h") is not None else "—", "m³/h"),
        card("pressure", "Pressure", twin.get("live_pressure_bar") or hydro.get("pressure_inlet_bar") or "—", "bar"),
        card("temperature", "Temperature", twin.get("live_temperature_c") or fluid.get("temperature_c") or "—", "°C"),
        card("pump_eff", "Pump Efficiency", round((pump.get("efficiency") or 0) * 100, 1) if pump.get("efficiency") else "—", "%"),
        card("alarms", "Active Alarms", (twin.get("alarm_status") or {}).get("active", ops.get("active_incidents", 0)), "", "alarm" if (twin.get("alarm_status") or {}).get("active", 0) else "ok"),
        card("leak_risk", "Leak Risk", round((leak or 0) * 100, 1) if leak is not None else "—", "%", "alarm" if (leak or 0) > 0.5 else "ok"),
        card("ai_health", "AI Health Score", ai.get("ai_health_score", "—"), ""),
        card("energy", "Energy Consumption", pump.get("power_consumption_kw", "—"), "kW"),
        card("sensors", "Active Sensors", len((twin.get("sensor_status") or {})), ""),
        card("throughput", "Throughput (Today)", ops.get("current_throughput_m3_day", "—"), "m³"),
    ]


def build_plm_outputs(project: DesignProject, twin_payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """Full enterprise PLM output pack (sections 1–20 + dashboard cards)."""
    env = environmental_results(project)
    fluid = fluid_properties(project)
    pipe = pipe_specification(project)
    hydro = hydraulic_results(project)
    thermal = thermal_analysis(project, env)
    structural = structural_results(project)
    materials = material_recommendation_output(project)
    pumps = pump_results(project, hydro if hydro.get("status") != "pending_solve" else None)
    valves = valve_results(project)
    ai = ai_predictions(project, twin_payload)
    twin = digital_twin_live(twin_payload, project)
    leak = leak_detection(project, twin_payload, ai)
    health = asset_health(project, twin_payload, ai)
    construction = construction_outputs(project)
    cost = cost_outputs(project)
    env_out = environmental_outputs(project)
    compliance = compliance_outputs(project)
    ops = operations_kpis(project, twin_payload, ai, health)

    bundle = {
        "generated_at": _now().isoformat(),
        "project_info": project_information(project),
        "route": route_information(project),
        "environment": env,
        "fluid": fluid,
        "pipe_specification": pipe,
        "hydraulics": hydro,
        "thermal": thermal,
        "structural": structural,
        "materials": materials,
        "pumps": pumps,
        "valves": valves,
        "ai_predictions": ai,
        "digital_twin": twin,
        "leak_detection": leak,
        "asset_health": health,
        "construction": construction,
        "cost": cost,
        "environmental_impact": env_out,
        "compliance": compliance,
        "operations": ops,
    }
    bundle["dashboard_cards"] = dashboard_cards(bundle)
    # Ensure flow card always has a numeric design value even before solve
    for c in bundle["dashboard_cards"]:
        if c["id"] == "flow" and c["value"] == "—":
            c["value"] = round(project.flow_m3s * 3600, 3)
            c["unit"] = "m³/h"
    return bundle
