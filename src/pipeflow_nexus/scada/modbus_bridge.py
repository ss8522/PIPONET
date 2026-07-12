"""Modbus TCP bridge — pattern from LizandroCloud/SCADABR-PYTHON (reimplemented for pymodbus 3.x)."""

from __future__ import annotations

import asyncio
import logging
import struct
import threading
from typing import Callable

from pymodbus.datastore import ModbusSequentialDataBlock, ModbusServerContext, ModbusSlaveContext
from pymodbus.server import StartAsyncTcpServer

logger = logging.getLogger(__name__)

# Register map (holding registers, 2 regs per float)
REG_PRESSURE_IN = 0
REG_FLOW_IN = 2
REG_VALVE_CMD = 4
REG_PRESSURE_SIM = 6
REG_FLOW_SIM = 8
REG_ALARM = 10


def _float_to_regs(value: float) -> list[int]:
    raw = struct.pack(">f", value)
    return [int.from_bytes(raw[0:2], "big"), int.from_bytes(raw[2:4], "big")]


def _regs_to_float(regs: list[int]) -> float:
    raw = regs[0].to_bytes(2, "big") + regs[1].to_bytes(2, "big")
    return struct.unpack(">f", raw)[0]


class ModbusTwinBridge:
    """Exposes twin sensor values and simulation outputs as Modbus floats."""

    def __init__(self, host: str = "0.0.0.0", port: int = 5028):
        self.host = host
        self.port = port
        self._hr = ModbusSequentialDataBlock(0, [0] * 100)
        self._store = ModbusSlaveContext(hr=self._hr, zero_mode=True)
        self._context = ModbusServerContext(slaves=self._store, single=True)
        self._on_update: Callable[[dict[str, float]], None] | None = None

    def set_callback(self, cb: Callable[[dict[str, float]], None]) -> None:
        self._on_update = cb

    def read_inputs(self) -> dict[str, float]:
        return {
            "pressure_pa": _regs_to_float(self._hr.getValues(3, REG_PRESSURE_IN, 2)),
            "flow_m3s": _regs_to_float(self._hr.getValues(3, REG_FLOW_IN, 2)),
            "valve_cmd_pct": _regs_to_float(self._hr.getValues(3, REG_VALVE_CMD, 2)),
        }

    def write_sim_outputs(self, pressure_pa: float, flow_m3s: float, alarm: float = 0.0) -> None:
        for addr, val in [
            (REG_PRESSURE_SIM, pressure_pa),
            (REG_FLOW_SIM, flow_m3s),
            (REG_ALARM, alarm),
        ]:
            regs = _float_to_regs(val)
            self._hr.setValues(3, addr, regs)

    async def _poll_loop(self) -> None:
        while True:
            if self._on_update:
                self._on_update(self.read_inputs())
            await asyncio.sleep(1.0)

    async def _run_server(self) -> None:
        await asyncio.gather(
            StartAsyncTcpServer(context=self._context, address=(self.host, self.port)),
            self._poll_loop(),
        )

    def start_background(self) -> threading.Thread:
        def _target():
            asyncio.run(self._run_server())

        t = threading.Thread(target=_target, daemon=True, name="modbus-bridge")
        t.start()
        return t


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    bridge = ModbusTwinBridge()

    def on_update(inputs: dict[str, float]) -> None:
        logger.info("Modbus inputs: %s", inputs)
        # Echo simulation outputs (MVP loopback)
        bridge.write_sim_outputs(
            pressure_pa=inputs.get("pressure_pa", 0) * 0.98,
            flow_m3s=inputs.get("flow_m3s", 0),
        )

    bridge.set_callback(on_update)
    logger.info("Modbus twin bridge on port %d", bridge.port)
    asyncio.run(bridge._run_server())


if __name__ == "__main__":
    main()
