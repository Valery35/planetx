# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Run with QGIS Python, xvfb-run and a fresh profile. Optional source:
WRANGEL_GPKG=/path/to/4Valeriy.gpkg. Set WRANGEL_FRAME to the PNG path
to require an OpenGL framebuffer in addition to the mouse/geometry checks.
"""
import os
import sys
import tempfile
from pathlib import Path

import numpy as np
from qgis.core import (QgsCoordinateReferenceSystem, QgsCoordinateTransform,
                       QgsFeature, QgsFillSymbol, QgsGeometry, QgsPointXY,
                       QgsProject, QgsVectorLayer, QgsMapRendererParallelJob)
from qgis.PyQt.QtCore import QPoint, Qt
from qgis.PyQt.QtGui import QColor
from qgis.PyQt.QtTest import QTest
from qgis.testing import start_app
from qgis.testing.mocked import get_iface
import qgis.utils

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def source():
    path = os.environ.get("WRANGEL_GPKG")
    if path:
        uri = path + "|layername=wrangel_polyg"
        return QgsVectorLayer(uri, "island", "ogr")
    layer = QgsVectorLayer("Polygon?crs=epsg:3411", "control", "memory")
    feature = QgsFeature()
    feature.setGeometry(QgsGeometry.fromPolygonXY([[QgsPointXY(x, y)
        for x, y in [(-1670000, 1390000), (-1450000, 1230000),
                     (-1220000, 1460000), (-1400000, 1600000),
                     (-1670000, 1390000)]]]))
    assert layer.dataProvider().addFeatures([feature])[0]
    layer.updateExtents()
    return layer


def check_tiles(layer):
    from planetx.net.overlay import LayerOverlay
    project = QgsProject.instance()
    project.addMapLayer(layer)
    layer.renderer().setSymbol(QgsFillSymbol.createSimple(
        {"color": "255,0,0,255", "outline_style": "no"}))
    original = next(layer.getFeatures()).geometry()
    overlay = LayerOverlay([layer])
    mercator = QgsCoordinateReferenceSystem("EPSG:3857")
    transform = QgsCoordinateTransform(mercator, layer.crs(), project)
    wrong = 0
    count = 0
    for x in (0, 31):
        for y in range(5, 9):
            settings = overlay._settings((5, x, y))
            extent = settings.extent()
            job = QgsMapRendererParallelJob(settings)
            job.start()
            job.waitForFinished()
            assert not job.errors()
            image = job.renderedImage()
            for row in range(3, 256, 8):
                for col in range(3, 256, 8):
                    point = transform.transform(
                        extent.xMinimum() + extent.width() * (col + .5) / 256,
                        extent.yMaximum() - extent.height() * (row + .5) / 256)
                    filled = image.pixelColor(col, row).alpha() > 127
                    wrong += filled != original.contains(point)
                    count += 1
    print(f"Tile sample mismatches: {wrong}/{count}", flush=True)
    # Pixel coverage at an antialiased edge can differ from its centre.
    assert wrong <= 4
    assert next(layer.getFeatures()).geometry().asWkb() == original.asWkb()


def check_arctic_overlays():
    from qgis.core import QgsLineSymbol
    from qgis.PyQt.QtCore import QEventLoop, QTimer
    from planetx.net.overlay import LayerOverlay

    project = QgsProject.instance()
    geo = QgsCoordinateReferenceSystem("EPSG:4326")
    polar = QgsVectorLayer("LineString?crs=epsg:3411", "lines", "memory")
    transform = QgsCoordinateTransform(geo, polar.crs(), project)
    feature = QgsFeature()
    feature.setGeometry(QgsGeometry.fromPolylineXY([
        transform.transform(QgsPointXY(lon, 71)) for lon in (179, -179)]))
    assert polar.dataProvider().addFeatures([feature])[0]
    polar.updateExtents()
    project.addMapLayer(polar)
    polar.renderer().setSymbol(QgsLineSymbol.createSimple({
        "line_color": "red", "line_width": "2", "line_width_unit": "Pixel"}))

    def render(overlay, key):
        job = overlay._job(key)
        loop = QEventLoop()
        job.finished.connect(loop.quit)
        timer = QTimer()
        timer.setSingleShot(True)
        timer.timeout.connect(loop.quit)
        timer.start(30000)
        job.start()
        loop.exec()
        assert timer.isActive() and not job.errors()
        return job.renderedImage()

    overlay = LayerOverlay([polar])
    world = render(overlay, (0, 0, 0))
    assert any(world.pixelColor(0, y).alpha() for y in range(256))
    assert any(world.pixelColor(255, y).alpha() for y in range(256))
    assert not any(world.pixelColor(128, y).alpha() for y in range(256))
    for x, near, far in [(0, 1, 200), (31, 254, 55)]:
        tile = render(overlay, (5, x, 6))
        assert any(tile.pixelColor(near, y).alpha() for y in range(256))
        assert not any(tile.pixelColor(far, y).alpha() for y in range(256))

    ice = QgsVectorLayer("Polygon?crs=epsg:4326", "ice", "memory")
    east = 180.0000000001
    shape = QgsGeometry.fromWkt(
        f"POLYGON ((170 69,{east} 69,{east} 72,170 72,170 69),"
        "(174 70,174 71,176 71,176 70,174 70))")
    feature.setGeometry(shape)
    assert ice.dataProvider().addFeatures([feature])[0]
    ice.updateExtents()
    project.addMapLayer(ice)
    ice.renderer().setSymbol(QgsFillSymbol.createSimple({
        "color": "255,0,0,255", "outline_style": "no"}))
    overlay = LayerOverlay([ice])
    to_geo = QgsCoordinateTransform(overlay.crs, geo, project)
    for x in (0, 31):
        key = (5, x, 6)
        image = render(overlay, key)
        extent = overlay._settings(key).extent()
        for row in range(7, 256, 16):
            for col in range(7, 256, 16):
                point = to_geo.transform(
                    extent.xMinimum() + extent.width() * (col + .5) / 256,
                    extent.yMaximum() - extent.height() * (row + .5) / 256)
                filled = image.pixelColor(col, row).alpha() > 127
                assert filled == shape.contains(point)
    project.removeMapLayers([ice.id(), polar.id()])


def check_clicks():
    from planetx.core.ellipsoid import geodetic_to_ecef
    from planetx.core.features import geometry
    from planetx.core.navigation import Pose
    from planetx.ui.myplaces import MyPlaces
    from planetx.ui.window import GlobeWindow

    w = GlobeWindow(qgis.utils.iface.mainWindow())
    w.resize(1060, 800)
    w.show()
    v = w.view
    v.navigator.stop()
    v.navigator.set_pose(Pose(71.3, 180., 1150000., 0., 0.))
    v._fit_camera()
    w._open_place("polygon")
    w.place_dialog.color.setColor(QColor(255, 0, 255))
    ring = [(70, 176), (70, -176), (72.6, -176), (72.6, 176)]
    pixels = []
    for lat, lon in ring:
        xyz = geodetic_to_ecef(np.array([lat]), np.array([lon]), np.zeros(1))
        x, y = v.camera.project(xyz)[0][0] / v.devicePixelRatioF()
        pixels.append(QPoint(round(x), round(y)))
    for p in pixels + [pixels[0]]:
        QTest.mouseClick(v, Qt.LeftButton, Qt.NoModifier, p)
    assert w.drawer.finished and len(w.drawer.points) == len(ring)
    for (lat, lon), (a, b) in zip(w.drawer.points, ring):
        assert abs(lat - a) < .05 and abs(lon - b) < .15
    w.place_dialog.name.setText("Wrangel 180 test")
    QTest.mouseClick(w.place_dialog.save, Qt.LeftButton)
    w.place_dialog.close()
    store = MyPlaces(w.myplaces.path)
    store.load()
    shape = next(p.shape for p in store.places
                 if p.shape.name == "Wrangel 180 test")
    mesh = geometry(shape)
    assert shape.kind == "polygon" and len(mesh.triangles) == 6
    assert np.all(np.abs(mesh.ring[:, 1]) > 175)
    print("Qt clicks, ring closure, saved vertices:", shape.points, flush=True)
    path = os.environ.get("WRANGEL_FRAME")
    if path:
        # A neutral offline basemap enables the normal globe render loop.
        from planetx.render.view import START_KEYS
        tile = np.full((16, 16, 4), (90, 90, 90, 255), dtype=np.uint8)
        for key in START_KEYS:
            v.add_image(key, tile)
        image = v.grabFramebuffer()
        assert v.isValid() and not image.isNull() and not v.error
        assert image.save(path)
        # Compare with the same frame and camera after hiding the polygon.
        place = next(p for p in w.myplaces.places
                     if p.shape.name == shape.name)
        w.myplaces.set_visible(place.key, False)
        background = v.grabFramebuffer()
        a = np.array([p.x() for p in pixels])
        b = np.array([p.y() for p in pixels])
        inside = [(int(a.mean() + u), int(b.mean() + t))
                  for u in (-8, 0, 8) for t in (-8, 0, 8)]
        def magenta(img, x, y):
            c = img.pixelColor(x, y)
            return c.red() + c.blue() - 2 * c.green()
        diffs = [magenta(image, x, y) - magenta(background, x, y)
                 for x, y in inside]
        print("OpenGL", v.gl_info, "interior colour differences", diffs,
              flush=True)
        assert min(diffs) > 10


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as profile:
        os.environ["XDG_DATA_HOME"] = profile
        app = start_app()
        qgis.utils.iface = get_iface()
        check_tiles(source())
        check_arctic_overlays()
        check_clicks()
        # Qt network and render workers belong to the standalone test process.
        sys.stdout.flush()
        os._exit(0)
