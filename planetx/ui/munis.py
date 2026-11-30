# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Муниципальные границы СберИндекса из общего набора PlanetX Lite."""
import gzip
import io
import json
import math
import time

from qgis.PyQt.QtCore import QObject
from qgis.core import (QgsFeature, QgsGeometry, QgsLineSymbol, QgsPointXY,
                       QgsRectangle, QgsSpatialIndex, QgsVectorLayer)

from .. import journal
from ..core.places import Place
from ..core.rows import Row
from ..i18n import tr
from ..net.overlay import fetch_bytes

KEY = "munis"
URL = ("https://raw.githubusercontent.com/Valery35/planetx-terrain/"
       "main/sberindex/munis_arcs.json.gz")
CREDIT = ("SberIndex - CC BY-SA 4.0",
          "https://sberindex.ru/ru/research/"
          "russian_municipal_districts_boundaries")
COLOR = (200, 60, 150)
LIMIT = 256 << 20


def _points(flat):
    return [QgsPointXY(lon, lat) for lat, lon in zip(flat[::2], flat[1::2])]


def _join(parts, arcs):
    ring = []
    for ref in parts:
        arc = arcs[ref if ref >= 0 else ~ref]
        ring.extend((arc if ref >= 0 else arc[::-1])[bool(ring):])
    return ring


def _contains(ring, x, y):
    inside = False
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if (a.y() > y) != (b.y() > y):
            cross = a.x() + (y - a.y()) * (b.x() - a.x()) / (b.y() - a.y())
            if x < cross:
                inside = not inside
    return inside


class MunicipalTool(QObject):
    """Скачивание, границы и карточка муниципального образования."""

    shown_key = None

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.reply = None
        self.closed = False
        self.layer = None
        self.units = []
        self.index = QgsSpatialIndex()
        self.labels = []
        self.label_key = None

    def on(self):
        return self.shown_key == KEY and self.window.planet.earth

    def turn(self, key, on):
        self.shown_key = key if on else None
        if on and self.layer is None and self.reply is None:
            self.reply = fetch_bytes(URL, self._done)
        self.window._update_overlay(keep=True)
        self.view_changed()
        self.window.view.update()
        return True

    def _done(self, data, error):
        self.reply = None
        if self.closed:
            return
        try:
            if data is None or len(data) > 32 << 20:
                raise ValueError(error or "compressed data too large")
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
                raw = stream.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise ValueError("uncompressed data too large")
            self._load(json.loads(raw))
        except (OSError, KeyError, ValueError, TypeError, IndexError) as exc:
            journal.note("munis: {}".format(exc))
            if self.on():
                self.window.set_extra(KEY, False)
                self.window.message = (
                    tr("Границы муниципальных образований не загрузились."),
                    time.monotonic())
                self.window._show_state()
            return
        if self.on():
            self.window._update_overlay(keep=True)
            self.view_changed()
            self.window._show_attribution()
            self.window.view.update()

    def _load(self, data):
        arcs = [_points(flat) for flat in data["arcs"]]
        name = tr("Муниципальные образования России")
        layer = QgsVectorLayer("MultiLineString?crs=EPSG:4326", name, "memory")
        features = []
        for arc in arcs:
            pieces = []
            start = 0
            for i, (a, b) in enumerate(zip(arc, arc[1:])):
                if ((abs(a.x()) >= 179.999 and abs(b.x()) >= 179.999)
                        or abs(a.x() - b.x()) > 180):
                    pieces.append(arc[start:i + 1])
                    start = i + 1
            pieces.append(arc[start:])
            pieces = [piece for piece in pieces if len(piece) > 1]
            if pieces:
                feature = QgsFeature(layer.fields())
                feature.setGeometry(QgsGeometry.fromMultiPolylineXY(pieces))
                features.append(feature)
        layer.dataProvider().addFeatures(features)
        layer.updateExtents()
        layer.renderer().setSymbol(QgsLineSymbol.createSimple({
            "line_color": ",".join(map(str, COLOR)), "line_width": "0.37"}))
        units = []
        index = QgsSpatialIndex()
        for unit in data["units"]:
            rings = [_join(parts, arcs) for parts in unit["parts"]]
            rings = [ring for ring in rings if len(ring) >= 3]
            if not rings:
                continue
            unit_id = len(units)
            units.append((unit, rings))
            for ring in rings:
                box = QgsGeometry.fromPolylineXY(ring).boundingBox()
                index.addFeature(unit_id, box)
        if not units or not features:
            raise ValueError("empty municipal boundaries")
        self.layer, self.units, self.index = layer, units, index

    def view_changed(self):
        window = self.window
        width = window._view_width()
        if not self.on() or not self.units or width > 3_000_000.0:
            if self.labels:
                self.labels = []
                self.label_key = None
                window._set_geo_marks()
            return
        pose = window.view.navigator.pose
        width /= 111_320.0
        key = (round(pose.lat * 8), round(pose.lon * 8), round(width * 8))
        if key == self.label_key:
            return
        self.label_key = key
        nearest = []
        lon_scale = math.cos(math.radians(pose.lat))
        for i, (unit, _) in enumerate(self.units):
            lat, lon = unit["lat"], unit["lon"]
            dlon = (lon - pose.lon + 180) % 360 - 180
            distance = (lat - pose.lat) ** 2 + (dlon * lon_scale) ** 2
            if distance <= width ** 2:
                nearest.append((distance, i, unit))
        self.labels = [Place(-1_600_000 - i, unit["name"], "grid", 1,
                             unit["lat"], unit["lon"])
                       for _, i, unit in sorted(nearest)[:150]]
        window._set_geo_marks()

    def marks(self):
        return self.labels

    def overlay_layers(self):
        if not self.on() or self.layer is None:
            return []
        self.layer.setOpacity(self.window._layer_opacity(KEY))
        return [self.layer]

    def qgis_layers(self):
        return {KEY: [self.layer] if self.layer is not None else []}

    def export_parts(self, key, title):
        return [(KEY, self.layer, title)] if self.layer is not None else []

    def credits(self):
        return [CREDIT] if self.on() and self.layer is not None else []

    def identify(self, lat, lon, tolerance=0.0):
        from .identify import Group
        if not self.on():
            return []
        bbox = QgsRectangle(lon, lat, lon, lat)
        ids = sorted(set(self.index.intersects(bbox)))
        for i in ids:
            unit, rings = self.units[i]
            if sum(_contains(ring, lon, lat) for ring in rings) % 2:
                fields = ((tr("Тип"), "kind"), (tr("ОКТМО"), "oktmo"),
                          (tr("Регион"), "region"), (tr("Центр"), "center"))
                values = [(label, str(unit[field])) for label, field in fields
                          if unit.get(field)]
                values.append((tr("Источник"), CREDIT[1]))
                return [(Group(tr("Муниципальные образования России")),
                         [(unit["name"], values, None)])]
        return []

    def credit(self):
        return None

    def close(self):
        self.closed = True
        if self.reply is not None:
            self.reply.abort()


ROWS = (
    Row(KEY, "map", lambda: (tr("Муниципальные образования России"), tr(
        "Границы муниципальных районов, муниципальных и городских округов "
        "России на 1 января 2025 года по справочнику СберИндекса. "
        "Щелчок показывает вид образования, ОКТМО, регион и центр.")),
        MunicipalTool, source="SberIndex", colors=(COLOR,),
        words=("муниципалитеты", "границы", "октмо", "municipalities"),
        qgis_layer=True, after="overture"),
)
