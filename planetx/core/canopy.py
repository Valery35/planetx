# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""CHMv2. Файл AWS соответствует квадрату XYZ уровня 10.
Внутри него 64 × 64 блока по 512 пикселей и шесть обзоров.
"""
from typing import NamedTuple

import numpy as np

try:
    from . import basemap, cog, subsurface, tiling
except ImportError:
    if __package__:
        raise
    import basemap
    import cog
    import subsurface
    import tiling

ROOT = ("https://dataforgood-fb-data.s3.amazonaws.com/forests/v2/global/"
        "dinov3_global_chm_v2_ml3/chm/")
SOURCE = "CHMv2 · WRI / Meta · CC BY 4.0"
TERMS = "https://registry.opendata.aws/dataforgood-fb-forestsv2/"
MIN_LEVEL = 12
MAX_LEVEL = 16
SIDE = 512
STOPS = ((0, (243, 239, 227)), (2, (215, 232, 168)), (5, (145, 204, 123)),
         (10, (61, 164, 108)), (15, (3, 118, 104)), (20, (9, 80, 101)),
         (30, (37, 54, 93)), (50, (52, 29, 72)))


def location(key):
    """Адрес файла, индекс обзора, столбец и строка внутри обзора."""
    z, x, y = key
    if not 10 <= z <= MAX_LEVEL or not (0 <= x < 2**z and 0 <= y < 2**z):
        raise ValueError(key)
    n = 1 << (z - 10)
    quad = basemap.quadkey(10, x // n, y // n)
    return ROOT + quad + ".tif", MAX_LEVEL - z, x % n, y % n


def read(archive, level, col, row):
    """Отсутствующий блок не подменяем нулём."""
    if archive.epsg != 3857 or level >= len(archive.images):
        raise cog.CogError("CHMv2 projection or overview")
    image = archive.images[level]
    width = SIDE << (6 - level)
    if ((image.width, image.height, image.tile_w, image.tile_h) !=
            (width, width, SIDE, SIDE) or image.dtype != np.uint8
            or image.samples != 1):
        raise cog.CogError("CHMv2 grid")
    return archive.tile(level, col, row)


def palette():
    heights, colors = zip(*STOPS)
    channels = [np.interp(np.arange(256), heights, c) for c in zip(*colors)]
    table = np.full((256, 4), 255, np.uint8)
    table[:, :3] = np.rint(np.column_stack(channels)).astype(np.uint8)
    # Шейдер наложения ждёт цвет с предварительным умножением на альфу.
    table[0] = 0
    return table


RGBA = palette()


def cover(lat, lon, radius):
    """Блоки исходной сетки в рамке круга, с переносом у 180°."""
    dy = radius / 110000
    if abs(lat) + dy >= 85.0511:
        return set()
    dx = dy / np.cos(np.radians(abs(lat) + dy))
    n = 1 << MAX_LEVEL
    x0 = int(np.floor((lon - dx + 180) * n / 360))
    x1 = int(np.floor((lon + dx + 180) * n / 360))
    y0 = tiling.lonlat_to_tile(lat + dy, lon, MAX_LEVEL)[1]
    y1 = tiling.lonlat_to_tile(lat - dy, lon, MAX_LEVEL)[1]
    if (x1 - x0 + 1) * (y1 - y0 + 1) > 100:
        return set()
    return {(MAX_LEVEL, x % n, y) for x in range(x0, x1 + 1)
            for y in range(y0, y1 + 1)}


def sample(blocks, lats, lons):
    """Только исходная сетка. Пропущенный блок не означает пустырь."""
    n = 1 << MAX_LEVEL
    x = ((lons + 180) % 360) * n / 360
    y = (1 - np.arcsinh(np.tan(np.radians(lats))) / np.pi) * n / 2
    ix, iy = x.astype(int), y.astype(int)
    cols = ((x - ix) * SIDE).astype(int)
    rows = ((y - iy) * SIDE).astype(int)
    result = np.full(x.shape, np.nan)
    for (_, i, j), values in blocks.items():
        mask = (ix == i) & (iy == j)
        result[mask] = values[rows[mask], cols[mask]]
    if not np.isfinite(result).all():
        raise ValueError("CHMv2")
    return result


def maxima(values):
    count = SIDE // 4
    return values.reshape(count, 4, count, 4).max(axis=(1, 3))


def corners(key, blocks):
    """Соседние блоки используют одни и те же четыре высоты на стыке."""
    z, x, y = key
    n = 1 << z
    a = np.pad(blocks[key], 1).astype(float)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if not (dx or dy):
                continue
            other = blocks.get((z, (x + dx) % n, y + dy))
            if other is None:
                continue
            row = slice(1, -1) if not dy else (0 if dy < 0 else -1)
            col = slice(1, -1) if not dx else (0 if dx < 0 else -1)
            a[row, col] = other[{-1: -1, 0: slice(None), 1: 0}[dy],
                                {-1: -1, 0: slice(None), 1: 0}[dx]]
    return (a[:-1, :-1] + a[:-1, 1:] + a[1:, :-1] + a[1:, 1:]) / 4


def crown_mesh(key, values, ground, opacity, blocks=None):
    """Общая сетка без растяжения последнего ряда и дыр на кромках."""
    z, x, y = key
    n = 1 << z
    if blocks is None:
        blocks = {key: maxima(values)}
    h = corners(key, blocks)
    if not h.any():
        return None
    t = np.linspace(0, 1, len(h))
    lons, lats = np.meshgrid((x + t) * 360 / n - 180,
                             tiling.lat_of_row((y + t) / n))
    base = ground(lats.ravel(), lons.ravel()).reshape(h.shape)
    points = subsurface.ecef(lats.ravel(), lons.ravel(),
                             (base + np.maximum(h, 0.1)).ravel())
    colors = RGBA[np.maximum(1, np.rint(h).astype(int))]
    colors[:, :, 3] = np.rint(255 * opacity * np.minimum(1, h))
    part = subsurface.grid_surface(points.reshape(h.shape + (3,)),
                                   np.isfinite(base), colors)
    if part is None:
        return None
    keep = h.ravel()[part.indices].max(axis=1) > 0
    if not keep.any():
        return None
    return subsurface.merge([part._replace(indices=part.indices[keep])],
                             key=key)


class TreeSite(NamedTuple):
    lat: float
    lon: float
    reach: float = 150
    width: float = 0
    length: float = 0
    low: float = 2
    cone: bool = False
    scale: float = 1
    ring: tuple = ()


def trees(key, values, ground, site):
    """Условные стволы и кроны у максимумов ячеек на участке."""
    z, x, y = key
    lat, lon = site.lat, site.lon
    n = 1 << z
    size = 8
    count = SIDE // size
    cells = values.reshape(count, size, count, size).transpose(0, 2, 1, 3)
    cells = cells.reshape(count, count, -1)
    h = cells.max(axis=2)
    j, i = np.where(h >= 3)
    peak = cells[j, i].argmax(axis=1)
    u = (i * size + peak % size + 0.5) / SIDE
    v = (j * size + peak // size + 0.5) / SIDE
    xs = (x + u) * 360 / n - 180
    ys = tiling.lat_of_row((y + v) / n)
    scale = np.cos(np.radians(lat))
    dx = ((xs - lon + 180) % 360 - 180) * scale
    if site.ring:
        ok = subsurface.inside(ys, xs, site.ring)
    elif site.width:
        ok = ((np.abs(dx) * 111320 <= site.width / 2) &
              (np.abs(ys - lat) * 111320 <= site.length / 2))
    else:
        ok = np.hypot(dx, ys - lat) * 111320 <= site.reach
    ok &= h[j, i] > site.low
    if not ok.any():
        return None
    ys, xs, height = ys[ok], xs[ok], h[j, i][ok].astype(float)
    base = ground(ys, xs)
    width = np.minimum(height * 0.22, 3.5 * 611.5 * scale / count / 8)
    width *= site.scale
    angle = np.linspace(0, 2 * np.pi, 9)
    parts = []
    crown = ([0, 1, 0], [0, 0.06, 1]) if site.cone else (
        [0, 0.8, 1, 0.7, 0], [0, 0.18, 0.48, 0.84, 1])
    for radii, levels, trunk in (
            ([0.09, 0.06], [0, 0.38], True), (*crown, False)):
        r = width[:, None, None] * np.array(radii)[None, :, None]
        dy = r * np.sin(angle) / 111320
        dx = r * np.cos(angle) / (111320 * scale)
        alt = (base[:, None] + site.low +
               (height[:, None] - site.low) * np.array(levels))
        if trunk:
            alt[:, 0] = base
        pos = subsurface.ecef(
            (ys[:, None, None] + dy).ravel(),
            (xs[:, None, None] + dx).ravel(),
            np.broadcast_to(alt[:, :, None], dx.shape).ravel())
        grid = pos.reshape(-1, len(angle), 3)
        color = np.repeat(RGBA[height.astype(int)], len(levels) * 9, 0)
        if trunk:
            color[:] = (101, 76, 46, 255)
        part = subsurface.grid_surface(grid, np.isfinite(grid[:, :, 0]),
                                       color)
        if part is not None:
            span = len(levels) * 9
            idx = part.indices
            same = idx.min(axis=1) // span == idx.max(axis=1) // span
            parts.append(part._replace(indices=idx[same]))
    return subsurface.merge(parts, key=key)
