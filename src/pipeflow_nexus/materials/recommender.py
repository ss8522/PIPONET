"""Rule-based material recommendation and pipe sizing."""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

from pipeflow_nexus.design.models import (
    BudgetTier,
    DiameterRecommendation,
    FluidMedium,
    MaterialRecommendation,
    ProjectScale,
    fluid_info,
)

CATALOG_PATH = Path(__file__).with_name("catalog_materials.json")

# NPS (inch) -> OD (m) approximate ASME B36.10 / copper CTS where noted
_STEEL_OD_M = {
    0.5: 0.0213,
    0.75: 0.0267,
    1.0: 0.0334,
    1.25: 0.0422,
    1.5: 0.0483,
    2: 0.0603,
    3: 0.0889,
    4: 0.1143,
    6: 0.1683,
    8: 0.2191,
    10: 0.2731,
    12: 0.3239,
    14: 0.3556,
    16: 0.4064,
    18: 0.4572,
    20: 0.5080,
    24: 0.6096,
    30: 0.7620,
    36: 0.9144,
}

# Schedule 40 wall thickness (m) by NPS
_SCH40_WALL_M = {
    0.5: 0.00277,
    0.75: 0.00287,
    1.0: 0.00338,
    1.25: 0.00356,
    1.5: 0.00368,
    2: 0.00391,
    3: 0.00549,
    4: 0.00602,
    6: 0.00711,
    8: 0.00818,
    10: 0.00927,
    12: 0.01031,
    14: 0.01113,
    16: 0.01270,
    18: 0.01427,
    20: 0.01509,
    24: 0.01748,
    30: 0.01588,
    36: 0.01905,
}

# Copper Type L approx OD / wall (m) for household
_COPPER_OD_M = {
    0.5: 0.015875,
    0.75: 0.022225,
    1.0: 0.028575,
    1.25: 0.034925,
    1.5: 0.041275,
    2.0: 0.053975,
}
_COPPER_WALL_M = {
    0.5: 0.00102,
    0.75: 0.00114,
    1.0: 0.00127,
    1.25: 0.00140,
    1.5: 0.00152,
    2.0: 0.00178,
}


@lru_cache(maxsize=1)
def load_catalog() -> list[dict]:
    with CATALOG_PATH.open() as fh:
        return json.load(fh)


def recommend_materials(
    medium: FluidMedium,
    pressure_pa: float,
    temperature_k: float,
    lifetime_years: float,
    budget_tier: BudgetTier,
    limit: int = 5,
    scale: ProjectScale = ProjectScale.TRANSMISSION,
) -> list[MaterialRecommendation]:
    medium_id = medium.value
    results: list[MaterialRecommendation] = []
    household_prefer = {"pex", "copper", "cpvc", "pvc", "hdpe"}
    transmission_prefer = {"cs", "cs_h2", "ss316", "duplex", "gre"}

    for mat in load_catalog():
        reasons: list[str] = []
        score = 50.0

        denied = mat.get("denied_media") or []
        allowed = mat.get("allowed_media") or []
        if medium_id in denied:
            continue
        if allowed and medium_id not in allowed:
            continue

        scales = mat.get("scales") or ["transmission", "distribution", "household"]
        if scale.value not in scales:
            continue

        if temperature_k > mat["max_temp_k"] or temperature_k < mat["min_temp_k"]:
            continue
        reasons.append("Within temperature rating")

        if pressure_pa > mat["max_pressure_pa"]:
            continue
        reasons.append("Within pressure rating")

        if mat["expected_life_years"] >= lifetime_years:
            score += 15
            reasons.append(f"Meets {lifetime_years:.0f}-year life target")
        else:
            score -= 10
            reasons.append(f"Life {mat['expected_life_years']:.0f}y below target")

        cost = mat["relative_cost"]
        if budget_tier == BudgetTier.LOW:
            score += max(0, 20 - cost * 8)
            if cost <= 1.0:
                reasons.append("Favors low-cost materials")
        elif budget_tier == BudgetTier.HIGH:
            score += cost * 4
            if mat["corrosion_resistance"] in ("good", "excellent"):
                reasons.append("Premium corrosion resistance")
        else:
            score += 10 - abs(cost - 1.5) * 3

        if mat["corrosion_resistance"] == "excellent":
            score += 10
        elif mat["corrosion_resistance"] == "good":
            score += 5

        if medium == FluidMedium.HYDROGEN and mat["id"] == "cs_h2":
            score += 25
            reasons.append("Hydrogen service specification")

        if scale == ProjectScale.HOUSEHOLD and mat["id"] in household_prefer:
            score += 20
            reasons.append("Suitable for household / building plumbing")
        if scale == ProjectScale.TRANSMISSION and mat["id"] in transmission_prefer:
            score += 12
            reasons.append("Suitable for transmission service")
        if scale == ProjectScale.DISTRIBUTION and mat["id"] in ("hdpe", "pvc", "cs", "ductile"):
            score += 12
            reasons.append("Common for distribution mains")

        results.append(
            MaterialRecommendation(
                material_id=mat["id"],
                name=mat["name"],
                score=score,
                reasons=reasons,
                corrosion_resistance=mat["corrosion_resistance"],
                relative_cost=cost,
                expected_life_years=mat["expected_life_years"],
                standards=list(mat.get("standards") or []),
            )
        )

    results.sort(key=lambda r: r.score, reverse=True)
    return results[:limit]


def _velocity_target(medium: FluidMedium, scale: ProjectScale) -> float:
    info = fluid_info(medium)
    if scale == ProjectScale.HOUSEHOLD:
        # Domestic water: keep velocities moderate to limit noise / erosion
        return 1.5 if medium == FluidMedium.WATER else 0.5 * (info.velocity_min_m_s + info.velocity_max_m_s)
    if scale == ProjectScale.DISTRIBUTION:
        return 1.2 if medium == FluidMedium.WATER else 0.5 * (info.velocity_min_m_s + info.velocity_max_m_s)
    return 0.5 * (info.velocity_min_m_s + info.velocity_max_m_s)


def size_pipe(
    flow_m3s: float,
    medium: FluidMedium,
    pressure_pa: float,
    material_id: str | None = None,
    scale: ProjectScale = ProjectScale.TRANSMISSION,
) -> DiameterRecommendation:
    v_target = _velocity_target(medium, scale)
    area = flow_m3s / max(v_target, 0.05)
    id_req = 2.0 * math.sqrt(area / math.pi)

    catalog = {m["id"]: m for m in load_catalog()}
    default_mat = "pex" if scale == ProjectScale.HOUSEHOLD else "cs"
    mat = catalog.get(material_id or default_mat, catalog.get(default_mat, catalog["cs"]))
    notes: list[str] = [
        f"Scale={scale.value}",
        f"Target velocity ≈ {v_target:.2f} m/s for {medium.value}",
    ]

    # Copper Type L table for household copper
    if mat["id"] == "copper":
        chosen = None
        for nps in sorted(_COPPER_OD_M):
            od = _COPPER_OD_M[nps]
            wall = _COPPER_WALL_M[nps]
            inner = od - 2 * wall
            if inner >= id_req * 0.95:
                chosen = nps
                id_final, od_final, wall_final = inner, od, wall
                break
        if chosen is None:
            chosen = 2.0
            od_final = _COPPER_OD_M[2.0]
            wall_final = _COPPER_WALL_M[2.0]
            id_final = od_final - 2 * wall_final
            notes.append("Flow needs larger than 2 in copper; verify design")
        velocity = flow_m3s / (math.pi * (id_final / 2) ** 2)
        weight = math.pi * (od_final**2 - id_final**2) / 4 * mat["density_kg_m3"]
        notes.append("Sized on copper Type L table (household)")
        return DiameterRecommendation(
            inner_diameter_m=id_final,
            outer_diameter_m=od_final,
            wall_thickness_m=wall_final,
            nominal_size_in=float(chosen),
            schedule="Type L",
            sdr=None,
            velocity_m_s=velocity,
            weight_kg_per_m=weight,
            notes=notes,
        )

    if mat.get("category") == "plastic":
        od = id_req / (9 / 11)
        wall = od / 11
        # Snap household plastics to common CTS sizes
        if scale == ProjectScale.HOUSEHOLD:
            for nps, copper_od in sorted(_COPPER_OD_M.items()):
                # PEX roughly matches copper CTS OD
                approx_id = copper_od * 0.85
                if approx_id >= id_req * 0.9:
                    od = copper_od
                    wall = od / 11
                    id_req = od - 2 * wall
                    notes.append(f"Snapped to ~{nps} in CTS plastic")
                    break
        weight = math.pi * (od**2 - id_req**2) / 4 * mat["density_kg_m3"]
        velocity = flow_m3s / max(1e-12, math.pi * (id_req / 2) ** 2)
        notes.append("Sized using SDR 11 plastic wall")
        notes.append("Informational: check AWWA / ASTM pressure class")
        return DiameterRecommendation(
            inner_diameter_m=id_req,
            outer_diameter_m=od,
            wall_thickness_m=wall,
            nominal_size_in=round(od / 0.0254, 2),
            schedule=None,
            sdr="SDR11",
            velocity_m_s=velocity,
            weight_kg_per_m=weight,
            notes=notes,
        )

    # Steel / stainless: find smallest NPS whose ID >= id_req
    nps_list = sorted(_STEEL_OD_M)
    if scale == ProjectScale.HOUSEHOLD:
        nps_list = [n for n in nps_list if n <= 4]
    elif scale == ProjectScale.DISTRIBUTION:
        nps_list = [n for n in nps_list if n <= 24]

    chosen_nps = None
    for nps in nps_list:
        od = _STEEL_OD_M[nps]
        wall = _SCH40_WALL_M.get(nps, 0.01)
        if pressure_pa > 5e6:
            wall *= 1.25
            notes.append("Increased wall for pressure > 50 bar (approx Sch 80)")
        inner = od - 2 * wall
        if inner >= id_req * 0.95:
            chosen_nps = nps
            id_final = inner
            od_final = od
            wall_final = wall
            break
    if chosen_nps is None:
        chosen_nps = nps_list[-1]
        od_final = _STEEL_OD_M[chosen_nps]
        wall_final = _SCH40_WALL_M.get(chosen_nps, 0.01)
        id_final = od_final - 2 * wall_final
        notes.append(f"Flow requires large diameter; capped at {chosen_nps} in for this scale")

    velocity = flow_m3s / (math.pi * (id_final / 2) ** 2)
    weight = math.pi * (od_final**2 - id_final**2) / 4 * mat["density_kg_m3"]
    schedule = "Sch80" if pressure_pa > 5e6 else "Sch40"
    notes.append("Informational: verify ASME B31.3/B31.4/B31.9 wall calculation")

    return DiameterRecommendation(
        inner_diameter_m=id_final,
        outer_diameter_m=od_final,
        wall_thickness_m=wall_final,
        nominal_size_in=float(chosen_nps),
        schedule=schedule,
        sdr=None,
        velocity_m_s=velocity,
        weight_kg_per_m=weight,
        notes=notes,
    )
