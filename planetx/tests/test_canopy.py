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
    def test_tree_site(self):
        site = canopy.TreeSite(56.845, 60.614)
        self.assertEqual(site.reach, 150)
        data = np.full((512, 512), 10, np.uint8)
        key = (16, 43802, 20129)
        points = []

        def ground(y, x):
            points.append((y, x))
            return np.zeros_like(y)

        self.assertIsNotNone(canopy.trees(key, data, ground, site))
        y, x = points[-1]
        scale = np.cos(np.radians(site.lat))
        self.assertLessEqual(np.hypot(y - site.lat,
                                      (x - site.lon) * scale).max() * 111320,
                             150)
        rect = site._replace(width=60, length=100, low=6, cone=True)
        self.assertIsNotNone(canopy.trees(key, data, ground, rect))
        y, x = points[-1]
        self.assertLessEqual(abs(y - site.lat).max() * 111320, 50)
        self.assertLessEqual(abs(x - site.lon).max() * scale * 111320, 30)
        high = rect._replace(low=10)
        self.assertIsNone(canopy.trees(key, data, ground, high))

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
        self.assertGreater(len(mesh.indices), 6)
        self.assertEqual(mesh.vertices["color"][:, 3].max(), 128)
        self.assertEqual(values[0, 0], 10)

    def test_seam(self):
        left = (16, 65535, 101)
        right = (16, 0, 101)
        blocks = {left: np.full((128, 128), 10),
                  right: np.full((128, 128), 20)}
        np.testing.assert_equal(canopy.corners(left, blocks)[1:-1, -1],
                                canopy.corners(right, blocks)[1:-1, 0])
        self.assertEqual(canopy.corners(left, blocks)[50, -1], 15)

    def test_radio(self):
        import viewshed
        land = np.zeros((8, 6))
        trees = land.copy()
        trees[:, 2] = 15
        args = (land, land, 10, 2, 2, 1e9, 5800)
        clear = viewshed.radio_classes(*args)
        low = viewshed.radio_classes(*args, trees, 0)
        high = viewshed.radio_classes(*args, trees, 6)
        np.testing.assert_equal(high, clear)
        self.assertTrue((low[:, 2:] == 3).all())
        self.assertTrue((low[:, :2] == 1).all())

    def test_area(self):
        keys = canopy.cover(0, 180, 150)
        self.assertEqual({k[1] for k in keys}, {0, 65535})
        self.assertFalse(canopy.cover(56, 60, 100000))
        with self.assertRaises(ValueError):
            canopy.sample({}, np.array([56]), np.array([60]))

    def test_sun_gap(self):
        import insolation as ins

        h = np.zeros((ins.GRID, ins.GRID))
        n = ins.layout(100)[2]
        lit = np.ones((n, n), bool)

        def strip(y, x):
            return np.where((y > 0) & (y < 0.0002), 15., 0.)

        def model(low):
            return ins.CrownShade(0., 0., 100., h, h, strip, low, 6378137.)

        low, high = model(0), model(6)
        center = (n // 2, n // 2)
        self.assertTrue(low.shade((0, 1, 0.1), lit)[center])
        self.assertFalse(high.shade((0, 1, 0.1), lit)[center])
        self.assertTrue(high.shade((0, 0, 1), lit)[center])
        self.assertFalse(low.shade((0, 1, -1), lit).any())
        self.assertFalse(model(20).shade((0, 0, 1), lit).any())
        self.assertFalse(low.shade((0, 1, 1), ~lit).any())

    def test_optical_gap(self):
        import viewshed

        def flat(y, x):
            return np.zeros_like(y)

        def strip(y, x):
            return np.where((y > 0.0004) & (y < 0.0006), 15., 0.)

        def optical(low):
            return viewshed.compute(0., 0., 120., 2., flat, 2., 2.,
                                    canopy=strip, clearance=low)

        low, high = optical(0), optical(6)
        self.assertIsNone(low.radio)
        self.assertTrue(low.crowns[0, -1])
        self.assertFalse(low.crowns[0, 0])
        self.assertFalse(high.crowns.any())
        self.assertLess(low.clear_share, high.clear_share)
        self.assertEqual(low.share, high.share)
