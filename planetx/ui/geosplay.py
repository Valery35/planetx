# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2027 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Воспроизведение срезов GEOS-FP без изменения проекта QGIS."""
from collections import OrderedDict
from time import monotonic

from qgis.PyQt.QtCore import QTimer, Qt
from qgis.PyQt.QtWidgets import (QCheckBox, QComboBox, QDialog, QHBoxLayout,
                                 QLabel, QPushButton, QSlider, QVBoxLayout)

from ..core import geosfp
from ..i18n import tr
from ..net.overlay import fetch_bytes
from ..qt_compat import enum
from .geosfp import Download, FIELDS, issue_text, titles

# В памяти помещаются пять суток одного показателя, около 133 МБ.
LIMIT = geosfp.FIVE_DAYS
PARALLEL = 2


class GeosPlayer(QDialog):
    def __init__(self, tool, key):
        super().__init__(tool.window, enum(Qt, "WindowType", "Tool"))
        self.tool = tool
        self.key = key
        self.setWindowTitle("GEOS-FP · " + titles()[FIELDS[key]])
        self.cache = OrderedDict()
        self.requests = {}
        self.frames = []
        self.position = -1
        self.target = None
        self.running = False
        self.shown_at = 0
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.advance)

        layout = QVBoxLayout(self)
        if tool.run:
            layout.addWidget(QLabel(issue_text(tool.run)))
        row = QHBoxLayout()
        self.first = QComboBox()
        self.last = QComboBox()
        for box in (self.first, self.last):
            for _, stamp in reversed(tool.dates[key]):
                box.addItem(stamp.strftime("%Y-%m-%d %H:%M"), stamp)
            box.setMaxVisibleItems(12)
        end = max(1, self.last.count() - 1 -
                  tool.dates[key].index(tool.selected[key]))
        if tool.run:
            end = self.last.count() - 1
        self.first.setCurrentIndex(0 if tool.run else max(0, end - 8))
        self.last.setCurrentIndex(end)
        row.addWidget(QLabel("UTC"))
        row.addWidget(self.first, 1)
        row.addWidget(QLabel("→"))
        row.addWidget(self.last, 1)
        layout.addLayout(row)
        row = QHBoxLayout()
        self.speed = QComboBox()
        for ms in (4000, 2000, 1000, 500):
            self.speed.addItem(tr("{n} с/кадр", n="{:g}".format(ms / 1000)),
                               ms)
        self.speed.setCurrentIndex(2)
        self.speed.currentIndexChanged.connect(self.reschedule)
        self.repeat = QCheckBox(tr("Повторять"))
        self.all_fields = QCheckBox(tr("Все включённые GEOS-FP"))
        row.addWidget(self.speed)
        row.addWidget(self.repeat)
        row.addWidget(self.all_fields)
        layout.addLayout(row)
        self.track = QSlider(enum(Qt, "Orientation", "Horizontal"))
        self.track.setTracking(False)
        self.track.valueChanged.connect(self.seek)
        layout.addWidget(self.track)
        self.caption = QLabel()
        self.caption.setWordWrap(True)
        self.caption.setMinimumHeight(
            2 * self.caption.fontMetrics().lineSpacing())
        self.note = QLabel()
        self.note.setWordWrap(True)
        self.note.setMinimumHeight(3 * self.note.fontMetrics().lineSpacing())
        for label in (self.caption, self.note):
            label.setTextFormat(enum(Qt, "TextFormat", "PlainText"))
            layout.addWidget(label)
        row = QHBoxLayout()
        self.play = QPushButton()
        self.play.clicked.connect(self.toggle)
        self.stop = QPushButton(tr("Остановить"))
        self.stop.clicked.connect(self.reset)
        back = QPushButton(tr("К слоям"))
        back.clicked.connect(self.back)
        for button in (self.play, self.stop, back):
            row.addWidget(button)
        layout.addLayout(row)
        self.first.currentIndexChanged.connect(self.reset)
        self.last.currentIndexChanged.connect(self.reset)
        self.all_fields.toggled.connect(self.reset)
        self.reset()

    def back(self):
        self.close()
        self.tool.window.open_gallery()

    def cancel(self):
        self.timer.stop()
        self.running = False
        self.target = None
        replies, self.requests = self.requests, {}
        for reply in replies.values():
            reply.abort()

    def done(self, result):
        self.cancel()
        self.cache.clear()
        if self.tool.player is self:
            self.tool.player = None
        super().done(result)
        self.deleteLater()

    def reset(self):
        self.cancel()
        self.position = -1
        self.frames = []
        self.play.setText(tr("Запустить"))
        self.stop.setEnabled(False)
        self.caption.clear()
        self.track.setEnabled(False)
        self.play.setEnabled(False)
        first = self.first.currentData()
        last = self.last.currentData()
        if first is None or last is None or first >= last:
            self.note.setText(tr("Начало должно быть раньше конца периода."))
            return
        keys = [self.key]
        if self.all_fields.isChecked():
            keys += [k for k in FIELDS if k != self.key and self.tool.on(k)]
        try:
            self.frames = geosfp.sequence(
                {k: self.tool.dates[k] for k in keys}, first, last)
        except (KeyError, ValueError):
            self.note.setText(tr("Выберите период, доступный всем слоям."))
            return
        self.track.blockSignals(True)
        self.track.setRange(0, len(self.frames) - 1)
        self.track.setValue(0)
        self.track.blockSignals(False)
        self.track.setEnabled(True)
        self.play.setEnabled(True)
        count = len(self.frames)
        self.note.setText(tr("Кадров — {n}. Загрузка до {mb} МБ за проход.",
                             n=count, mb=round(3.34 * count * len(keys))))

    def toggle(self):
        if self.running:
            self.cancel()
            self.play.setText(tr("Продолжить"))
            self.note.setText(tr("Пауза"))
        elif self.frames:
            self.running = True
            self.play.setText(tr("Пауза"))
            self.request_frame((self.position + 1) % len(self.frames))

    def seek(self, index):
        if self.frames:
            self.cancel()
            self.play.setText(tr("Продолжить"))
            self.request_frame(index)

    def request_frame(self, index):
        self.target = index
        for key in self.frames[index]:
            self.tool.cancel(key)
        self.stop.setEnabled(True)
        self.pump()

    def remember(self, token, values):
        self.cache[token] = values
        self.cache.move_to_end(token)
        while len(self.cache) > LIMIT:
            self.cache.popitem(last=False)

    def pump(self):
        if self.target is None:
            return
        frame = self.frames[self.target]
        missing = []
        for key, (index, stamp) in frame.items():
            token = (key, stamp)
            shown = self.tool.loaded.get(key)
            if shown and shown[2] == stamp:
                self.remember(token, shown[1])
            if token in self.cache:
                self.cache.move_to_end(token)
            else:
                missing.append((token, index))
        if missing:
            self.note.setText(tr("Загрузка кадра {n} из {total}…",
                                 n=self.target + 1, total=len(self.frames)))
            for token, index in missing:
                self.fetch(token, index)
            if self.running:
                self.prefetch(self.target)
            return
        try:
            values = {k: self.cache[k, t] for k, (_, t) in frame.items()}
            self.tool.display(frame, values)
        except (OSError, RuntimeError) as exc:
            self.fail(str(exc))
            return
        self.position, self.target = self.target, None
        self.track.blockSignals(True)
        self.track.setValue(self.position)
        self.track.blockSignals(False)
        times = sorted({t.strftime("%Y-%m-%d %H:%M") for _, t in
                        frame.values()})
        self.caption.setText("{} / {}   ·   {} UTC".format(
            self.position + 1, len(self.frames), "  ·  ".join(times)))
        self.note.setText(tr("Водяной пар — начало интервала, "
                             "остальные слои — середина.")
                          if len(times) > 1 else "NASA GMAO · GEOS-FP")
        self.shown_at = monotonic()
        if self.running:
            self.reschedule()
            self.prefetch(self.position)

    def prefetch(self, position):
        for frame in self.frames[position + 1:position + 3]:
            for key, (index, stamp) in frame.items():
                if len(self.requests) >= PARALLEL:
                    return
                self.fetch((key, stamp), index)

    def fetch(self, token, index):
        if (token in self.requests or token in self.cache
                or len(self.requests) >= PARALLEL):
            return
        key, stamp = token
        field = FIELDS[key]

        def ready(data, error):
            if self.requests.get(token) is not reply:
                return
            del self.requests[token]
            if error:
                self.fail(error)
                return
            try:
                self.remember(token, geosfp.decode(data, field, stamp))
            except ValueError:
                self.fail(tr(
                    "Проверьте срок и обновите список. Сервер не выдал "
                    "полное поле с ожидаемой сеткой и временем."))
                return
            self.pump()

        url = geosfp.url(field, index, self.tool.run)
        reply = Download(fetch_bytes, url, ready)
        self.requests[token] = reply

    def fail(self, text):
        self.cancel()
        self.note.setText(text)
        self.adjustSize()
        self.play.setText(tr("Продолжить"))

    def reschedule(self):
        if self.running and self.target is None:
            elapsed = (monotonic() - self.shown_at) * 1000
            self.timer.start(max(1, round(self.speed.currentData() - elapsed)))

    def advance(self):
        if not self.running:
            return
        window = self.tool.window
        if (window.overlay and window.overlay.busy()
                and monotonic() - self.shown_at < 5):
            self.timer.start(80)
            return
        index = self.position + 1
        if index == len(self.frames) and not self.repeat.isChecked():
            self.cancel()
            self.play.setText(tr("Запустить"))
            return
        self.request_frame(index % len(self.frames))
