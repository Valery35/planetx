# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Check GBIF legends in QGIS without a network or visible windows."""
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from qgis.PyQt.QtWidgets import QWidget
from qgis.testing import start_app

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main():
    app = start_app()
    from planetx.ui.legend import LegendPanel
    from planetx.ui.registry import ROWS

    window = QWidget()
    window.planet = SimpleNamespace(earth=True)
    window.view = QWidget(window)
    window.legend_panel = LegendPanel(window.view)
    window._update_overlay = Mock()
    window._update_timebar = Mock()
    window.extras = {}
    tools = {}

    def toggle(key, on):
        if key not in tools:
            tools[key] = ROWS.get(key).tool(window)
            tools[key].refresh = Mock()
        window.extras[key] = on
        assert tools[key].turn(key, on)
        app.processEvents()

    window.set_extra = toggle
    toggle("gbif_density", True)
    scale = tools["gbif_density"].density_legend
    assert not scale.isHidden() and len(scale.rows()) == 6
    toggle("birds", True)
    toggle("gulls", True)
    points = window.gbif_points_legend
    assert [r[2] for r in points.rows()] == ["dot", "line"]
    for earth in (False, True):
        window.planet.earth = earth
        for tool in tools.values():
            tool.sync_legend()
        assert scale.isHidden() == points.isHidden() == (not earth)
    scale.closer()
    assert scale.isHidden() and not points.isHidden()
    toggle("birds", False)
    assert len(points.rows()) == 1
    toggle("gulls", False)
    assert points.isHidden()
    print("GBIF legends OK")


if __name__ == "__main__":
    main()
