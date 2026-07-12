"""Import pipeline routes from DXF (LINE / LWPOLYLINE)."""

from __future__ import annotations

import io
from typing import BinaryIO

from pipeflow_nexus.design.models import RouteWaypoint


def import_dxf(data: str | bytes | BinaryIO) -> list[RouteWaypoint]:
    try:
        import ezdxf
    except ImportError as exc:
        raise ImportError("Install ezdxf: pip install ezdxf") from exc

    if isinstance(data, str):
        stream = io.StringIO(data)
        doc = ezdxf.read(stream)
    elif isinstance(data, bytes):
        stream = io.BytesIO(data)
        doc = ezdxf.read(stream)
    else:
        doc = ezdxf.read(data)

    msp = doc.modelspace()
    points: list[RouteWaypoint] = []

    for entity in msp:
        etype = entity.dxftype()
        if etype == "LWPOLYLINE":
            for x, y, *_rest in entity.get_points("xy"):
                points.append(RouteWaypoint(lon=float(x), lat=float(y)))
        elif etype == "POLYLINE":
            for v in entity.vertices:
                loc = v.dxf.location
                points.append(RouteWaypoint(lon=float(loc.x), lat=float(loc.y)))
        elif etype == "LINE":
            s, e = entity.dxf.start, entity.dxf.end
            if not points:
                points.append(RouteWaypoint(lon=float(s.x), lat=float(s.y)))
            points.append(RouteWaypoint(lon=float(e.x), lat=float(e.y)))

    if len(points) < 2:
        raise ValueError("DXF must contain LINE/LWPOLYLINE with at least 2 points")
    return points
