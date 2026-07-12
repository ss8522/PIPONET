"""Import pipeline routes from GeoJSON."""

from __future__ import annotations

import json
from typing import Any

from pipeflow_nexus.design.models import RouteWaypoint


def _coords_to_waypoints(coords: list) -> list[RouteWaypoint]:
    points: list[RouteWaypoint] = []
    for c in coords:
        if len(c) < 2:
            continue
        lon, lat = float(c[0]), float(c[1])
        elev = float(c[2]) if len(c) > 2 and c[2] is not None else None
        points.append(RouteWaypoint(lon=lon, lat=lat, elev_m=elev))
    return points


def _extract_from_geometry(geom: dict[str, Any]) -> list[RouteWaypoint]:
    gtype = geom.get("type")
    coords = geom.get("coordinates", [])
    if gtype == "LineString":
        return _coords_to_waypoints(coords)
    if gtype == "MultiLineString":
        points: list[RouteWaypoint] = []
        for line in coords:
            points.extend(_coords_to_waypoints(line))
        return points
    if gtype == "Point":
        return _coords_to_waypoints([coords])
    return []


def import_geojson(data: str | bytes | dict[str, Any]) -> list[RouteWaypoint]:
    if isinstance(data, (str, bytes)):
        payload = json.loads(data)
    else:
        payload = data

    points: list[RouteWaypoint] = []
    ptype = payload.get("type")

    if ptype == "FeatureCollection":
        for feat in payload.get("features", []):
            geom = feat.get("geometry") or {}
            points.extend(_extract_from_geometry(geom))
    elif ptype == "Feature":
        points.extend(_extract_from_geometry(payload.get("geometry") or {}))
    elif ptype in ("LineString", "MultiLineString", "Point"):
        points.extend(_extract_from_geometry(payload))
    else:
        raise ValueError("Unsupported GeoJSON type")

    if len(points) < 2:
        raise ValueError("GeoJSON must contain at least 2 points for a route")
    return points
