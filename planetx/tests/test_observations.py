# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Observations near the dateline and source metadata."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "core"))

import observations as obs  # noqa: E402


class TestObservations(unittest.TestCase):
    def test_dateline(self):
        for lon in (-179.999, 179.999):
            urls = obs.urls('gbif', 56, lon, 1000)
            self.assertEqual(len(urls), 2)
            for url in urls:
                west, east = map(float, url.split('decimalLongitude=')[1]
                                 .split(','))
                self.assertTrue(-180 <= west < east <= 180)
        self.assertFalse(obs.urls('gbif', 0, 0, 50000))

    def test_credit_and_bad_coordinates(self):
        item = {'decimalLatitude': 56, 'decimalLongitude': 60,
                'key': 42, 'license': 'CC0', 'recordedBy': 'A',
                'media': [{'identifier': 'https://example.org/a.jpg',
                           'license': 'CC BY', 'creator': 'B'}]}
        bad = dict(item, decimalLatitude=100)
        data = json.dumps({'results': [item, bad]})
        [(x, y, a)] = obs.parse('gbif', data)
        self.assertEqual((x, y, a['gbif_id']), (60, 56, '42'))
        self.assertEqual((a['observer'], a['license']), ('A', 'CC0'))
        self.assertEqual((a['photo_by'], a['photo_lic']), ('B', 'CC BY'))

    def test_tides(self):
        a = dict(station='8518750')
        obs.tide_values(json.dumps({
            'metadata': {'id': '8518750'},
            'data': [{'t': '2026-12-20 15:30', 'v': '0.284'}]}), a)
        self.assertEqual(a['m_mllw'], '0.284')
        obs.tide_values(json.dumps({'predictions': [
            {'t': '2026-12-20 16:03', 'type': 'L', 'v': '0.06'}]}), a)
        self.assertIn('L 0.06', a['hilo_utc_m'])

    def test_storm(self):
        r = {'geometry': {'coordinates': [-71, 20]},
             'properties': {'STORMNAME': 'Example', 'MAXWIND': 55}}
        [(x, y, a)] = obs.parse('cyclones', json.dumps({'features': [r]}))
        self.assertEqual((x, y, a['wind_kt']), (-71, 20, '55'))
        self.assertEqual(obs.parse('cyclones', '{"features":[]}'), [])
