# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Контрольные сечения и профиль на 180-м меридиане."""

import unittest
import numpy as np
from planetx.core import features, solids, works


class TestWorks(unittest.TestCase):
    def test_channel(self):
        v = list(works.DEFAULT)
        v[0], v[4], v[5] = 4.0, 0.0, 0.0
        v[11:14] = 2.5, 0.025, 2.0
        self.assertEqual(works.flow(4, v)[:4], (16.0, 2.0, 8.0, 2.0))
        v[14:16] = 16.0, 1
        self.assertAlmostEqual(works.flow(4, v)[1], 2.0)
        self.assertIsNone(works.flow(1, v))
        v[4:6] = 1.0, 2.0
        v[15] = 0
        q, _, area, *_ = works.flow(4, v)
        self.assertEqual(area, 14.0)
        v[14:16] = q, 1
        self.assertAlmostEqual(works.flow(4, v)[1], 2.0)
        v[12] = 0
        self.assertIsNone(works.flow(4, v))

    def test_spill(self):
        v = list(works.DEFAULT)
        v[16:] = 10.0, 4.0, 1.6
        self.assertEqual(works.spill(12, v), 128.0)
        self.assertIsNone(works.spill(9, v))

    def test_geometry(self):
        for kind in works.TYPES:
            with self.subTest(kind=kind):
                pts = [(0.0, 179.9995), (0.0, -179.9995)]
                if kind == "pit":
                    pts.extend([(0.001, -179.9995), (0.001, 179.9995)])
                s = features.Shape(
                    "polygon" if kind == "pit" else "line",
                    pts,
                    height=10.0,
                    extrude=True,
                    model=works.encode(kind, works.DEFAULT),
                )
                mesh = solids.solid(
                    s, features.geometry(s), lambda lat, lon: lat * 0 + 100
                )
                self.assertEqual(works.read(s.model), (kind, works.DEFAULT))
                self.assertTrue(np.all(np.isfinite(mesh.alts)))
                self.assertEqual(len(mesh.ring), len(mesh.alts))
                self.assertLess(max(mesh.triangles), len(mesh.ring))
                self.assertLess(max(mesh.lines), len(mesh.ring))
                self.assertLess(np.ptp(mesh.ring[:, 1]), 0.002)
                if kind == "channel":
                    self.assertEqual(len(mesh.triangles), 18)
                if kind == "bridge":
                    self.assertEqual(max(mesh.alts), 110)
                    self.assertEqual(min(mesh.alts), 100)

    def test_invalid(self):
        v = list(works.DEFAULT)
        v[0] = float("nan")
        self.assertIsNone(works.read(works.encode("channel", v)))
        for p in (
            [(0, 0), (0, 0)],
            [(0, 0), (0, 1)],
            [(0, 0), (0, 0.001), (0, 0)],
        ):
            with self.assertRaises(ValueError):
                works.layout(p, "bridge", 10.0, works.DEFAULT)
        with self.assertRaises(ValueError):
            works.layout(
                [(0, 0), (0, 0.001), (0.001, 0.001), (0.001, 0)],
                "pit",
                60.0,
                works.DEFAULT,
            )
