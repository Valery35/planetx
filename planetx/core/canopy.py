# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""CHMv2. Файл AWS соответствует квадрату XYZ уровня 10.
Внутри него 64 × 64 блока по 512 пикселей и шесть обзоров.
"""
import numpy as np

if __package__:
    from . import basemap, cog, subsurface, tiling
else:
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


def crown_mesh(key, values, ground, opacity):
    """Поверхность полога над видимым рельефом. Узел представляет
    максимум блока 4 × 4, опрос точки всегда берёт исходный пиксель."""
    if not values.any():
        return None
    z, x, y = key
    n = 1 << z
    count = SIDE // 4
    h = values.reshape(count, 4, count, 4).max(axis=(1, 3))
    h = np.pad(h, ((0, 1), (0, 1)), mode="edge")
    t = np.linspace(0, 1, count + 1)
    lons, lats = np.meshgrid((x + t) * 360 / n - 180,
                            tiling.lat_of_row((y + t) / n))
    base = ground(lats.ravel(), lons.ravel()).reshape(h.shape)
    points = subsurface.ecef(lats.ravel(), lons.ravel(),
                              (base + h).ravel()).reshape(h.shape + (3,))
    colors = RGBA[h]
    colors[:, :, 3] = np.rint(colors[:, :, 3] * float(opacity))
    part = subsurface.grid_surface(points, (h > 0) & np.isfinite(base), colors)
    return subsurface.merge([part], key=key)
