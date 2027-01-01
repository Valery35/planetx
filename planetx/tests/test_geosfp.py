# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2027 ООО «Информ++». Лицензия GNU GPL версии 3.
"""GEOS-FP. Проверка календаря GrADS и массива DAP2 без сети."""
from datetime import datetime
import os
import struct
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "core"))
import geosfp as g  # noqa: E402


def vector(values, dtype):
    return struct.pack(">II", values.size, values.size) + \
        values.astype(dtype).tobytes()


def sample(day=739675.0625, west=-180):
    data = np.zeros((721, 1152))
    data[0, 0] = 1e15
    data[-1, 0] = .001
    return (b"Float32 prectot[time = 1][lat = 721][lon = 1152];\nData:\n"
            + vector(data, ">f4") + vector(np.array([day]), ">f8")
            + vector(np.arange(721) * .25 - 90, ">f8")
            + vector(np.arange(1152) * .3125 + west, ">f8"))


class GeosTest(unittest.TestCase):
    stamp = datetime(2026, 2, 27, 1, 30)

    def test_calendar(self):
        meta = (b'time { String grads_min "01:30z27feb2026"; '
                b'String grads_size "2465"; String grads_step "180mn"; }'
                b'duexttau { }')
        times = g.times(meta, "duexttau")
        self.assertEqual(len(times), 240)
        self.assertEqual(times[0], (2464, datetime(2027, 1, 1, 1, 30)))
        self.assertIn("duexttau[2464]", g.url("duexttau", times[0][0]))
        with self.assertRaises(ValueError):
            g.times(meta, "tqv")

    def test_forecast_runs(self):
        names = ("20261231_12", "20270101_00", "20270101_06",
                 "20270101_18", "20270230_00", "20270101_00")
        page = " ".join(g.AER + "." + n + ".das" for n in names)
        self.assertEqual(g.runs(page.encode()), [datetime(2027, 1, 1),
                                                 datetime(2026, 12, 31, 12)])

    def test_forecast(self):
        run = datetime(2027, 1, 1)
        meta = (b'time { String grads_min "22:30z31dec2026"; '
                b'String grads_size "81"; String grads_step "180mn"; }'
                b'duexttau { }')
        dates = g.times(meta, "duexttau", run)
        self.assertEqual(len(dates), 40)
        self.assertEqual(dates[-1], (1, datetime(2027, 1, 1, 1, 30)))
        self.assertEqual(dates[0], (40, datetime(2027, 1, 5, 22, 30)))
        self.assertIn(".20270101_00.dods?duexttau[40]",
                      g.url("duexttau", 40, run))
        self.assertIn("/assim/", g.url("duexttau", 40))
        with self.assertRaises(ValueError):
            g.times(meta.replace(b'"81"', b'"40"'), "duexttau", run)

    def test_forecast_vapour(self):
        run = datetime(2026, 12, 31, 12)
        meta = (b'time { String grads_min "09:30z31dec2026"; '
                b'String grads_size "123"; String grads_step "60mn"; }'
                b'tqv { }')
        dates = g.times(meta, "tqv", run)
        self.assertEqual(dates[-1], (4, datetime(2026, 12, 31, 13, 30)))
        self.assertEqual(dates[0], (121, datetime(2027, 1, 5, 10, 30)))
        self.assertIn("tavg1_2d_slv_Nx.20261231_12", g.catalog("tqv", run))

    def test_animation(self):
        dates = [(i, self.stamp + i * g.STEP) for i in (3, 2, 1, 0)]
        vapor = [(i + 10, t.replace(minute=0, hour=t.hour - 1))
                 for i, t in dates]
        frames = g.sequence({"dust": dates, "tqv": vapor},
                            self.stamp, dates[1][1])
        self.assertEqual([f["dust"][0] for f in frames], [0, 1, 2])
        self.assertEqual(frames[-1]["tqv"], vapor[1])
        self.assertEqual(frames[0]["tqv"][1].hour, 0)
        with self.assertRaises(ValueError):
            g.sequence({"a": dates}, dates[1][1], self.stamp)
        with self.assertRaises(ValueError):
            g.sequence({"a": dates, "b": vapor[2:]},
                       self.stamp, dates[0][1])

    def test_rain(self):
        result = g.decode(sample(), "prectot", self.stamp)
        self.assertAlmostEqual(result[0, 0], 3.6, places=5)
        self.assertTrue(np.isnan(result[-1, 0]))
        self.assertEqual(result.shape, (721, 1152))

    def test_reject(self):
        for data in (sample(day=739676), sample(west=0), sample()[:-1],
                     b"<html>error</html>"):
            with self.assertRaises(ValueError):
                g.decode(data, "prectot", self.stamp)
