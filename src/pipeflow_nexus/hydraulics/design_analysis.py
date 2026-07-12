"""Design-route hydraulic analysis (Darcy-Weisbach)."""

from __future__ import annotations

import math
from uuid import uuid4

from fluids.friction import friction_factor

from pipeflow_nexus.design.models import (
    DesignProject,
    DesignSegment,
    HydraulicAnalysis,
    SegmentHydraulics,
    fluid_props_at_temperature,
)
from pipeflow_nexus.gis.geometry import haversine_m


def analyze_route(project: DesignProject, diameter_m: float | None = None) -> HydraulicAnalysis:
    """Compute per-segment and total head loss for the project route."""
    if len(project.waypoints) < 2:
        raise ValueError("Route needs at least 2 waypoints")

    props = fluid_props_at_temperature(project.medium, project.temperature_k)
    density = props["density_kg_m3"]
    nu = props["kin_visc_m2s"]
    v_min = props["velocity_min_m_s"]
    v_max = props["velocity_max_m_s"]
    # Tighten domestic plumbing velocity guidance
    if getattr(project, "scale", None) is not None and project.scale.value == "household":
        v_min, v_max = 0.5, 2.5
    elif getattr(project, "scale", None) is not None and project.scale.value == "distribution":
        v_min, v_max = 0.6, 2.5

    if diameter_m is None:
        if project.diameter and project.diameter.inner_diameter_m > 0:
            diameter_m = project.diameter.inner_diameter_m
        else:
            v_target = 0.5 * (v_min + v_max)
            area = project.flow_m3s / max(v_target, 0.1)
            diameter_m = 2.0 * math.sqrt(area / math.pi)

    flow_area = math.pi * (diameter_m / 2) ** 2
    velocity = project.flow_m3s / flow_area
    # Smoother plastics for household; steel default otherwise
    rough_abs = 0.0000015 if getattr(project, "scale", None) and project.scale.value == "household" else 0.00015
    eroughness = rough_abs / diameter_m
    g = 9.80665

    segments_out: list[SegmentHydraulics] = []
    design_segments: list[DesignSegment] = []
    total_hl = 0.0
    station = 0.0
    pressure = project.pressure_pa
    warnings: list[str] = []

    if velocity < v_min:
        warnings.append(f"Velocity {velocity:.2f} m/s below recommended min {v_min:.2f} m/s")
    if velocity > v_max:
        warnings.append(f"Velocity {velocity:.2f} m/s above recommended max {v_max:.2f} m/s")

    for i, (a, b) in enumerate(zip(project.waypoints[:-1], project.waypoints[1:])):
        length = haversine_m(a.lon, a.lat, b.lon, b.lat)
        if length <= 0:
            continue
        re = velocity * diameter_m / nu
        f = float(friction_factor(Re=re, eD=eroughness))
        friction_hl = (f * length * velocity**2) / (2.0 * g * diameter_m)
        elev_hl = 0.0
        slope = 0.0
        if a.elev_m is not None and b.elev_m is not None:
            elev_hl = b.elev_m - a.elev_m
            slope = abs(elev_hl) / length * 100 if length > 0 else 0.0
        hl = friction_hl + elev_hl
        dp = hl * density * g
        total_hl += hl
        station_end = station + length
        pressure = pressure - dp

        seg_warn: list[str] = []
        if slope > 15:
            seg_warn.append(f"Steep slope {slope:.1f}%")
        if pressure < 1e5:
            seg_warn.append(f"Low pressure {pressure/1e5:.2f} bar at end")

        seg_id = str(uuid4())
        segments_out.append(
            SegmentHydraulics(
                segment_id=seg_id,
                from_index=i,
                to_index=i + 1,
                length_m=length,
                diameter_m=diameter_m,
                velocity_m_s=velocity,
                reynolds=re,
                friction_factor=f,
                head_loss_m=hl,
                pressure_drop_pa=dp,
                station_start_m=station,
                station_end_m=station_end,
                cumulative_head_loss_m=total_hl,
                pressure_end_pa=pressure,
                slope_pct=slope,
                warnings=seg_warn,
            )
        )
        design_segments.append(
            DesignSegment(
                id=seg_id,
                from_index=i,
                to_index=i + 1,
                length_m=length,
                diameter_m=diameter_m,
                head_loss_m=hl,
                velocity_m_s=velocity,
                reynolds=re,
            )
        )
        station = station_end

    project.segments = design_segments
    analysis = HydraulicAnalysis(
        total_length_m=sum(s.length_m for s in segments_out),
        total_head_loss_m=total_hl,
        total_pressure_drop_pa=total_hl * density * g,
        density_kg_m3=density,
        kin_visc_m2s=nu,
        segments=segments_out,
        warnings=warnings,
    )
    project.hydraulics = analysis
    return analysis
