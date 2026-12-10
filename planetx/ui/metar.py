# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Наблюдения METAR/SPECI в каталоге погоды и на глобусе."""
import csv
import math
import time
import zlib

from qgis.PyQt.QtCore import QObject, QTimer
from qgis.core import (QgsFeature, QgsGeometry, QgsMarkerSymbol, QgsPointXY,
                       QgsVectorLayer)

from .. import journal
from ..core import metar
from ..core.rows import Row
from ..i18n import tr
from ..net.overlay import fetch_bytes

KEY = "metar_stations"


def station_layer(records):
    uri = ("Point?crs=EPSG:4326&index=yes&field=station:string"
           "&field=obs_utc:string&field=temp_c:double&field=dew_c:double"
           "&field=wind_dir:string&field=wind_ms:double"
           "&field=gust_ms:double&field=slp_hpa:double&field=metar:string")
    layer = QgsVectorLayer(uri, tr("Метеостанции"), "memory")
    features = []
    for lon, lat, attributes in records:
        feature = QgsFeature(layer.fields())
        feature.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(lon, lat)))
        feature.setAttributes(attributes)
        features.append(feature)
    ok, _ = layer.dataProvider().addFeatures(features)
    if not ok:
        raise ValueError("cannot create METAR features")
    layer.updateExtents()
    layer.renderer().setSymbol(QgsMarkerSymbol.createSimple({
        "name": "circle", "color": "25,175,215", "outline_color": "15,45,60",
        "size": "5", "size_unit": "Pixel"}))
    return layer


class StationTool(QObject):
    shown_key = None
    overlay_top = True

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.layer = None
        self.records = []
        self.reply = None
        self.generation = 0
        self.enabled = False
        self.timer = QTimer(self)
        self.timer.setInterval(10 * 60 * 1000)
        self.timer.timeout.connect(self.refresh)

    def turn(self, key, on):
        self.close()
        if on:
            self.enabled = True
            self.refresh()
            self.timer.start()
        self.window._update_overlay(keep=on)
        return True

    def refresh(self):
        if self.reply is None and self.enabled and self.window.planet.earth:
            generation = self.generation

            def done(data, error):
                if generation == self.generation:
                    self.arrived(data, error)

            self.reply = fetch_bytes(metar.URL, done, fresh=True)

    def arrived(self, data, error):
        if not self.enabled:
            return
        self.reply = None
        try:
            if data is None:
                raise ValueError(error)
            records = metar.observations(data)
            layer = station_layer(records)
        except (ValueError, OSError, EOFError, KeyError,
                csv.Error, zlib.error) as exc:
            journal.note("METAR: {}".format(exc))
            self.window.message = (tr("Не удалось обновить метеостанции."),
                                   time.monotonic())
            self.window._show_state()
            return
        self.records, self.layer = records, layer
        self.window._update_overlay(keep=True)
        self.window._show_attribution()

    def overlay_layers(self):
        if self.enabled and self.window.planet.earth and self.layer:
            self.layer.setOpacity(self.window._layer_opacity(KEY))
            return [self.layer]
        return []

    def qgis_layers(self):
        return {KEY: [self.layer] if self.layer else []}

    def export_parts(self, key, title):
        return [(KEY, self.layer, title)] if self.layer else []

    def identify(self, lat, lon, tolerance=0.0):
        from .identify import Group
        if not self.enabled or not self.window.planet.earth:
            return []
        scale = math.cos(math.radians(lat))
        closest = None
        for x, y, attrs in self.records:
            dx = ((x - lon + 180) % 360 - 180) * scale
            dist = math.hypot(dx, y - lat) * 111320
            if dist <= tolerance and (closest is None or dist < closest[0]):
                closest = dist, attrs
        if closest is None:
            return []
        station, *values = closest[1]
        labels = ("UTC", "T (°C)", "Td (°C)", tr("Ветер (°)"),
                  tr("Ветер (м/с)"), tr("Порывы (м/с)"),
                  tr("Давление на уровне моря (гПа)"), "METAR/SPECI")
        fields = [(label, str(value)) for label, value in zip(labels, values)
                  if value is not None and value != ""]
        return [(Group(tr("Метеостанции")), [(station, fields, None)])]

    def credits(self):
        return [metar.CREDIT] if self.overlay_layers() else []

    def credit(self):
        return None

    def close(self):
        self.enabled = False
        self.generation += 1
        self.timer.stop()
        if self.reply is not None:
            reply, self.reply = self.reply, None
            reply.abort()


ROWS = (
    Row(KEY, "weather", lambda: (tr("Метеостанции"), tr(
        "Последние наблюдения METAR/SPECI. Щёлкните по станции, чтобы "
        "увидеть погоду и время наблюдения UTC.")), StationTool,
        source="NOAA AWC", colors=((25, 175, 215),),
        words=("метеостанции", "погода", "weather stations", "metar", "speci"),
        qgis_layer=True),
)
