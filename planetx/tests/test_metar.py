# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
import gzip
import unittest

from planetx.core.metar import observations


class TestMetar(unittest.TestCase):
    def test_latest_valid_station_reports(self):
        csv = ("station_id,observation_time,latitude,longitude,temp_c,"
               "wind_speed_kt,corrected\n"
               "AAAA,2026-01-01T10:00Z,70,180,0,0,TRUE\n"
               "AAAA,2026-01-01T10:00Z,70,180,2,12,\n"
               "AAAA,2026-01-01T09:00Z,70,180,5,12,\n"
               "BBBB,2026-01-01T10:00Z,0,-180,,10,\n"
               "CCCC,2026-01-01T10:00Z,NaN,0,3,7,\n").encode()
        reports = observations(gzip.compress(csv))
        self.assertEqual(observations(csv), reports)
        self.assertEqual(len(reports), 2)
        self.assertEqual(reports[0][:2], (180, 70))
        self.assertEqual(reports[0][2][2:6], [0, None, None, 0])
        self.assertIsNone(reports[1][2][2])
        self.assertAlmostEqual(reports[1][2][5], 5.14)
