# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Привязка в окрестности курсора, допуск в метрах."""
import math

from qgis.core import (QgsCoordinateReferenceSystem, QgsFeatureRequest,
                       QgsProject, QgsRectangle, QgsVectorLayer, QgsWkbTypes)


def targets(window, dialog, point, sx, sy, radius):
    for p in window.myplaces.places:
        if (p.visible and p.body == window.planet.key and not p.tour
                and window._time_ok(p) and p.key not in window._region_hidden
                and p.key != getattr(getattr(dialog, "place", None),
                                     "key", None)):
            yield p.shape.points, p.kind == "polygon"
            for hole in p.shape.holes or ():
                yield hole, True
    if not window.planet.earth:
        return
    lat, lon = point
    box = QgsRectangle(lon - radius / sx, lat - radius / sy,
                       lon + radius / sx, lat + radius / sy)
    project = QgsProject.instance()
    for key in window._applied_layers or ():
        layer = project.mapLayer(key)
        if not isinstance(layer, QgsVectorLayer):
            continue
        req = QgsFeatureRequest()
        req.setDestinationCrs(QgsCoordinateReferenceSystem("EPSG:4326"),
                              project.transformContext())
        req.setFilterRect(box).setNoAttributes().setLimit(256)
        for feature in layer.getFeatures(req):
            geom = feature.geometry()
            if geom.isEmpty():
                continue
            for part in geom.asGeometryCollection() if geom.isMultipart() \
                    else [geom]:
                name = QgsWkbTypes.displayString(part.wkbType())
                poly = part.asPolygon() if name.startswith("Polygon") else None
                if poly:
                    for ring in poly:
                        yield [(p.y(), p.x()) for p in ring], True
                else:
                    yield [(p.y(), p.x()) for p in part.vertices()], False


def snap(window, dialog, point):
    if not hasattr(dialog, "precision"):
        return point
    radius = dialog.precision.snap.value()
    if not radius:
        return point
    sy = 111320.
    sx = sy * max(1e-6, math.cos(math.radians(point[0])))
    rings = targets(window, dialog, point, sx, sy, radius)
    return nearest(point, rings, sx, sy, radius)


def nearest(point, rings, sx, sy, radius):
    lat, lon = point
    best = (3, radius, point)
    nearby = []

    def offer(rank, x, y, original=None):
        nonlocal best
        d = math.hypot(x, y)
        if d <= radius and (rank, d) < best[:2]:
            best = (rank, d, original or (
                lat + y / sy, (lon + x / sx + 180) % 360 - 180))

    for points, closed in rings:
        if not len(points):
            continue
        prev = None
        for i in range(len(points) + int(closed)):
            p = points[i % len(points)]
            x = ((p[1] - lon + 180) % 360 - 180) * sx
            y = (p[0] - lat) * sy
            offer(0, x, y, tuple(p))
            last, prev = prev, (x, y)
            if last is None or best[0] == 0:
                continue
            a, b = last
            u, v = x - a, y - b
            if abs(u) > sx * 180 or u == v == 0:
                continue
            t = -(a * u + b * v) / (u * u + v * v)
            if not 0 <= t <= 1 or math.hypot(a + u*t, b + v*t) > radius:
                continue
            offer(2, a + u*t, b + v*t)
            for c, d, e, f in nearby:
                det = u*f - v*e
                if abs(det) < 1e-10:
                    continue
                t = ((c-a)*f - (d-b)*e) / det
                w = ((c-a)*v - (d-b)*u) / det
                if 0 <= t <= 1 and 0 <= w <= 1:
                    offer(1, a + u*t, b + v*t)
            if len(nearby) < 64:
                nearby.append((a, b, u, v))
    return best[2]


def building_at(layer, lat, lon):
    """Отобрать по чётности колец и собрать только нужный дом."""
    import numpy as np
    for key in layer.wanted:
        fp = layer.footprints.get(key)
        if not hasattr(fp, "latlon") or not len(fp.latlon):
            continue
        coords = np.asarray(fp.latlon)
        y, x = coords.T
        nxt = np.asarray(fp.next)
        if not (x.min() <= lon <= x.max() and y.min() <= lat <= y.max()):
            continue
        with np.errstate(divide="ignore", invalid="ignore"):
            cross = (y > lat) != (y[nxt] > lat)
            hit = cross & (x + (x[nxt]-x)*(lat-y)/(y[nxt]-y) > lon)
        owner = np.asarray(fp.owner)
        ids = np.flatnonzero(np.bincount(owner[hit].astype(int)) % 2)
        if not len(ids):
            continue
        index = max(ids, key=lambda i: fp.height[i])
        rest = set(np.flatnonzero(owner == index))
        rings = []
        while rest:
            i = min(rest)
            ring = []
            while i in rest:
                rest.remove(i)
                ring.append(tuple(coords[i]))
                i = int(nxt[i])
            if len(ring) >= 3:
                rings.append(ring)
        if rings:
            return (rings[0], tuple(tuple(h) for h in rings[1:]),
                    float(fp.height[index]))
    return None
