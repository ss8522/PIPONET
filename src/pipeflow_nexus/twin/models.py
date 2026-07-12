"""Pipeline digital twin domain model.

State-update pattern inspired by OpenFactoryTwin/ofact (Apache-2.0).
Entity semantics follow IndustryFusion JSON-LD concepts (Pipeline, Sensor).
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class AssetStatus(str, Enum):
    OK = "ok"
    WARNING = "warning"
    ALARM = "alarm"
    OFFLINE = "offline"


class SensorReading(BaseModel):
    sensor_id: str
    tag: str
    value: float
    unit: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PipelineSegment(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    label: str
    length_m: float
    diameter_m: float
    roughness_m: float = 0.00015
    from_junction: str
    to_junction: str
    flow_m3s: float | None = None
    head_loss_m: float | None = None
    status: AssetStatus = AssetStatus.OK


class Junction(BaseModel):
    id: str
    label: str
    pressure_pa: float | None = None
    elevation_m: float = 0.0
    lat: float | None = None
    lon: float | None = None
    status: AssetStatus = AssetStatus.OK


class Valve(BaseModel):
    id: str
    label: str
    segment_id: str
    position_pct: float = 100.0
    status: AssetStatus = AssetStatus.OK


class Pump(BaseModel):
    id: str
    label: str
    segment_id: str
    running: bool = False
    efficiency: float | None = None
    status: AssetStatus = AssetStatus.OK


class PipelineNetwork(BaseModel):
    """Top-level twin asset — maps to NGSI-LD Pipeline entity."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    segments: list[PipelineSegment] = Field(default_factory=list)
    junctions: list[Junction] = Field(default_factory=list)
    valves: list[Valve] = Field(default_factory=list)
    pumps: list[Pump] = Field(default_factory=list)
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def segment_by_id(self, segment_id: str) -> PipelineSegment | None:
        return next((s for s in self.segments if s.id == segment_id), None)

    def junction_by_id(self, junction_id: str) -> Junction | None:
        return next((j for j in self.junctions if j.id == junction_id), None)


class Alarm(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    severity: str  # info | warning | critical
    message: str
    asset_id: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    acknowledged: bool = False


class DigitalTwinState(BaseModel):
    """Runtime twin state — single source of truth for live pipeline."""

    network: PipelineNetwork
    sensor_readings: dict[str, SensorReading] = Field(default_factory=dict)
    alarms: list[Alarm] = Field(default_factory=list)
    simulation_snapshot: dict[str, Any] = Field(default_factory=dict)

    def apply_sensor_reading(self, reading: SensorReading) -> None:
        self.sensor_readings[reading.sensor_id] = reading
        self.network.updated_at = reading.timestamp
        self._check_pressure_anomaly(reading)

    def _check_pressure_anomaly(self, reading: SensorReading) -> None:
        if "pressure" not in reading.tag.lower():
            return

        now = datetime.now(timezone.utc)
        severity: str | None = None
        message: str | None = None
        if reading.value < 0:
            severity = "critical"
            message = f"Negative pressure on {reading.tag}"
        elif reading.value < 1e5:  # < 1 bar
            severity = "warning"
            message = f"Low pressure anomaly on {reading.tag}: {reading.value:.0f} Pa"
        else:
            # Pressure recovered — auto-ack open anomalies for this sensor
            for alarm in self.alarms:
                if (
                    not alarm.acknowledged
                    and alarm.asset_id == reading.sensor_id
                    and alarm.severity in ("warning", "critical")
                ):
                    alarm.acknowledged = True
            return

        # Dedupe: refresh existing open alarm for this asset instead of appending forever
        for alarm in self.alarms:
            if (
                not alarm.acknowledged
                and alarm.asset_id == reading.sensor_id
                and alarm.severity == severity
            ):
                alarm.message = message or alarm.message
                alarm.timestamp = now
                return

        self.alarms.append(
            Alarm(
                severity=severity,
                message=message or "",
                asset_id=reading.sensor_id,
                timestamp=now,
            )
        )
        # Soft cap history so UI stays responsive
        if len(self.alarms) > 200:
            self.alarms = self.alarms[-200:]

    def apply_hydraulic_results(self, results: dict[str, Any]) -> None:
        """Merge jeppson solver output into twin state."""
        self.simulation_snapshot = results
        for pipe in results.get("pipes", []):
            seg = self.segment_by_label(pipe.get("label", ""))
            if seg:
                seg.flow_m3s = pipe.get("flow_m3s")
                seg.head_loss_m = pipe.get("head_loss_m")
        for junc in results.get("junctions", []):
            j = self.network.junction_by_id(junc.get("id", ""))
            if j:
                j.pressure_pa = junc.get("pressure_pa")
        self.network.updated_at = datetime.now(timezone.utc)

    def segment_by_label(self, label: str) -> PipelineSegment | None:
        return next((s for s in self.network.segments if s.label == label), None)

    def to_ngsi_ld(self) -> dict[str, Any]:
        """Compact JSON-LD export (IndustryFusion datamodel pattern)."""
        return {
            "@context": "https://uri.etsi.org/ngsi-ld/v1/ngsi-ld-core-context.jsonld",
            "id": f"urn:pipeflow:Pipeline:{self.network.id}",
            "type": "Pipeline",
            "name": {"type": "Property", "value": self.network.name},
            "segmentCount": {"type": "Property", "value": len(self.network.segments)},
            "alarmCount": {"type": "Property", "value": len(self.alarms)},
            "dateModified": {"type": "Property", "value": self.network.updated_at.isoformat()},
        }
