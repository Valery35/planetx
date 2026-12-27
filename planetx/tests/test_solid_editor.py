# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Сетки проектных объектов."""
import unittest

import numpy as np

from planetx.core.features import Shape, geometry
from planetx.core.solids import KINDS, solid


class TestSolids(unittest.TestCase):
    def test_solid_profiles(self):
        points = [(58., 56.), (58., 56.001), (58.0002, 56.001),
                  (58.0002, 56.)]
        for i, name in enumerate(KINDS[1:], 1):
            with self.subTest(name=name):
                kind = "line" if i >= 10 else "polygon"
                if i == 12:
                    kind = "point"
                s = Shape(kind, points[:1] if i == 12 else points,
                          fill=(255, 0, 0, 255), height=9., extrude=True,
                          model=name + "|3|90|3")
                mesh = solid(s, geometry(s), lambda a, b: a * 0 + 100)
                self.assertEqual(len(mesh.ring), len(mesh.alts))
                for indices in (mesh.lines, mesh.triangles, mesh.wall):
                    if len(indices):
                        self.assertLess(max(indices), len(mesh.ring))
                self.assertTrue(np.isfinite(mesh.alts).all())
                if 2 <= i <= 5:
                    self.assertAlmostEqual(max(mesh.alts), 112., places=4)
                if i == 1:
                    self.assertEqual(max(mesh.alts), 109.)

    def test_scenario(self):
        from planetx.core.roofs import Roofs
        from planetx.core.solids import burn_model
        grid = Roofs(58., 56., 80., 1.)
        s = Shape("polygon", [(57.9999, 55.9996), (57.9999, 56.0004),
                              (58.0001, 56.0004), (58.0001, 55.9996)],
                  fill=(255, 0, 0, 255), height=9., extrude=True,
                  model="gabled|3|90|3")
        self.assertEqual(grid.top.max(), 0.)
        burn_model(s, grid)
        self.assertGreater(grid.top.max(), 11.)
        self.assertLessEqual(grid.top.max(), 12.)
        self.assertGreater(len(np.unique(grid.top)), 5)
