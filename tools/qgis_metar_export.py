# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Regression check for the GeoPackage export in a real QGIS runtime."""
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase

from qgis.core import Qgis, QgsProject, QgsVectorLayer
from qgis.testing import start_app

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main():
    app = start_app()
    from planetx.ui.globe.state import StateMixin
    from planetx.ui.metar import KEY, StationTool, station_layer

    # Fixed station positions on either side of the date line, plus controls.
    stations = [("PASY", 174.11, 52.71), ("PADK", -176.65, 51.88),
                ("EGLL", -0.46, 51.48), ("EHAM", 4.76, 52.31),
                ("NFNA", 178.56, -18.04)]
    records = [(lon, lat, [code, "2026-12-10T12:00:00Z", 5.0, 3.0,
                            "270", 4.0, None, None, "METAR " + code])
               for code, lon, lat in stations]
    tool = SimpleNamespace(layer=station_layer(records))
    tool.export_parts = lambda key, title: StationTool.export_parts(
        tool, key, title)
    window = SimpleNamespace(row_tool=lambda key: tool)
    checks = TestCase()
    cases = [("ordinary", (-2, 50, 6, 54), ["EGLL", "EHAM"]),
             ("wrapped", (170, 50, -170, 54), ["PADK", "PASY"]),
             ("empty", (170, 0, -170, 1), [])]
    print("QGIS", Qgis.QGIS_VERSION)
    with tempfile.TemporaryDirectory() as directory:
        for label, box, expected in cases:
            path = str(Path(directory) / (label + ".gpkg"))
            count = StateMixin._export_qgis(window, KEY, "METAR", path, box)
            saved = QgsVectorLayer(path + "|layername=" + KEY, KEY, "ogr")
            checks.assertTrue(saved.isValid())
            rows = sorted((f["station"], f["metar"]) for f in
                          saved.getFeatures())
            print(label, "reported:", count, "codes:", [r[0] for r in rows])
            del saved
            QgsProject.instance().removeAllMapLayers()
            checks.assertEqual(count, len(expected))
            expected_rows = [(code, "METAR " + code) for code in expected]
            checks.assertEqual(rows, expected_rows)


if __name__ == "__main__":
    main()
