"""Tests for PipeFlow Nexus."""

from pathlib import Path

import pytest

from pipeflow_nexus.twin.models import DigitalTwinState, PipelineNetwork, SensorReading
from pipeflow_nexus.hydraulics.jeppson_solver import head_loss_single_pipe, solve_from_inp

FIXTURES = Path(__file__).parent / "fixtures"


def test_twin_sensor_alarm():
    state = DigitalTwinState(network=PipelineNetwork(name="test"))
    state.apply_sensor_reading(
        SensorReading(sensor_id="s1", tag="pressure_inlet", value=-100, unit="Pa")
    )
    assert any(a.severity == "critical" for a in state.alarms)


def test_head_loss():
    result = head_loss_single_pipe(0.1, 1000, 0.3, 0.00015)
    assert result["head_loss_m"] > 0
    assert result["reynolds"] > 0


@pytest.mark.parametrize("solver,fixture", [
    ("ch5", "ch5_test1.inp"),
    ("ch6b", "ch6b_test1.inp"),
])
def test_jeppson_solve(solver, fixture):
    pytest.importorskip("jeppson")
    results = solve_from_inp(FIXTURES / fixture, solver=solver)
    assert results["pipe_count"] > 0
    assert results["converged"] is True


def test_ngsi_ld_export():
    state = DigitalTwinState(network=PipelineNetwork(name="export-test"))
    doc = state.to_ngsi_ld()
    assert doc["type"] == "Pipeline"
    assert "id" in doc


def test_geo_junction_fields():
    from pipeflow_nexus.twin.models import Junction

    j = Junction(id="J1", label="Test", lat=29.7, lon=-94.9)
    assert j.lat == 29.7
    assert j.lon == -94.9
