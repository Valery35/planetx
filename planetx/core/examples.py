# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Готовые эскизы в локальной сетке редактора PlanetX Lite."""
import json
import math
import os

from .kml import KFolder, KPlace

COLORS = ((255, 237, 221), (255, 222, 102), (218, 157, 81),
          (220, 199, 170), (255, 202, 37), (85, 216, 252))


def make(lat, lon, names, index, variant, angle):
    if not (-85 <= lat <= 85 and -180 <= lon <= 180):
        raise ValueError("Coordinates")
    if not 0 <= index < 10 or not 1 <= variant <= 16:
        raise ValueError("Variant")
    root = os.path.dirname(os.path.dirname(__file__))
    with open(os.path.join(root, "data", "examples.json"),
              encoding="utf-8") as file:
        catalog = json.load(file)
    if index == 0:
        variant = 1
    title = f"{names[index]} · {variant} · {angle}°"
    folder = KFolder(title)
    s, c = math.sin(math.radians(angle)), math.cos(math.radians(angle))
    scale = 111320 * math.cos(math.radians(lat))
    for i, height, model, xy in catalog[index][variant - 1]:
        points = [(lat + (y * c - x * s) / 111320,
                   (lon + (x * c + y * s) / scale + 180) % 360 - 180)
                  for x, y in xy]
        color = COLORS[i] + (255,)
        place = KPlace(names[i + 4], "polygon" if i == 2 else "line",
                       points, height=height, mode="relativeToGround",
                       extrude=True, color=color, fill=color, width=2,
                       data=[("px_model", model)])
        folder.children.append(place)
    return folder
