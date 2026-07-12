"""Design-phase domain models for pipeline engineering projects."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class FluidMedium(str, Enum):
    WATER = "water"
    CRUDE_OIL = "crude_oil"
    DIESEL = "diesel"
    NATURAL_GAS = "natural_gas"
    HYDROGEN = "hydrogen"
    LNG = "lng"
    LPG = "lpg"
    STEAM = "steam"
    CO2 = "co2"
    SLURRY = "slurry"
    CHEMICAL = "chemical"
    WASTEWATER = "wastewater"


class BudgetTier(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ProjectScale(str, Enum):
    """Design scale — controls defaults, sizing, and map zoom."""

    TRANSMISSION = "transmission"  # long-distance pipelines (km)
    DISTRIBUTION = "distribution"  # neighborhood / utility mains (100s m – few km)
    HOUSEHOLD = "household"  # building / house plumbing (meters)


class RouteWaypoint(BaseModel):
    lon: float
    lat: float
    elev_m: float | None = None
    label: str | None = None


class DesignSegment(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    from_index: int
    to_index: int
    length_m: float
    diameter_m: float | None = None
    material_id: str | None = None
    head_loss_m: float | None = None
    velocity_m_s: float | None = None
    reynolds: float | None = None


class MaterialRecommendation(BaseModel):
    material_id: str
    name: str
    score: float
    reasons: list[str]
    corrosion_resistance: str
    relative_cost: float
    expected_life_years: float
    standards: list[str] = Field(default_factory=list)


class DiameterRecommendation(BaseModel):
    inner_diameter_m: float
    outer_diameter_m: float
    wall_thickness_m: float
    nominal_size_in: float | None = None
    schedule: str | None = None
    sdr: str | None = None
    velocity_m_s: float
    weight_kg_per_m: float
    notes: list[str] = Field(default_factory=list)


class SegmentHydraulics(BaseModel):
    segment_id: str
    from_index: int = 0
    to_index: int = 0
    length_m: float
    diameter_m: float
    velocity_m_s: float
    reynolds: float
    friction_factor: float
    head_loss_m: float
    pressure_drop_pa: float
    station_start_m: float = 0.0
    station_end_m: float = 0.0
    cumulative_head_loss_m: float = 0.0
    pressure_end_pa: float | None = None
    slope_pct: float = 0.0
    warnings: list[str] = Field(default_factory=list)


class HydraulicAnalysis(BaseModel):
    total_length_m: float
    total_head_loss_m: float
    total_pressure_drop_pa: float
    density_kg_m3: float
    kin_visc_m2s: float
    segments: list[SegmentHydraulics] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ElevationProfile(BaseModel):
    points: list[RouteWaypoint]
    total_length_m: float
    min_elev_m: float
    max_elev_m: float
    rise_m: float
    fall_m: float
    max_slope_pct: float


class EngineeringReport(BaseModel):
    title: str
    generated_at: datetime
    markdown: str
    html: str


class DesignProject(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str = "Untitled Pipeline"
    scale: ProjectScale = ProjectScale.TRANSMISSION
    medium: FluidMedium = FluidMedium.WATER
    flow_m3s: float = 0.1
    pressure_pa: float = 1.0e6
    temperature_k: float = 293.15
    lifetime_years: float = 30.0
    budget_tier: BudgetTier = BudgetTier.MEDIUM
    waypoints: list[RouteWaypoint] = Field(default_factory=list)
    segments: list[DesignSegment] = Field(default_factory=list)
    elevation: ElevationProfile | None = None
    hydraulics: HydraulicAnalysis | None = None
    materials: list[MaterialRecommendation] = Field(default_factory=list)
    diameter: DiameterRecommendation | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def touch(self) -> None:
        self.updated_at = datetime.now(timezone.utc)


class DesignProjectCreate(BaseModel):
    name: str = "Untitled Pipeline"
    scale: ProjectScale = ProjectScale.TRANSMISSION
    medium: FluidMedium = FluidMedium.WATER
    flow_m3s: float = 0.1
    pressure_pa: float = 1.0e6
    temperature_k: float = 293.15
    lifetime_years: float = 30.0
    budget_tier: BudgetTier = BudgetTier.MEDIUM
    seed_route: bool = True


class DesignProjectUpdate(BaseModel):
    name: str | None = None
    scale: ProjectScale | None = None
    medium: FluidMedium | None = None
    flow_m3s: float | None = None
    pressure_pa: float | None = None
    temperature_k: float | None = None
    lifetime_years: float | None = None
    budget_tier: BudgetTier | None = None
    waypoints: list[RouteWaypoint] | None = None


class RouteUpdate(BaseModel):
    waypoints: list[RouteWaypoint]


class FluidInfo(BaseModel):
    id: FluidMedium
    label: str
    description: str
    density_kg_m3: float
    kin_visc_m2s: float
    velocity_min_m_s: float
    velocity_max_m_s: float
    typical_standards: list[str]


def fluid_catalog() -> list[FluidInfo]:
    """Reference fluid properties at ~20 °C (MVP constants)."""
    return [
        FluidInfo(
            id=FluidMedium.WATER,
            label="Water",
            description="Potable / process water",
            density_kg_m3=998.0,
            kin_visc_m2s=1.0e-6,
            velocity_min_m_s=0.5,
            velocity_max_m_s=3.0,
            typical_standards=["AWWA", "ASME B31.3"],
        ),
        FluidInfo(
            id=FluidMedium.WASTEWATER,
            label="Wastewater",
            description="Sewage / wastewater",
            density_kg_m3=1005.0,
            kin_visc_m2s=1.2e-6,
            velocity_min_m_s=0.6,
            velocity_max_m_s=3.0,
            typical_standards=["AWWA"],
        ),
        FluidInfo(
            id=FluidMedium.CRUDE_OIL,
            label="Crude Oil",
            description="Liquid petroleum crude",
            density_kg_m3=850.0,
            kin_visc_m2s=1.0e-5,
            velocity_min_m_s=0.8,
            velocity_max_m_s=3.5,
            typical_standards=["ASME B31.4", "API 5L"],
        ),
        FluidInfo(
            id=FluidMedium.DIESEL,
            label="Diesel",
            description="Diesel / light distillate",
            density_kg_m3=830.0,
            kin_visc_m2s=3.0e-6,
            velocity_min_m_s=0.8,
            velocity_max_m_s=3.5,
            typical_standards=["ASME B31.4"],
        ),
        FluidInfo(
            id=FluidMedium.NATURAL_GAS,
            label="Natural Gas",
            description="Pipeline natural gas (approx liquid-like MVP props)",
            density_kg_m3=40.0,
            kin_visc_m2s=1.5e-5,
            velocity_min_m_s=5.0,
            velocity_max_m_s=20.0,
            typical_standards=["ASME B31.8", "ISO 13623"],
        ),
        FluidInfo(
            id=FluidMedium.HYDROGEN,
            label="Hydrogen",
            description="Gaseous hydrogen transport",
            density_kg_m3=0.09,
            kin_visc_m2s=1.0e-4,
            velocity_min_m_s=5.0,
            velocity_max_m_s=25.0,
            typical_standards=["ASME B31.12", "ASME B31.8"],
        ),
        FluidInfo(
            id=FluidMedium.LNG,
            label="LNG",
            description="Liquefied natural gas",
            density_kg_m3=450.0,
            kin_visc_m2s=1.6e-7,
            velocity_min_m_s=1.0,
            velocity_max_m_s=4.0,
            typical_standards=["ASME B31.3"],
        ),
        FluidInfo(
            id=FluidMedium.LPG,
            label="LPG",
            description="Liquefied petroleum gas",
            density_kg_m3=540.0,
            kin_visc_m2s=2.0e-7,
            velocity_min_m_s=0.8,
            velocity_max_m_s=3.5,
            typical_standards=["ASME B31.4"],
        ),
        FluidInfo(
            id=FluidMedium.STEAM,
            label="Steam",
            description="Saturated / process steam",
            density_kg_m3=0.6,
            kin_visc_m2s=2.0e-5,
            velocity_min_m_s=15.0,
            velocity_max_m_s=40.0,
            typical_standards=["ASME B31.1", "ASME B31.3"],
        ),
        FluidInfo(
            id=FluidMedium.CO2,
            label="CO₂",
            description="Dense-phase / supercritical CO₂ transport",
            density_kg_m3=800.0,
            kin_visc_m2s=1.0e-7,
            velocity_min_m_s=1.0,
            velocity_max_m_s=4.0,
            typical_standards=["ISO 27913", "ASME B31.8"],
        ),
        FluidInfo(
            id=FluidMedium.SLURRY,
            label="Slurry",
            description="Mining / industrial slurry",
            density_kg_m3=1300.0,
            kin_visc_m2s=5.0e-5,
            velocity_min_m_s=1.5,
            velocity_max_m_s=4.0,
            typical_standards=["ASME B31.11"],
        ),
        FluidInfo(
            id=FluidMedium.CHEMICAL,
            label="Chemical / Acid",
            description="Process chemicals and acids",
            density_kg_m3=1100.0,
            kin_visc_m2s=1.5e-6,
            velocity_min_m_s=0.5,
            velocity_max_m_s=2.5,
            typical_standards=["ASME B31.3", "NACE"],
        ),
    ]


def fluid_info(medium: FluidMedium) -> FluidInfo:
    for f in fluid_catalog():
        if f.id == medium:
            return f
    raise KeyError(medium)


def fluid_props_at_temperature(medium: FluidMedium, temperature_k: float) -> dict[str, float]:
    """Simple temperature adjustment of reference properties."""
    info = fluid_info(medium)
    # Mild viscosity correction for liquids; gases left near reference
    t_ref = 293.15
    if medium in (
        FluidMedium.WATER,
        FluidMedium.WASTEWATER,
        FluidMedium.CRUDE_OIL,
        FluidMedium.DIESEL,
        FluidMedium.CHEMICAL,
        FluidMedium.SLURRY,
    ):
        factor = max(0.3, min(3.0, (t_ref / max(temperature_k, 250.0)) ** 1.5))
        nu = info.kin_visc_m2s * factor
    else:
        nu = info.kin_visc_m2s
    return {
        "density_kg_m3": info.density_kg_m3,
        "kin_visc_m2s": nu,
        "velocity_min_m_s": info.velocity_min_m_s,
        "velocity_max_m_s": info.velocity_max_m_s,
    }
