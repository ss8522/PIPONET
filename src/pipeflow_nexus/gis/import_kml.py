"""Import pipeline routes from KML (lightweight XML parser)."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from pipeflow_nexus.design.models import RouteWaypoint

_NS = {
    "kml": "http://www.opengis.net/kml/2.2",
    "gx": "http://www.google.com/kml/ext/2.2",
}


def _parse_coord_text(text: str) -> list[RouteWaypoint]:
    points: list[RouteWaypoint] = []
    for token in text.replace("\n", " ").split():
        parts = token.split(",")
        if len(parts) < 2:
            continue
        lon = float(parts[0])
        lat = float(parts[1])
        elev = float(parts[2]) if len(parts) > 2 and parts[2] else None
        points.append(RouteWaypoint(lon=lon, lat=lat, elev_m=elev))
    return points


def import_kml(data: str | bytes) -> list[RouteWaypoint]:
    if isinstance(data, bytes):
        data = data.decode("utf-8", errors="ignore")

    root = ET.fromstring(data)
    # Handle default namespace
    tags = [
        ".//{http://www.opengis.net/kml/2.2}LineString/{http://www.opengis.net/kml/2.2}coordinates",
        ".//{http://www.opengis.net/kml/2.2}coordinates",
        ".//LineString/coordinates",
        ".//coordinates",
    ]
    points: list[RouteWaypoint] = []
    for xpath in tags:
        for node in root.findall(xpath):
            if node.text:
                points.extend(_parse_coord_text(node.text))
        if len(points) >= 2:
            break

    if len(points) < 2:
        raise ValueError("KML must contain a LineString with at least 2 coordinates")
    return points
