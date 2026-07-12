"""Optional NeqSim multiphase fluids bridge (equinor/neqsim-python)."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def gas_density_kg_m3(
    methane_fraction: float = 0.9,
    ethane_fraction: float = 0.1,
    temperature_k: float = 298.15,
    pressure_bara: float = 50.0,
) -> dict[str, float]:
    """Flash a simple natural gas and return density. Requires `pip install neqsim`."""
    try:
        from neqsim.thermo import TPflash, fluid
    except ImportError as exc:
        raise ImportError("Install neqsim: pip install neqsim") from exc

    gas = fluid("srk")
    gas.addComponent("methane", methane_fraction)
    gas.addComponent("ethane", ethane_fraction)
    gas.setTemperature(temperature_k, "K")
    gas.setPressure(pressure_bara, "bara")
    TPflash(gas)
    gas.initProperties()
    return {
        "density_kg_m3": float(gas.getDensity("kg/m3")),
        "z_factor": float(gas.getZ()),
        "pressure_bara": pressure_bara,
        "temperature_k": temperature_k,
    }


def beggs_brill_pipe_length_m(
    length_m: float,
    diameter_m: float,
    inlet_pressure_bara: float = 50.0,
    outlet_pressure_bara: float = 45.0,
) -> dict[str, float]:
    """Steady multiphase pipe segment via NeqSim processTools."""
    try:
        from neqsim import jneqsim
        from neqsim.process import processTools
    except ImportError as exc:
        raise ImportError("Install neqsim: pip install neqsim") from exc

    gas = jneqsim.thermo.system.SystemSrkEos(288.15, inlet_pressure_bara)
    gas.addComponent("methane", 0.9)
    gas.addComponent("ethane", 0.1)
    gas.setMixingRule("classic")

    # Simplified — full pipeline model needs more setup
    logger.info("NeqSim pipe stub: L=%.0fm D=%.3fm", length_m, diameter_m)
    return {
        "length_m": length_m,
        "diameter_m": diameter_m,
        "inlet_pressure_bara": inlet_pressure_bara,
        "outlet_pressure_bara": outlet_pressure_bara,
        "note": "Use neqsim.process.processTools.add_beggs_brill_pipe for full model",
    }
