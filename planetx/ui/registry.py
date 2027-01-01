# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Строки каталога, описанные своими файлами (core/rows.py).

Новая строка - запись ROWS в своём файле ui/<строка>.py и одна строка
здесь. Каталог (ui/nasamaps.py), строка «Поиск» (ui/commands.py) и окно
глобуса (ui/globe) обходят реестр.
"""
from ..core.rows import Registry
from . import geosfp, observations
from . import (aef, buildings, cables, cadastre, canopy, clouds, currents,
               cutaway, deposits, faults, fieldmap, fires, geoid, geomap, grid,
               infra, magnetic, metar, miningareas, munis, paleo, plants,
               platemotion, plates,
               quakes, satellites, sky, sun, surface, temperature, tilemaps,
               tileoverlays, transport, valuemaps, volcanoes, wiki)

ROWS = Registry().add(
    *sky.ROWS,
    *sun.ROWS,
    *satellites.ROWS,
    *cutaway.ROWS,
    *paleo.ROWS,
    *geoid.ROWS,
    *currents.ROWS,
    *clouds.ROWS,
    *metar.ROWS,
    *geosfp.ROWS,
    *observations.ROWS,
    *fieldmap.ROWS,
    *canopy.ROWS,
    *aef.ROWS,
    *tilemaps.ROWS,
    *valuemaps.ROWS,
    *geomap.ROWS,
    *infra.ROWS,
    *tileoverlays.ROWS,
    *cables.ROWS,
    *miningareas.ROWS,
    # Порядок строк с overlay_top - порядок слоёв наложения сверху вниз.
    *faults.ROWS,
    *plates.ROWS,
    *platemotion.ROWS,
    *volcanoes.ROWS,
    *magnetic.ROWS,
    *quakes.ROWS,
    *fires.ROWS,
    *temperature.ROWS,
    *transport.ROWS,
    *plants.ROWS,
    *deposits.ROWS,
    *wiki.ROWS,
    *grid.ROWS,
    *buildings.ROWS,
    *munis.ROWS,
    *surface.ROWS,
    *cadastre.ROWS,
)
