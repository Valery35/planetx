# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Инженерные объекты. Порядок полей px_model v1 общий с PlanetX Lite."""

import math
import numpy as np
from .features import Geometry, triangulate

TYPES = ("bridge", "dam", "pit", "placer", "channel")
DEFAULT = (
    12.0,
    9.0,
    1.0,
    30.0,
    1.0,
    1.0,
    3,
    3.0,
    0.0,
    0.0,
    1,
    0.0,
    0.0,
    0.0,
    0.0,
    0,
    0.0,
    0.0,
    0.0,
)
MAXIMUM = (
    5000,
    5000,
    100,
    5000,
    20,
    20,
    100,
    1000,
    5000,
    100000,
    1,
    1000,
    1,
    5000,
    1e9,
    1,
    20000,
    5000,
    100,
)
MINIMUM = (0.1, 0, 0.01, 0, 0, 0, 1) + (0,) * 12


def read(text):
    parts = (text or "").split("|")
    if len(parts) != 21 or parts[0] not in TYPES or parts[1] != "v1":
        return None
    try:
        values = list(map(float, parts[2:]))
    except ValueError:
        return None
    if not all(
        lo <= v <= hi for lo, v, hi in zip(MINIMUM, values, MAXIMUM)
    ):
        return None
    for i in (6, 10, 15):
        if not values[i].is_integer():
            return None
        values[i] = int(values[i])
    return parts[0], tuple(values)


def encode(kind, values):
    return "|".join([kind, "v1"] + [str(v) for v in values])


def flow(bank, values):
    """Равномерное течение в СИ. Уклон задан в промилле."""
    b, left, right = values[0], values[4], values[5]
    slope, n, d, q, inverse = values[11:16]
    if min(bank, slope, n, b) <= 0:
        return None

    def at(y):
        area = y * (b + y * (left + right) / 2)
        wet = b + y * (math.hypot(1, left) + math.hypot(1, right))
        speed = (area / wet) ** (2 / 3) * math.sqrt(slope / 1000) / n
        top = b + y * (left + right)
        return (
            area * speed,
            y,
            area,
            speed,
            speed / math.sqrt(9.80665 * area / top),
            bank - y,
        )

    if inverse:
        if not 0 < q <= at(bank)[0]:
            return None
        low, d = 0.0, bank
        for _ in range(64):
            mid = (low + d) / 2
            if at(mid)[0] < q:
                low = mid
            else:
                d = mid
    return at(d) if 0 < d <= bank else None


def spill(length, values):
    width, head, c = values[16:19]
    if c > 0 and 0 < width <= length and head >= 0:
        return c * width * head**1.5
    return None


def frame(points):
    lat, lon = points[0]
    sy = 111320.0
    sx = sy * max(1e-6, math.cos(math.radians(lat)))
    ll = np.asarray(points, dtype=float)
    xy = np.column_stack(
        (((ll[:, 1] - lon + 180) % 360 - 180) * sx, (lat - ll[:, 0]) * sy)
    )
    return xy, lat, lon, sx, sy


def simple(p):
    """Отбрасываем самопересечения и касания несмежных сторон."""
    q = np.roll(p, -1, axis=0)
    if np.any(np.linalg.norm(q - p, axis=1) < 1e-7):
        return False
    lo, hi = np.minimum(p, q), np.maximum(p, q)
    i, j = np.triu_indices(len(p), 2)
    mask = (
        (j - i < len(p) - 1)
        & (lo[i] <= hi[j]).all(axis=1)
        & (lo[j] <= hi[i]).all(axis=1)
    )
    i, j = i[mask], j[mask]

    def crosses(a, b):
        x, y = (q[a] - p[a]).T
        return (x * (q[b, 1] - p[a, 1]) - y * (q[b, 0] - p[a, 0])) * (
            x * (p[b, 1] - p[a, 1]) - y * (p[b, 0] - p[a, 0])
        ) <= 0

    return not np.any(crosses(i, j) & crosses(j, i))


def layout(points, kind, height, values):
    pit = kind == "pit"
    if (
        not (3 if pit else 2) <= len(points) <= 256
        or not 0 <= height <= 5000
    ):
        raise ValueError
    xy, lat, lon, sx, sy = frame(points)
    if (
        not np.isfinite(xy).all()
        or np.linalg.norm(xy, axis=1).max() > 20000
    ):
        raise ValueError
    edges = np.diff(np.vstack((xy, xy[0])) if pit else xy, axis=0)
    sizes = np.linalg.norm(edges, axis=1)
    if sizes.min() < 0.01:
        raise ValueError
    stations = np.r_[0.0, np.cumsum(sizes)]
    sides = np.column_stack((-edges[:, 1], edges[:, 0])) / sizes[:, None]
    a = np.roll(sides, 1, axis=0) if pit else np.vstack((sides[0], sides))
    b = sides if pit else np.vstack((sides, sides[-1]))
    den = 1 + np.sum(a * b, axis=1)
    if den.min() < 0.08:
        raise ValueError
    normal = (a + b) / den[:, None]
    width, end, _, span, left, right, count, berm = values[:8]

    def parallel(d):
        v = xy + normal * d
        delta = np.diff(np.vstack((v, v[0])) if pit else v, axis=0)
        if np.any(np.sum(edges * delta, axis=1) <= 0):
            raise ValueError
        return v

    if kind != "bridge" and (height <= 0 or kind == "placer" and end <= 0):
        raise ValueError
    if pit:
        sign = np.sign(
            np.sum(xy[:, 0] * edges[:, 1] - xy[:, 1] * edges[:, 0])
        )
        if not sign or not simple(xy):
            raise ValueError
        floor = parallel(sign * (height * left + berm * (count - 1)))
        if not simple(floor):
            raise ValueError
        normal *= sign
    else:
        if kind == "bridge" and span and stations[-1] / span > 501:
            raise ValueError
        extra = height if kind in ("dam", "channel") else 0.0
        outline = np.vstack(
            (
                parallel(-width / 2 - left * extra),
                parallel(width / 2 + right * extra)[::-1],
            )
        )
        if not simple(outline):
            raise ValueError
    return xy, normal, stations, lat, lon, sx, sy


def mesh(shape, terrain, kind, v):
    from .solids import strips

    h = shape.height
    if shape.holes or shape.kind != (
        "polygon" if kind == "pit" else "line"
    ):
        raise ValueError
    xy, normal, stations, lat, lon, sx, sy = layout(
        shape.points, kind, h, v
    )
    (
        width,
        end,
        slab,
        span,
        left,
        right,
        count,
        berm,
        cover,
        _,
        raised,
        slope,
    ) = v[:12]
    length = stations[-1]
    w = width / 2

    def ground(pts):
        if terrain is None:
            return np.zeros(len(pts))
        z = np.asarray(
            terrain(
                lat - pts[:, 1] / sy,
                (lon + pts[:, 0] / sx + 180) % 360 - 180,
            )
        )
        if z.shape != (len(pts),) or not np.isfinite(z).all():
            raise ValueError
        return z

    g = ground(xy)
    rows = []
    if kind == "pit":
        top = g.max() + h + 1 if raised else g[0]

        def ring(d, z):
            p = xy + normal * d
            rows.append(np.column_stack((p, np.full(len(p), top - z))))

        ring(0, 0)
        for i in range(1, count + 1):
            z = h * i / count
            inset = z * left + (i - 1) * berm
            ring(inset, z)
            if i < count and berm:
                ring(inset + berm, z)
        n = len(xy)
        bottom = triangulate(rows[-1][:, :2])
        if len(bottom) != 3 * (n - 2):
            raise ValueError
        geo = strips(rows, lat, lon, sx, sy, False)
        ids = np.arange(len(geo.ring), dtype=np.uint32).reshape(-1, n)
        lines = np.stack((ids, np.roll(ids, -1, axis=1)), axis=-1).ravel()
        return geo._replace(
            lines=lines,
            triangles=np.r_[
                geo.triangles, bottom + (len(rows) - 1) * n
            ].astype(np.uint32),
        )

    def deck(t):
        return (g[0] + h) * (1 - t) + (g[-1] + end) * t

    for at, side, station, base in zip(xy, normal, stations, g):
        t = station / length
        if kind == "dam":
            z = g.max() + h
            profile = [
                (-w, z),
                (w, z),
                (w + right * (z - base), base),
                (-w - left * (z - base), base),
            ]
        elif kind == "channel":
            z = g[0] - h - station * slope / 1000
            if raised:
                z += h + 1 + length * slope / 1000
            profile = [
                (-w - left * h, z + h),
                (-w, z),
                (w, z),
                (w + right * h, z + h),
            ]
        else:
            z, depth = deck(t), slab
            if kind == "placer":
                z = (
                    base
                    - cover
                    + (max(h, end) + cover + 1 if raised else 0)
                )
                depth = h * (1 - t) + end * t
            profile = [(-w, z), (w, z), (w, z - depth), (-w, z - depth)]
        rows.append(
            np.array([(*list(at + side * x), y) for x, y in profile])
        )
    geo = strips(rows, lat, lon, sx, sy, kind != "channel")
    if kind == "channel":
        # Между бровками оставляем русло открытым.
        geo = geo._replace(
            triangles=geo.triangles.reshape(-1, 4, 6)[:, :3].ravel()
        )
    ids = np.arange(4, len(geo.ring), dtype=np.uint32)
    geo = geo._replace(
        lines=np.r_[geo.lines, np.column_stack((ids - 4, ids)).ravel()]
    )
    if kind != "bridge" or not span:
        return geo
    dist = np.linspace(0, length, math.ceil(length / span) + 1)[1:-1]
    centres = np.column_stack(
        [np.interp(dist, stations, col) for col in xy.T]
    )
    angle = np.arange(12) * math.pi / 6
    circle = np.column_stack((np.cos(angle), np.sin(angle))) * min(
        2.0, w / 4
    )
    parts = [geo]
    for centre, base, z in zip(
        centres, ground(centres), deck(dist / length) - slab
    ):
        if z > base:
            parts.append(
                strips(
                    [
                        np.column_stack((centre + circle, np.full(12, y)))
                        for y in (base, z)
                    ],
                    lat,
                    lon,
                    sx,
                    sy,
                    True,
                )
            )
    offsets = np.cumsum([0] + [len(part.ring) for part in parts[:-1]])

    def indices(key):
        return np.concatenate(
            [
                getattr(part, key) + int(start)
                for part, start in zip(parts, offsets)
            ]
        ).astype(np.uint32)

    return Geometry(
        np.vstack([part.ring for part in parts]),
        indices("lines"),
        indices("triangles"),
        geo.wall,
        False,
        np.concatenate([part.alts for part in parts]),
    )
