"""Elevation sampling along a route (Open-Meteo)."""

from __future__ import annotations

import logging

import httpx

from pipeflow_nexus.design.models import ElevationProfile, RouteWaypoint
from pipeflow_nexus.gis.geometry import densify_waypoints, haversine_m, path_length_m

logger = logging.getLogger(__name__)

OPEN_METEO_URL = "https://api.open-meteo.com/v1/elevation"


def _fallback_elevation(lon: float, lat: float) -> float:
    """Deterministic synthetic elevation when API unavailable (demo/offline)."""
    return 50.0 + 80.0 * abs(math_sin(lat * 0.15)) + 20.0 * abs(math_sin(lon * 0.2))


def math_sin(x: float) -> float:
    import math

    return math.sin(x)


def fetch_elevations(waypoints: list[RouteWaypoint], timeout: float = 15.0) -> list[float]:
    if not waypoints:
        return []

    lats = ",".join(f"{w.lat:.6f}" for w in waypoints)
    lons = ",".join(f"{w.lon:.6f}" for w in waypoints)
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(OPEN_METEO_URL, params={"latitude": lats, "longitude": lons})
            resp.raise_for_status()
            data = resp.json()
            elevs = data.get("elevation") or []
            if len(elevs) == len(waypoints):
                return [float(e) if e is not None else _fallback_elevation(w.lon, w.lat)
                        for e, w in zip(elevs, waypoints)]
    except Exception as exc:
        logger.warning("Elevation API failed (%s); using synthetic elevations", exc)

    return [_fallback_elevation(w.lon, w.lat) for w in waypoints]


def build_elevation_profile(
    waypoints: list[RouteWaypoint],
    spacing_m: float = 1000.0,
    use_api: bool = True,
) -> ElevationProfile:
    if len(waypoints) < 2:
        raise ValueError("Need at least 2 waypoints for elevation profile")

    dense = densify_waypoints(waypoints, spacing_m=spacing_m)
    if use_api:
        elevs = fetch_elevations(dense)
    else:
        elevs = [_fallback_elevation(w.lon, w.lat) for w in dense]

    points = [
        RouteWaypoint(lon=w.lon, lat=w.lat, elev_m=e, label=w.label)
        for w, e in zip(dense, elevs)
    ]

    elev_vals = [p.elev_m or 0.0 for p in points]
    rise = fall = 0.0
    max_slope = 0.0
    for a, b in zip(points[:-1], points[1:]):
        ea, eb = a.elev_m or 0.0, b.elev_m or 0.0
        dh = eb - ea
        if dh > 0:
            rise += dh
        else:
            fall += -dh
        dist = haversine_m(a.lon, a.lat, b.lon, b.lat)
        if dist > 0:
            max_slope = max(max_slope, abs(dh) / dist * 100.0)

    return ElevationProfile(
        points=points,
        total_length_m=path_length_m(points),
        min_elev_m=min(elev_vals),
        max_elev_m=max(elev_vals),
        rise_m=rise,
        fall_m=fall,
        max_slope_pct=max_slope,
    )
