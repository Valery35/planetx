# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Примеры в местной сетке на линии перемены дат."""
import unittest
from planetx.core import examples, works


class TestExamples(unittest.TestCase):
    def test_examples(self):
        names = list(map(str, range(10)))
        for i, size in enumerate((6, 2, 2, 2, 1, 1, 1, 1, 1, 1)):
            for n in range(1, 17):
                tree = examples.make(70, 180, names, i, n, 90)
                self.assertEqual(len(tree.children), size)
                for place in tree.children:
                    self.assertTrue(all(179.99 < abs(x) <= 180 and
                                        abs(y - 70) < .003
                                        for y, x in place.points))
                    kind, v = works.read(dict(place.data)["px_model"])
                    works.layout(place.points, kind, place.height, v)
        with self.assertRaises(ValueError):
            examples.make(90, 0, names, 1, 1, 0)
