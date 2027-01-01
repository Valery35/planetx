# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2027 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Слои GEOS-FP в каталоге. До выгрузки растр живёт в памяти GDAL."""
from datetime import datetime, timezone
from uuid import uuid4

from qgis.PyQt.QtCore import QObject, Qt, QTimer
from qgis.PyQt.QtWidgets import (QComboBox, QHBoxLayout, QLabel, QPushButton,
                                 QSlider, QVBoxLayout, QWidget)

from ..core import geosfp
from ..core.rows import Row
from ..i18n import tr
from ..net.overlay import fetch_bytes
from ..qt_compat import enum

FIELDS = {"geos_" + name: name for name in geosfp.SETS}
SOURCE = "NASA GMAO / GEOS-FP"
INDEX = "forecast_index"


class Download:
    """Повтор после разрыва связи. Отмена действует и во время паузы."""

    def __init__(self, fetch, url, done):
        self.fetch = fetch
        self.url = url
        self.done = done
        self.delays = iter((1500, 5000))
        self.start()

    def start(self):
        if self.done is not None:
            self.reply = self.fetch(self.url, self.received, fresh=True)

    def received(self, data, error):
        self.reply = None
        if self.done is None:
            return
        delay = next(self.delays, None) if error else None
        if delay:
            QTimer.singleShot(delay, self.start)
        else:
            callback, self.done = self.done, None
            callback(data, error)

    def abort(self):
        self.done = None
        if self.reply is not None:
            self.reply.abort()


def issue_text(run):
    return tr("Прогноз от {time} UTC", time=run.strftime("%Y-%m-%d %H:%M"))


def titles():
    return {
        "duexttau": tr("Минеральная пыль"),
        "ssexttau": tr("Морская соль"),
        "totexttau": tr("Все аэрозоли"),
        "bcexttau": tr("Чёрный углерод"),
        "ocexttau": tr("Органический углерод"),
        "suexttau": tr("Сульфаты"),
        "niexttau": tr("Нитраты"),
        "tqv": tr("Водяной пар, кг/м²"),
        "prectot": tr("Осадки, мм/ч"),
    }


def ramp(key):
    if key == "prectot":
        return [(0, (244, 250, 255)), (.1, (127, 211, 251)),
                (1, (29, 128, 198)), (5, (36, 159, 97)),
                (15, (242, 199, 61)), (40, (177, 27, 70))]
    if key == "tqv":
        return [(0, (252, 240, 197)), (20, (100, 203, 195)),
                (45, (39, 114, 180)), (70, (62, 16, 113))]
    scale = {"duexttau": 1, "totexttau": 1.5, "ssexttau": .25,
             "bcexttau": .1}.get(key, .5)
    return [(0, (246, 249, 253)), (.05 * scale, (255, 227, 155)),
            (.25 * scale, (246, 149, 53)), (.5 * scale, (201, 67, 25)),
            (scale, (101, 16, 48))]


def description(field, forecast=False):
    if forecast and field == "tqv":
        return tr("Водяной пар — среднее за центральный час "
                  "трёхчасового интервала.")
    if field == "tqv":
        return tr("Запас водяного пара во всём столбе атмосферы "
                  "в выбранный момент.")
    if field == "prectot":
        return tr("Дождь и снег в водном эквиваленте. Среднее за три часа, "
                  "время в середине интервала.")
    return tr("Оптическая толща аэрозоля во всей атмосфере. "
              "Среднее за три часа, время в середине интервала.")


def forecast_tip(key):
    return description(FIELDS[key], True)


def write(path, values):
    from .results import write_lat_lon
    if not write_lat_lon(path, values, 90, -180, geosfp.DY, geosfp.DX):
        raise OSError(path)


def preview(values, field, title):
    """Растр для глобуса. При закрытии окна файл уйдёт вместе со слоем."""
    from osgeo import gdal
    from .export import styled_raster
    path = "/vsimem/planetx-{}.tif".format(uuid4().hex)
    try:
        write(path, values)
        layer = styled_raster(path, title, ramp(field))
        if layer is None:
            raise OSError(path)
    except (OSError, RuntimeError):
        if gdal.VSIStatL(path):
            gdal.Unlink(path)
        raise
    layer.destroyed.connect(lambda: release(path))
    return layer


def release(path):
    """После остановки отрисовки освободить виртуальный файл."""
    from osgeo import gdal
    if gdal.VSIStatL(path):
        gdal.Unlink(path)


class GeosTool(QObject):
    """Один загруженный срок на показатель. Запросы независимы."""

    shown_key = None
    default_opacity = .72

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.dates = {}
        self.selected = {}
        self.pending = {}
        self.status = {}
        self.loaded = {}
        self.player = None
        self.applying = False
        self.forecast = False
        self.run = None
        self.badge = None

    def on(self, key):
        return self.window.planet.earth and self.window.extras.get(key)

    def cancel(self, key):
        reply = self.pending.pop(key, None)
        if reply is not None:
            reply.abort()
        self.status.pop(key, None)

    def request(self, key, url, callback, retry=None):
        self.cancel(key)
        self.status[key] = tr("Загрузка данных NASA…")

        def done(data, error):
            if self.pending.get(key) is not reply:
                return
            del self.pending[key]
            if error:
                self.status[key] = tr("Ошибка сети — {error}", error=error)
            else:
                self.status.pop(key, None)
                try:
                    callback(data)
                except (ValueError, OverflowError):
                    self.status[key] = tr(
                        "Проверьте срок и обновите список. Сервер не выдал "
                        "полное поле с ожидаемой сеткой и временем.")
                except (OSError, RuntimeError) as exc:
                    self.status[key] = tr("Ошибка записи — {error}",
                                          error=str(exc))
            if retry and key not in self.pending and key in self.status:
                retry()
            self.window._mark_gallery()

        reply = Download(fetch_bytes, url, done)
        self.pending[key] = reply

    def animate(self, key):
        from .geosplay import GeosPlayer
        self.end_animation()
        self.player = GeosPlayer(self, key)
        self.window.close_gallery()
        self.player.show()
        self.player.move(self.window.view.mapToGlobal(
            self.window.view.rect().adjusted(16, 48, 0, 0).topLeft()))
        self.player.raise_()
        return self.player

    def end_animation(self):
        if self.player is not None:
            self.player.close()

    def switch(self, key, forecast):
        """Все включённые поля относятся к одному выпуску или к архиву."""
        self.end_animation()
        for name in list(self.pending):
            self.cancel(name)
        self.status.clear()
        self.dates.clear()
        self.selected.clear()
        self.forecast = forecast
        self.run = None
        old, self.loaded = self.loaded, {}
        if old:
            self.window._update_overlay()
            for layer, _, _ in old.values():
                release(layer.source())
        self.sync_badge()
        self.window._show_attribution()
        if forecast:
            self.request(INDEX, geosfp.FORECAST + geosfp.AER + "/",
                         self.find_run)
        else:
            for name in FIELDS:
                if name == key or self.on(name):
                    self.catalog(name)
        self.window._mark_gallery()

    def find_run(self, data):
        """У выпусков 06 и 18 UTC короткий горизонт. Если свежий набор
        ещё выкладывается, проверяем предыдущий полный выпуск."""
        candidates = iter(geosfp.runs(data)[:3])

        def attempt():
            run = next(candidates, None)
            if run is None:
                if INDEX not in self.status:
                    self.status[INDEX] = tr(
                        "Полного прогноза нет. Обновите список сроков.")
                return
            groups = iter(dict.fromkeys(geosfp.PREDICT.values()))
            series = {}

            def read_group():
                group = next(groups, None)
                if group is None:
                    self.use_run(run, series)
                    return
                fields = [f for f, name in geosfp.PREDICT.items()
                          if name == group]

                def ready(payload):
                    for field in fields:
                        series[field] = geosfp.times(payload, field, run)
                    read_group()

                self.request(INDEX, geosfp.catalog(fields[0], run),
                             ready, retry=attempt)

            read_group()

        attempt()

    def use_run(self, run, series):
        self.run = run
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        for key, field in FIELDS.items():
            dates = self.dates[key] = series[field]
            self.selected[key] = min(dates, key=lambda d: abs(d[1] - now))
            if self.on(key):
                self.load(key)

    def sync_badge(self):
        visible = self.run and self.loaded and self.window.planet.earth
        if not visible:
            if self.badge is not None:
                self.badge.hide()
            return
        if self.badge is None:
            self.badge = QLabel(self.window.view)
            self.badge.setMargin(5)
            self.badge.setStyleSheet("color: white; background: #19304b;")
            self.window.legend_panel.add(self.badge)
        stamps = sorted({item[2] for item in self.loaded.values()})
        details = stamps[0].strftime("%Y-%m-%d %H:%M UTC")
        if len(stamps) > 1:
            details = tr("Разные сроки слоёв")
        self.badge.setText(issue_text(self.run) + "\n" + details)
        self.badge.adjustSize()
        self.badge.show()

    def catalog(self, key):
        if self.forecast:
            return
        self.end_animation()
        field = FIELDS[key]

        def ready(data):
            dates = geosfp.times(data, field)
            self.dates[key] = dates
            self.selected[key] = dates[0]
            if self.on(key):
                self.load(key)

        self.remove(key)
        self.request(key, geosfp.catalog(field), ready)

    def choose(self, key, index):
        self.end_animation()
        self.selected[key] = self.dates[key][index]
        self.status.pop(key, None)
        if self.on(key):
            self.load(key)
        self.window._mark_gallery()

    def turn(self, key, on):
        if self.applying:
            return False
        if self.player is not None:
            if key == self.player.key or not self.window.planet.earth:
                self.end_animation()
            elif self.player.all_fields.isChecked():
                self.player.reset()
        if on:
            if key in self.selected:
                self.load(key)
            elif key not in self.pending:
                self.catalog(key)
        else:
            self.cancel(key)
            self.remove(key)
        return True

    def remove(self, key):
        previous = self.loaded.pop(key, None)
        if previous is not None:
            self.window._update_overlay()
            self.window.view.update()
            release(previous[0].source())
            self.sync_badge()

    def load(self, key):
        field = FIELDS[key]
        index, stamp = self.selected[key]
        self.remove(key)

        def ready(data):
            if not self.on(key):
                return
            values = geosfp.decode(data, field, stamp)
            self.display({key: (index, stamp)}, {key: values})

        self.request(key, geosfp.url(field, index, self.run), ready)

    def display(self, frame, values):
        """Сначала готовим все растры, затем меняем наложение один раз."""
        prepared = {}
        for key, (_, stamp) in frame.items():
            shown = self.loaded.get(key)
            if shown and shown[2] == stamp:
                continue
            field = FIELDS[key]
            title = "{} · {} UTC · GEOS-FP".format(
                titles()[field], stamp.strftime("%Y-%m-%d %H:%M"))
            if self.run:
                title += " · " + issue_text(self.run)
            layer = preview(values[key], field, title)
            prepared[key] = (layer, values[key], stamp)
        old = [self.loaded[k][0] for k in prepared if k in self.loaded]
        self.loaded.update(prepared)
        self.selected.update(frame)
        self.applying = True
        try:
            for key in frame:
                if not self.on(key):
                    self.window.set_extra(key, True)
        finally:
            self.applying = False
        if prepared:
            self.window._update_overlay(keep=True)
            self.window.view.update()
            for layer in old:
                release(layer.source())
        self.sync_badge()
        self.window._mark_gallery()
        self.window._show_attribution()

    def catalog_source(self, key):
        if key in self.loaded:
            stamp = self.loaded[key][2].strftime("%Y-%m-%d %H:%M UTC")
            return "{} · {}".format(
                tr("Прогноз GEOS-FP") if self.run else SOURCE, stamp)
        return SOURCE

    def overlay_layers(self):
        layers = []
        for key in reversed(self.loaded):
            if self.on(key):
                layer = self.loaded[key][0]
                layer.setOpacity(self.window._layer_opacity(key))
                layers.append(layer)
        return layers

    def qgis_layers(self):
        return {key: [item[0]] for key, item in self.loaded.items()}

    def can_export(self, key):
        return key in self.loaded and key not in self.pending and self.on(key)

    def export(self, key, title):
        from .export import add_raster
        from .results import result_path
        if not self.can_export(key):
            return None
        field = FIELDS[key]
        layer, values, stamp = self.loaded[key]
        try:
            prefix = self.run.strftime("forecast_%Y%m%dT%HZ_") \
                if self.run else ""
            path = result_path("geosfp_{}_{}".format(
                prefix + field, stamp.strftime("%Y%m%dT%H%MZ")))
            write(path, values)
            out = add_raster(
                path, layer.name(), ramp(field), rights=SOURCE,
                group=tr("Атмосфера NASA GEOS-FP"),
                abstract=" · ".join((layer.name(), field.upper(),
                                      description(field, self.forecast),
                                      geosfp.dataset(field, self.run))))
            if out is None:
                raise OSError(path)
            out.setOpacity(self.window._layer_opacity(key))
            out.triggerRepaint()
            self.status[key] = tr("Слой добавлен. Файл — {path}", path=path)
        except (OSError, RuntimeError) as exc:
            self.status[key] = tr("Ошибка записи — {error}", error=str(exc))
            self.window._mark_gallery()
            return None
        self.window._mark_gallery()
        return 1

    def credits(self):
        return [self.credit()] if self.credit() else []

    def credit(self):
        if self.loaded and self.window.planet.earth:
            return SOURCE, geosfp.FORECAST if self.run else geosfp.ROOT
        return None

    def identify(self, lat, lon, tolerance=0.0):
        return []

    def close(self):
        self.end_animation()
        for key in list(self.pending):
            self.cancel(key)
        self.loaded.clear()


class GeosControls(QWidget):
    """Дата и прозрачность выбранной строки в окне каталога."""

    def __init__(self, gallery):
        super().__init__(gallery)
        self.globe = gallery.globe
        self.key = None
        self.series = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        source = QHBoxLayout()
        self.mode = QComboBox()
        self.mode.addItem(tr("Архив GEOS-FP"))
        self.mode.addItem(tr("Прогноз на 5 суток"))
        self.mode.setToolTip(tr("Режим для всех слоёв GEOS-FP"))
        self.mode.currentIndexChanged.connect(self.change_mode)
        self.issue = QLabel()
        self.issue.setWordWrap(True)
        source.addWidget(self.mode)
        source.addWidget(self.issue, 1)
        layout.addLayout(source)
        row = QHBoxLayout()
        self.time = QComboBox()
        self.time.setMaxVisibleItems(12)
        self.time.currentIndexChanged.connect(self.change_date)
        self.refresh = QPushButton(tr("Обновить список сроков"))
        self.refresh.clicked.connect(self.reload)
        row.addWidget(QLabel("UTC"))
        row.addWidget(self.time, 1)
        row.addWidget(self.refresh)
        self.animate = QPushButton(tr("Анимация…"))
        self.animate.clicked.connect(self.open_player)
        row.addWidget(self.animate)
        layout.addLayout(row)
        row = QHBoxLayout()
        row.addWidget(QLabel(tr("Прозрачность")))
        self.slider = QSlider(enum(Qt, "Orientation", "Horizontal"))
        self.slider.setRange(0, 100)
        self.percent = QLabel()
        self.slider.valueChanged.connect(self.change_alpha)
        row.addWidget(self.slider, 1)
        row.addWidget(self.percent)
        layout.addLayout(row)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(enum(Qt, "TextFormat", "PlainText"))
        layout.addWidget(self.status)
        self.hide()

    def select(self, key):
        self.key = key if key in FIELDS and self.globe.planet.earth else None
        self.setVisible(self.key is not None)
        if self.key is None:
            return
        tool = self.globe.row_tool(key)
        self.mode.blockSignals(True)
        self.mode.setCurrentIndex(int(tool.forecast))
        self.mode.blockSignals(False)
        self.issue.setText(issue_text(tool.run) if tool.run else
                           tool.status.get(INDEX, ""))
        if key not in tool.dates and key not in tool.status:
            tool.catalog(key)
        dates = tool.dates.get(key)
        if self.series is not dates:
            self.series = dates
            self.time.blockSignals(True)
            self.time.clear()
            for _, stamp in (reversed(dates) if dates and tool.run
                             else dates or ()):
                self.time.addItem(stamp.strftime("%Y-%m-%d %H:%M"))
        if dates:
            self.time.blockSignals(True)
            position = dates.index(tool.selected[key])
            self.time.setCurrentIndex(len(dates) - 1 - position
                                      if tool.run else position)
        self.time.blockSignals(False)
        self.animate.setEnabled(bool(dates and len(dates) > 1))
        self.refresh.setEnabled(key not in tool.pending
                                and INDEX not in tool.pending)
        alpha = round(100 * (1 - self.globe._layer_opacity(key)))
        self.slider.blockSignals(True)
        self.slider.setValue(alpha)
        self.slider.blockSignals(False)
        self.percent.setText("{} %".format(alpha))
        info = tr("Один срез модели на весь мир, около 3,3 МБ.")
        if tool.forecast:
            info = tr("40 сроков через 3 часа от выпуска. "
                      "Один глобальный срез около 3,3 МБ.")
        self.status.setText(tool.status.get(key, info))

    def change_mode(self, index):
        if self.key:
            self.globe.row_tool(self.key).switch(self.key, bool(index))

    def change_date(self, index):
        if self.key and index >= 0:
            tool = self.globe.row_tool(self.key)
            if tool.run:
                index = len(tool.dates[self.key]) - 1 - index
            tool.choose(self.key, index)

    def open_player(self):
        self.globe.row_tool(self.key).animate(self.key)

    def reload(self):
        tool = self.globe.row_tool(self.key)
        if tool.forecast:
            tool.switch(self.key, True)
            return
        tool.catalog(self.key)
        self.globe._mark_gallery()

    def change_alpha(self, value):
        self.percent.setText("{} %".format(value))
        self.globe._active_opacity(self.key, (100 - value) / 100)
        self.globe._update_active()


ROWS = tuple(
    Row(key, "geosfp",
        lambda f=field: (titles()[f], description(f)), GeosTool,
        source=SOURCE, colors=[color for _, color in ramp(field)],
        words=("NASA", "GEOS-FP", field, "атмосфера", "atmosphere"),
        qgis_layer=True, remember=False)
    for key, field in FIELDS.items())
