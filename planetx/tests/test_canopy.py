# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Размещение CHMv2 в XYZ, цветовая шкала и поверхность."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core"))
import canopy  # noqa: E402


class TestCanopy(unittest.TestCase):
    def test_ekaterinburg(self):
        for z in range(12, 17):
            x, y = canopy.tiling.lonlat_to_tile(56.845, 60.614, z)
            url, level, col, row = canopy.location((z, x, y))
            self.assertTrue(url.endswith("/1210323120.tif"))
            self.assertEqual((level, col, row),
                             (16 - z, 26 >> (16 - z), 33 >> (16 - z)))

    def test_dateline(self):
        west = canopy.location((16, 0, 32768))
        east = canopy.location((16, 65535, 32768))
        self.assertNotEqual(west[0], east[0])
        self.assertEqual((west[2], east[2]), (0, 63))
        with self.assertRaises(ValueError):
            canopy.location((16, 65536, 32768))

    def test_missing_block(self):
        image = SimpleNamespace(width=32768, height=32768, tile_w=512,
                                tile_h=512, dtype=np.uint8, samples=1)
        file = SimpleNamespace(epsg=3857, images=[image],
                               tile=lambda *a: None)
        self.assertIsNone(canopy.read(file, 0, 1, 2))
        file.epsg = 4326
        with self.assertRaises(canopy.cog.CogError):
            canopy.read(file, 0, 1, 2)

    def test_colors(self):
        self.assertEqual(tuple(canopy.RGBA[0]), (0, 0, 0, 0))
        self.assertEqual(tuple(canopy.RGBA[10]), (61, 164, 108, 255))

    def test_crowns(self):
        key = (16, 43802, 20129)
        values = np.zeros((512, 512), np.uint8)

        def ground(lat, lon):
            return np.full_like(lat, 230.0)

        self.assertIsNone(canopy.crown_mesh(key, values, ground, 1))
        values[0:8, 0:8] = 10
        mesh = canopy.crown_mesh(key, values, ground, 0.5)
        self.assertEqual(len(mesh.indices), 6)
        self.assertEqual(mesh.vertices["color"][0, 3], 128)
        self.assertEqual(values[0, 0], 10)
