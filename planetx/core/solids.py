# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Проектные объекты. Высота отсчитывается от первой точки."""
import math

import numpy as np

from . import buildings, works
from .features import Geometry

KINDS = ("", "flat", "gabled", "hipped", "skillion", "mansard",
         "pyramid", "cone", "sphere", "slope", "wall", "pipe", "mast")


def decode(text):
    """Формат px_model: тип, высота профиля, азимут, число этажей."""
    try:
        kind, rise, az, floors = text.split("|")
        rise, az, floors = float(rise), float(az), int(floors)
        if (kind in KINDS and 0.01 <= rise <= 10000 and
                0 <= az <= 360 and 1 <= floors <= 300):
            return kind, rise, az, floors
    except (ValueError, AttributeError):
        return "", 3., 90., 1
    return "", 3., 90., 1


def solid(shape, geo, terrain):
    """Локальная сетка в метрах, X на восток, Y на юг."""
    section = works.read(shape.model)
    if section and shape.extrude and geo.alts is None:
        try:
            return works.mesh(shape, terrain, *section)
        except ValueError:
            return geo
    kind, rise, az, _ = decode(shape.model)
    if not kind or geo.alts is not None or not shape.extrude:
        return geo
    lat, lon = shape.points[0]
    sy = 111320.
    sx = sy * max(1e-6, math.cos(math.radians(lat)))
    a = math.radians(az)
    axis = np.array([math.sin(a), -math.cos(a)])
    points = np.asarray(shape.points)
    xy = np.column_stack((((points[:, 1] - lon + 180) % 360 - 180) * sx,
                          (lat - points[:, 0]) * sy))
    ground = np.zeros(len(geo.ring)) if terrain is None else np.asarray(
        terrain(geo.ring[:, 0], geo.ring[:, 1]))
    z = ground[0] + shape.height
    ring = np.vstack((geo.ring, geo.ring))
    top = np.full(len(ground), z, dtype=float)
    lines, faces, walls = geo.lines, geo.triangles, geo.wall
    if kind == "wall":
        top = ground + shape.height
    elif kind == "slope":
        top += rise / 100 * (
            ((geo.ring[:, 1] - lon + 180) % 360 - 180) * sx * axis[0]
            + (lat - geo.ring[:, 0]) * sy * axis[1])
    elif kind in ("pipe", "mast"):
        return tube(xy, ground[0], shape.height, rise, kind == "mast",
                    lat, lon, sx, sy, geo)
    elif (kind != "flat" and len(xy) >= 3 and not shape.holes
          and len(xy) <= 256):
        if kind in ("cone", "pyramid", "sphere"):
            return radial(xy, ground[0], shape.height, kind, lat, lon,
                          sx, sy)
        profile = buildings.roof_attrs({"roof_shape": kind})
        roof = buildings.roof_surface(
            xy, profile.shape, (axis[1], -axis[0]), rise)
        if roof is not None:
            v, frac, tri = roof
            faces = tri + len(ring)
            ring = np.vstack((ring, np.column_stack(
                (lat - v[:, 1] / sy, lon + v[:, 0] / sx))))
            ground = np.r_[ground, z + frac * rise]
    return Geometry(ring, lines, faces, walls, False, np.r_[top, ground])


def strips(rows, lat, lon, sx, sy, caps):
    """Соединить поперечные сечения замкнутыми поясами."""
    n = len(rows[0])
    pts = np.vstack(rows)
    faces, lines = [], []
    last = len(pts) - n
    for i in range(len(pts)):
        j = i + 1 if (i + 1) % n else i + 1 - n
        if i < last:
            faces.extend((i, j, j + n, i, j + n, i + n))
        if i < n or i >= last:
            lines.extend((i, j))
    if caps:
        for i in range(1, n - 1):
            faces.extend((0, i, i + 1, last, last + i, last + i + 1))
    ll = np.column_stack((lat - pts[:, 1] / sy, lon + pts[:, 0] / sx))
    return Geometry(ll, np.array(lines, np.uint32),
                    np.array(faces, np.uint32), np.array([], np.uint32),
                    False, pts[:, 2])


def radial(xy, base, height, kind, lat, lon, sx, sy):
    center = xy.mean(axis=0)
    rows = []
    levels = 16 if kind == "sphere" else 1
    for i in range(levels + 1):
        a = math.pi * i / levels
        r = math.sin(a) if levels > 1 else 1 - i
        z = base + height * (1 - math.cos(a)) / 2
        rows.append(np.column_stack((center + (xy - center) * r,
                                     np.full(len(xy), z))))
    return strips(rows, lat, lon, sx, sy, levels == 1)


def tube(xy, base, height, radius, mast, lat, lon, sx, sy, geo):
    angles = np.arange(16) * math.pi / 8
    u, v = radius * np.cos(angles), radius * np.sin(angles)
    rows = []
    if mast:
        for z in (base, base + height):
            rows.append(np.column_stack((u, v, np.full(len(u), z))))
    elif len(xy) >= 2:
        for p, d in zip(xy, np.gradient(xy, axis=0)):
            length = np.linalg.norm(d)
            if length < 1e-6:
                return geo
            rows.append(np.column_stack((p[0] - u * d[1] / length,
                                         p[1] + u * d[0] / length,
                                         base + height + v)))
    return strips(rows, lat, lon, sx, sy, True) if rows else geo


def burn_model(shape, grid):
    """Треугольники модели в растр высот препятствий над землёй."""
    section = works.read(shape.model)
    if section and section[0] in ("placer", "pit", "channel"):
        return
    from .features import geometry
    geo = geometry(shape)
    if geo is None:
        return
    mesh = solid(shape, geo, None)
    if mesh.alts is None:
        return
    if decode(shape.model)[0] == "wall":
        for a, b in zip(shape.points, shape.points[1:]):
            grid.burn_wall(a, b, shape.height)
    elif len(mesh.triangles):
        ids = mesh.triangles.reshape(-1, 3)
        grid.burn_triangles(mesh.ring[ids, 0], mesh.ring[ids, 1],
                            mesh.alts[ids])
