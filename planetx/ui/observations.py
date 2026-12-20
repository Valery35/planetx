# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Observations in the standard globe catalogue and QGIS export."""
import json
import math
import time
from urllib.parse import urlencode

from qgis.PyQt.QtCore import QTimer
from qgis.core import QgsFeature, QgsGeometry, QgsPointXY, QgsVectorLayer

from .. import journal
from ..core import observations as obs, when
from ..core.rows import Row
from ..i18n import tr
from ..net.overlay import fetch_bytes
from .metar import StationTool
from .tileoverlays import TileOverlayTool, ROW_NAMES


def make_layer(key, records):
    from qgis.PyQt.QtGui import QColor
    fields = list(records[0][2])
    uri = 'Point?crs=EPSG:4326&index=yes' + ''.join(
        '&field=' + f + ':string(0)' for f in fields)
    layer = QgsVectorLayer(uri, NAMES[key]()[0], 'memory')
    features = []
    for x, y, attrs in records:
        f = QgsFeature(layer.fields())
        f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(x, y)))
        f.setAttributes([attrs[k] for k in fields])
        features.append(f)
    if not layer.isValid():
        raise ValueError("invalid point layer")
    if not layer.dataProvider().addFeatures(features)[0]:
        raise ValueError('invalid layer')
    layer.renderer().symbol().setColor(QColor(*obs.FEEDS[key][3]))
    layer.updateExtents()
    return layer


def cone_layer(data):
    from qgis.PyQt.QtGui import QColor
    layer = QgsVectorLayer('MultiPolygon?crs=EPSG:4326&field=name:string',
                           'NHC / JTWC', 'memory')
    features = []
    for r in json.loads(data).get('features', []):
        geom = r.get('geometry') or {}
        coords = geom.get('coordinates', [])
        if geom.get('type') == 'Polygon':
            coords = [coords]
        elif geom.get('type') != 'MultiPolygon':
            continue
        shape = [[[QgsPointXY(float(pt[0]), float(pt[1])) for pt in ring]
                  for ring in polygon] for polygon in coords]
        feature = QgsFeature(layer.fields())
        feature.setGeometry(QgsGeometry.fromMultiPolygonXY(shape))
        feature.setAttributes([(r.get('properties') or {}).get('STORMNAME')])
        features.append(feature)
    if features and layer.dataProvider().addFeatures(features)[0]:
        layer.renderer().symbol().setColor(QColor(246, 145, 49, 64))
        layer.updateExtents()
        return layer
    return None


def paths(key, records):
    from qgis.PyQt.QtGui import QColor
    groups = {}
    for x, y, a in records:
        if key == 'gulls':
            name, order = a['animal'], when.parse(a['date'])
        else:
            name = a['basin'] + '/' + a['name']
            try:
                order = float(a['lead_h'])
            except (TypeError, ValueError):
                order = None
        if order is not None:
            groups.setdefault(name, []).append((order, x, y))
    layer = QgsVectorLayer('LineString?crs=EPSG:4326&field=name:string',
                           NAMES[key]()[0], 'memory')
    features = []
    for name, pts in groups.items():
        pts.sort()
        for (t, x, y), (t2, x2, y2) in zip(pts, pts[1:]):
            if (abs(x2 - x) > 180 or t2 <= t
                    or (key == 'gulls' and t2 - t > 86400)):
                continue
            feature = QgsFeature(layer.fields())
            feature.setGeometry(QgsGeometry.fromPolylineXY(
                [QgsPointXY(x, y), QgsPointXY(x2, y2)]))
            feature.setAttributes([name])
            features.append(feature)
    if features and layer.dataProvider().addFeatures(features)[0]:
        layer.renderer().symbol().setColor(QColor(*obs.FEEDS[key][3]))
        layer.updateExtents()
        return layer
    return None


class Observations(StationTool):
    def __init__(self, window):
        super().__init__(window)
        self.delay = QTimer(self)
        self.delay.setSingleShot(True)
        self.delay.timeout.connect(self.request)
        self.tide_delay = QTimer(self)
        self.tide_delay.setSingleShot(True)
        self.tide_delay.timeout.connect(self.tide_request)
        self.tide_id = None
        self.gbif_filter = {}
        self.wanted = ()
        self.cone = None
        self.complete = []
        self.applied = None
        self.line = None

    def turn(self, key, on):
        self.key = key
        result = super().turn(key, on)
        self.sync_legend()
        self.window._update_timebar()
        return result

    def sync_legend(self):
        key = self.key
        if obs.FEEDS[key][2] != "gbif":
            return
        window = self.window
        legend = getattr(window, "gbif_points_legend", None)
        on = self.enabled and window.planet.earth
        if on and legend is None:
            from .legend import GbifPointLegend
            legend = window.gbif_points_legend = GbifPointLegend(window.view)
            legend.hide()
            window.legend_panel.add(legend)
        if legend is not None:
            label = NAMES[key]()[0].split("GBIF · ")[-1]
            legend.set_entry(key, on, obs.FEEDS[key][3], label)

    def close(self):
        super().close()
        self.tide_delay.stop()
        self.tide_id = None
        self.delay.stop()
        self.records, self.layer, self.wanted = [], None, ()
        self.complete, self.line, self.cone = [], None, None

    def filters(self):
        from qgis.PyQt.QtWidgets import (QDialog, QFormLayout, QLineEdit,
                                         QPushButton, QSpinBox)
        dialog = QDialog(self.window)
        dialog.setWindowTitle(tr("Вид и год · GBIF"))
        form = QFormLayout(dialog)
        name = QLineEdit(self.gbif_filter.get('scientificName', ''))
        name.setPlaceholderText('Parus major')
        name.setMaxLength(120)
        year = QSpinBox()
        year.setRange(0, 9999)
        year.setSpecialValueText('—')
        year.setValue(self.gbif_filter.get('year', 0))
        form.addRow(tr("Научное название"), name)
        form.addRow(tr("Год наблюдения"), year)
        apply = QPushButton(tr("Применить"))
        reset = QPushButton(tr("Сбросить"))
        form.addRow(reset, apply)
        reset.clicked.connect(lambda: (name.clear(), year.setValue(0)))
        apply.clicked.connect(dialog.accept)
        if dialog.exec():
            self.gbif_filter = {}
            if name.text().strip():
                self.gbif_filter['scientificName'] = name.text().strip()
            if year.value():
                self.gbif_filter['year'] = year.value()
            self.refresh()
        dialog.deleteLater()

    def refresh(self):
        self.wanted = None
        self.view_changed()

    def view_changed(self):
        if not self.enabled:
            return
        pose = self.window.view.navigator.pose
        wanted = obs.urls(self.key, pose.lat, pose.lon, pose.distance)
        if self.key == 'gbif' and self.gbif_filter:
            suffix = '&' + urlencode(self.gbif_filter)
            wanted = tuple(url + suffix for url in wanted)
        if wanted == self.wanted:
            if self.key == 'tides' and self.records:
                self.tide_delay.start(600)
            return
        self.wanted = wanted
        self.tide_delay.stop()
        self.tide_id = None
        self.delay.stop()
        self.generation += 1
        if self.reply is not None:
            self.reply.abort()
            self.reply = None
        self.records, self.layer, self.line = [], None, None
        self.cone = None
        self.complete = []
        self.applied = None
        if wanted:
            self.delay.start(550)
        self.window._update_overlay(keep=False)

    def request(self):
        generation = self.generation
        pending = list(self.wanted)
        records = []

        def done(data, error):
            if generation != self.generation:
                return
            self.reply = None
            try:
                if not data:
                    raise ValueError(error)
                if self.key == 'cyclones' and not pending:
                    self.cone = cone_layer(data)
                else:
                    records.extend(obs.parse(self.key, data))
                if pending:
                    self.reply = fetch_bytes(pending.pop(), done, fresh=True)
                    return
                if records:
                    self.complete = [(when.parse(a.get('date')), (x, y, a))
                                     for x, y, a in records]
                    self.window._update_timebar()
                    self.time_changed()
                    if self.key == 'tides':
                        self.tide_delay.start(600)
                    self.window._show_attribution()
                    return
                message = tr("Нет наблюдений")
            except (TypeError, ValueError, KeyError, IndexError,
                    AttributeError) as exc:
                journal.note(f'{self.key}: {exc}')
                message = tr("Ошибка загрузки наблюдений")
            self.window.message = (NAMES[self.key]()[0] + ' - ' + message,
                                   time.monotonic())
            self.window._show_state()

        if pending:
            self.reply = fetch_bytes(pending.pop(), done, fresh=True)

    def tide_request(self):
        pose = self.window.view.navigator.pose
        if not self.records or pose.distance > 100000:
            return

        def distance(record):
            x, y, _ = record
            dx = ((x - pose.lon + 180) % 360 - 180)
            return math.hypot(dx * math.cos(math.radians(pose.lat)),
                              y - pose.lat)

        record = min(self.records, key=distance)
        a = record[2]
        if distance(record) > 1 or a['station'] == self.tide_id:
            return
        self.tide_id = a['station']
        self.generation += 1
        generation = self.generation
        if self.reply is not None:
            self.reply.abort()
        pending = obs.tidal_urls(self.tide_id)

        def done(data, error):
            if generation != self.generation:
                return
            self.reply = None
            try:
                obs.tide_values(data or b'{}', a)
            except (TypeError, ValueError, KeyError, AttributeError) as exc:
                journal.note(f'NOAA: {exc}')
            if pending:
                self.reply = fetch_bytes(pending.pop(), done, fresh=True)
            else:
                self.applied = None
                self.time_changed()

        self.reply = fetch_bytes(pending.pop(), done, fresh=True)

    def time_events(self):
        return any(t is not None for t, _ in self.complete)

    def time_marks(self):
        times = [t for t, _ in self.complete if t is not None]
        if not times:
            return []
        return [when.stamp(when.text(t)) for t in (min(times), max(times))]

    def time_changed(self):
        if not self.complete:
            return
        span = getattr(self.window, '_time_range', None)
        # Keep static layers intact during time slider playback.
        active = span if self.time_events() else None
        if self.applied == (active,):
            return
        self.applied = (active,)
        self.records = [r for t, r in self.complete
                        if not span or t is None or span[0] <= t <= span[1]]
        self.layer = (make_layer(self.key, self.records)
                      if self.records else None)
        self.line = None
        if self.key in ('gulls', 'cyclones'):
            self.line = paths(self.key, self.records)
        self.window._update_overlay(keep=False)

    def overlay_layers(self):
        if self.enabled and self.window.planet.earth and self.layer:
            layers = [item for item in (self.layer, self.line, self.cone)
                      if item is not None]
            for item in layers:
                item.setOpacity(self.window._layer_opacity(self.key))
            return layers
        return []

    def qgis_layers(self):
        return {self.key: [self.layer] if self.layer else []}

    def export_parts(self, key, title):
        return [(key, self.layer, title)] if self.layer else []

    def identify(self, lat, lon, tolerance=0.0):
        from .identify import Group
        if not self.enabled or not self.window.planet.earth:
            return []
        hits = []
        for x, y, attrs in self.records:
            dx = ((x - lon + 180) % 360 - 180) * math.cos(math.radians(lat))
            d = math.hypot(dx, y - lat) * 111320
            if d <= tolerance:
                hits.append((d, attrs))
        items = [(a['name'], [(k, v) for k, v in a.items()
                             if v and k != 'name'], None)
                 for _, a in sorted(hits, key=lambda pair: pair[0])[:10]]
        return [(Group(NAMES[self.key]()[0]), items)] if items else []

    def credits(self):
        return [CREDITS[self.key]] if self.overlay_layers() else []


def row(key, group, source, tile=False):

    if tile:
        labels = ROW_NAMES[key]
        tool = TileOverlayTool
        color = (90, 190, 160)
    else:
        labels = NAMES[key]
        # The registry creates one instance per tool class.
        tool = type('Feed_' + key, (Observations,), {'key': key})
        color = obs.FEEDS[key][3]
    return Row(key, group, labels, tool, source=source, colors=(color,),
               words=(key, source, labels()[0]), qgis_layer=True)


NAMES = {
    "gbif": lambda: (tr("GBIF · Все наблюдения"),
        tr("До 200 находок вокруг центра карты при расстоянии до "
           "15 км. Приблизьте карту для уточнения. Щелчок покажет "
           "дату и ссылки на запись и фото.")),
    "flora": lambda: (tr("GBIF · Растения"),
        tr("До 200 находок вокруг центра карты при расстоянии до "
           "15 км. Приблизьте карту для уточнения. Щелчок покажет "
           "дату и ссылки на запись и фото.")),
    "birds": lambda: (tr("GBIF · Птицы"),
        tr("До 200 находок вокруг центра карты при расстоянии до "
           "15 км. Приблизьте карту для уточнения. Щелчок покажет "
           "дату и ссылки на запись и фото.")),
    "mammals": lambda: (tr("GBIF · Млекопитающие"),
        tr("До 200 находок вокруг центра карты при расстоянии до "
           "15 км. Приблизьте карту для уточнения. Щелчок покажет "
           "дату и ссылки на запись и фото.")),
    "fish": lambda: (tr("GBIF · Лучепёрые рыбы"),
        tr("До 200 находок вокруг центра карты при расстоянии до "
           "15 км. Приблизьте карту для уточнения. Щелчок покажет "
           "дату и ссылки на запись и фото.")),
    "insects": lambda: (tr("GBIF · Насекомые"),
        tr("До 200 находок вокруг центра карты при расстоянии до "
           "15 км. Приблизьте карту для уточнения. Щелчок покажет "
           "дату и ссылки на запись и фото.")),
    "fungi": lambda: (tr("GBIF · Грибы"),
        tr("До 200 находок вокруг центра карты при расстоянии до "
           "15 км. Приблизьте карту для уточнения. Щелчок покажет "
           "дату и ссылки на запись и фото.")),
    "gulls": lambda: (tr("Миграции чаек · GPS"),
        tr("До 200 GPS-отметок чайки L907124 из LBBG_ADULT. "
           "Используйте шкалу времени.")),
    "flow_us": lambda: (tr("Расход воды · США"),
        tr("До 200 последних показаний USGS у центра карты при "
           "расстоянии до 150 км. Сверяйте дату и единицы "
           "измерения.")),
    "stage_us": lambda: (tr("Уровень воды · США"),
        tr("До 200 последних показаний USGS у центра карты при "
           "расстоянии до 150 км. Сверяйте дату и единицы "
           "измерения.")),
    "tides": lambda: (tr("Приливные посты · NOAA"),
        tr("Щёлкните по посту для перехода к уровням воды и "
           "прогнозу приливов NOAA.")),
    "cyclones": lambda: (tr("Тропические циклоны · прогноз"),
        tr("Прогнозные положения и скорость ветра по действующим "
           "сводкам. При отсутствии циклонов слой пуст.")),
    "dust_pm": lambda: (tr("Датчики воздуха · PM2.5 / PM10"),
        tr("Уличные датчики сообщества при расстоянии до 30 км. "
           "Концентрации в мкг/м³.")),
}
CREDITS = {'gbif': ('GBIF', 'https://www.gbif.org/'),
 'flora': ('GBIF', 'https://www.gbif.org/'),
 'birds': ('GBIF', 'https://www.gbif.org/'),
 'mammals': ('GBIF', 'https://www.gbif.org/'),
 'fish': ('GBIF', 'https://www.gbif.org/'),
 'insects': ('GBIF', 'https://www.gbif.org/'),
 'fungi': ('GBIF', 'https://www.gbif.org/'),
 'gulls': ('LBBG_ADULT · GBIF',
           "https://www.gbif.org/dataset/"
           "df50c722-070a-4c6a-a260-3a186ce72fe1"),
 'flow_us': ('USGS', 'https://waterdata.usgs.gov/'),
 'stage_us': ('USGS', 'https://waterdata.usgs.gov/'),
 'tides': ('NOAA CO-OPS', 'https://tidesandcurrents.noaa.gov/'),
 'cyclones': ('NHC / JTWC · Esri',
              "https://www.arcgis.com/home/item.html"
              "?id=248e7b5827a34b248647afb012c58787"),
 'dust_pm': ('Sensor.Community', 'https://sensor.community/')}
ROWS = (
    row("gbif_density", "life", "GBIF", True),
    row("sst_delta", "water", "NASA GIBS · GHRSST MUR", True),
    row("gbif", "life", "GBIF", False),
    row("flora", "life", "GBIF", False),
    row("birds", "life", "GBIF", False),
    row("mammals", "life", "GBIF", False),
    row("fish", "life", "GBIF", False),
    row("insects", "life", "GBIF", False),
    row("fungi", "life", "GBIF", False),
    row("gulls", "life", "LBBG_ADULT · GBIF", False),
    row("flow_us", "water", "USGS", False),
    row("stage_us", "water", "USGS", False),
    row("tides", "water", "NOAA CO-OPS", False),
    row("cyclones", "weather", "NHC / JTWC · Esri", False),
    row("dust_pm", "gases", "Sensor.Community", False),
)
