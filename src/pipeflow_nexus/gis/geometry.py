"""Geodetic helpers for pipeline routes."""

from __future__ import annotations

import math

from pipeflow_nexus.design.models import RouteWaypoint

EARTH_RADIUS_M = 6_371_000.0


def haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    rlat1, rlat2 = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(rlat1) * math.cos(rlat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(a)))


def path_length_m(waypoints: list[RouteWaypoint]) -> float:
    if len(waypoints) < 2:
        return 0.0
    total = 0.0
    for a, b in zip(waypoints[:-1], waypoints[1:]):
        total += haversine_m(a.lon, a.lat, b.lon, b.lat)
    return total


def densify_waypoints(
    waypoints: list[RouteWaypoint],
    spacing_m: float = 500.0,
) -> list[RouteWaypoint]:
    """Insert intermediate points so consecutive spacing is ~spacing_m."""
    if len(waypoints) < 2:
        return list(waypoints)

    out: list[RouteWaypoint] = [waypoints[0]]
    for a, b in zip(waypoints[:-1], waypoints[1:]):
        dist = haversine_m(a.lon, a.lat, b.lon, b.lat)
        if dist <= spacing_m:
            out.append(b)
            continue
        n = max(1, int(math.ceil(dist / spacing_m)))
        for i in range(1, n + 1):
            t = i / n
            out.append(
                RouteWaypoint(
                    lon=a.lon + (b.lon - a.lon) * t,
                    lat=a.lat + (b.lat - a.lat) * t,
                    elev_m=None,
                )
            )
    return out


def cumulative_distances_m(waypoints: list[RouteWaypoint]) -> list[float]:
    dists = [0.0]
    for a, b in zip(waypoints[:-1], waypoints[1:]):
        dists.append(dists[-1] + haversine_m(a.lon, a.lat, b.lon, b.lat))
    return dists
