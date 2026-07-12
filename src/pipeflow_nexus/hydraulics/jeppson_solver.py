"""Hydraulic analysis via jeppson-python."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from jeppson.input import get_data_line


def solve_from_inp(inp_path: str | Path, solver: str = "ch6b") -> dict[str, Any]:
    """Run a Jeppson network solver on a legacy .inp deck file.

    Args:
        inp_path: Path to Jeppson-format input file.
        solver: One of ch5, ch6a, ch6b, ch7.

    Returns:
        Structured results dict for twin state merge.
    """
    inp_path = Path(inp_path)
    solver = solver.lower()

    if solver == "ch5":
        from jeppson.ch5 import extract_case, solve_network_flows, set_pipe_derived_properties
    elif solver == "ch6a":
        from jeppson.ch6a import extract_case, solve_network_flows, set_pipe_derived_properties
    elif solver == "ch6b":
        from jeppson.ch6b import extract_case, solve_network_flows, set_pipe_derived_properties
    elif solver == "ch7":
        from jeppson.ch7 import extract_case, solve_network_flows, set_pipe_derived_properties
    else:
        raise ValueError(f"Unknown solver: {solver}")

    with inp_path.open() as fh:
        deck = [iline for iline in get_data_line(fh)]

    case_dom = extract_case(0, deck)
    if "next_iptr" in case_dom.get("params", {}):
        del case_dom["params"]["next_iptr"]

    if solver in ("ch5", "ch6a", "ch7"):
        set_pipe_derived_properties(case_dom["pipe"])
    else:
        set_pipe_derived_properties(case_dom)
    solve_network_flows(case_dom)

    return _case_to_dict(case_dom)


def head_loss_single_pipe(
    vol_flow_m3s: float,
    length_m: float,
    diameter_m: float,
    roughness_m: float,
    kin_visc_m2s: float = 1e-6,
) -> dict[str, float]:
    """Single-pipe Darcy-Weisbach head loss (jeppson CH2 logic)."""
    from jeppson.ch2 import calculate_headloss

    import math

    import scipy.constants as sc

    flow_area = math.pi * (diameter_m / 2) ** 2
    eroughness = roughness_m / diameter_m
    result = calculate_headloss(
        vol_flow_m3s,
        flow_area,
        length_m,
        diameter_m,
        eroughness,
        kin_visc_m2s,
        sc.g,
    )
    return {
        "head_loss_m": float(result.head_loss),
        "friction_factor": float(result.friction),
        "reynolds": float(result.Re),
        "velocity_m_s": float(result.vflow),
    }


def _case_to_dict(case_dom: dict) -> dict[str, Any]:
    pipes = []
    for p in case_dom.get("pipe", []):
        pipes.append(
            {
                "label": p.get("label", ""),
                "flow_m3s": _qty(p.get("vol_flow")),
                "head_loss_m": _qty(p.get("head_loss")),
                "velocity_m_s": _qty(p.get("vflow")),
                "reynolds": _qty(p.get("Re")),
            }
        )

    junctions = []
    for j in case_dom.get("junction", []):
        junctions.append(
            {
                "id": j.get("label", ""),
                "pressure_pa": _qty(j.get("pressure")),
                "elevation_m": _qty(j.get("elevation")),
            }
        )

    return {
        "solver": case_dom.get("params", {}).get("solver", "jeppson"),
        "converged": True,
        "pipes": pipes,
        "junctions": junctions,
        "loops": len(case_dom.get("loop", [])),
        "pipe_count": len(pipes),
    }


def _qty(val: Any) -> float | None:
    if val is None:
        return None
    if hasattr(val, "magnitude"):
        return float(val.magnitude)
    try:
        return float(val)
    except (TypeError, ValueError):
        return None
