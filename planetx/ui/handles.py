# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Вершины рисуемого или изменяемого объекта: кружки и перетаскивание.

DrawVertices - точки окна «Новая метка», которые тянутся мышью
(render/view.py, vertex_tool). Кружок в середине отрезка ставит на нём
новую вершину. Щелчок по первой вершине замыкает фигуру, по последней
завершает путь (core/editing.py). Handles - прозрачный слой поверх вида,
как подписи неба (ui/skylabels.py), рисует кружки и подсказку у курсора.
"""
import math

import numpy as np
from qgis.PyQt.QtCore import QPointF, QRectF, Qt
from qgis.PyQt.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPen
from qgis.PyQt.QtWidgets import QWidget

from ..core import editing
from ..core.ellipsoid import geodetic_to_ecef
from ..core.measure import segment_midpoints
from ..i18n import tr
from ..qt_compat import enum

GRAB_PIXELS = 9.0  # логических пикселей вокруг кружка, в них он хватается
CLICK_PIXELS = 4.0  # дальше - уже перетаскивание, как у вида
VERTEX_RADIUS = 5.0
MIDDLE_RADIUS = 4.0
MAX_HANDLES = 1500  # кружков на экране, не больше
EDGE = QColor(40, 40, 40)
FILL = QColor(255, 255, 255)
MIDDLE_FILL = QColor(255, 255, 255, 110)
HOT = QColor(255, 214, 64)
HINT_BACK = QColor(255, 221, 87)
HINT_TEXT = QColor(30, 30, 30)
HINT_FONT = 12.0
HINT_OFFSET = (14.0, 18.0)


class DrawVertices:
    """Вершины и середины отрезков объекта окна «Новая метка»."""

    def __init__(self, window):
        self.window = window
        self.index = None
        self.hot = None  # что под курсором: (вид, номер) или None
        self.cursor = None
        self._press = None
        self._moved = False
        self._free = None
        self._start_shape = None
        self._fresh = False  # вершина только что вставлена серединой

    @property
    def tool(self):
        return self.window.drawer

    def active(self):
        window = self.window
        return window._place_open() and window.view.sky_view is None \
            and bool(self.tool.points)

    def closed(self):
        return self.tool.mode == "polygon" and len(self.tool.points) >= 3

    def middles(self):
        """Середины отрезков, (широта, долгота). У метки и у круга -
        центр и точка окружности - их нет."""
        tool = self.tool
        if tool.mode in ("point", "circle") or len(tool.points) < 2 \
                or getattr(tool, "fixed", False):
            return []
        return segment_midpoints(tool.points, self.closed())

    def _project(self, points):
        if not points:
            return np.zeros((0, 2)), np.zeros(0, dtype=bool)
        view = self.window.view
        lats = np.array([p[0] for p in points])
        lons = np.array([p[1] for p in points])
        xyz = geodetic_to_ecef(lats, lons, view.store.heights_at(lats, lons))
        pixels, front = view.camera.project(xyz)
        return np.asarray(pixels, dtype=np.float64).reshape(-1, 2), \
            np.asarray(front, dtype=bool)

    def screen(self):
        """Вершины и середины в пикселях кадра с признаком «перед
        камерой»: (вершины, перед, середины, перед)."""
        return self._project(self.tool.points) + self._project(self.middles())

    def under(self, px, py):
        if not self.active():
            return None
        radius = GRAB_PIXELS * self.window.view.devicePixelRatioF()
        return editing.pick(*self.screen(), px, py, radius)

    # Протокол vertex_tool вида.

    def grab(self, px, py):
        dialog = getattr(self, "dialog", None) or getattr(
            self.window, "place_dialog", None)
        panel = getattr(dialog, "precision", None)
        if (panel and self.tool is getattr(self.window, "drawer", None)
                and self.window._place_open() and self.window.view.sky_view
                is None and panel.pointer.currentData() == "free"
                and self.tool.mode in ("path", "polygon")
                and not self.tool.finished):
            point = self.window._ground(px, py)
            if point is None:
                return False
            dialog.history.dragging = True
            self._free = (px, py)
            self.tool.add(*point)
            return True
        found = self.under(px, py)
        if found is None:
            return False
        kind, index = found
        tool = self.tool
        if self.tool is getattr(self.window, "drawer", None):
            self.window.place_dialog.history.dragging = True
        if hasattr(tool, "history"):
            tool.history.dragging = True
        self._fresh = kind == editing.MIDDLE
        if self._fresh:
            tool.insert(index + 1, *self.middles()[index])
            index += 1
        if panel and self.tool is panel.ruler:
            self._start_shape = (tuple(tool.points), tool.holes)
        self.index = index
        self._press = (px, py)
        self._moved = False
        self.hot = None
        return True

    def move(self, px, py):
        window = self.window
        if self._free is not None:
            x, y = self._free
            if (math.hypot(x-px, y-py) > 5 * window.view.devicePixelRatioF()
                    and len(self.tool.points) < 4000):
                found = window._ground(px, py)
                if found is not None:
                    self._free = (px, py)
                    self.tool.add(*found)
            return
        if self.index is None:
            return
        limit = CLICK_PIXELS * window.view.devicePixelRatioF()
        if not self._moved and self._press is not None and math.hypot(
                px - self._press[0], py - self._press[1]) <= limit:
            return
        self._moved = True
        found = window._ground(px, py)
        if found is not None:
            from .snapping import snap
            dialog = getattr(self, "dialog", None) or getattr(
                window, "place_dialog", None)
            target = snap(window, dialog, found)
            if self._start_shape and dialog.precision.drag(
                    self._start_shape, self.index, target):
                return
            self.tool.move(self.index, *target)

    def drop(self):
        if self._free is not None:
            self._free = None
            count = 3 if self.tool.mode == "polygon" else 2
            if len(self.tool.points) >= count:
                self.tool.finish()
            history = self.window.place_dialog.history
            history.dragging = False
            history.record()
            return
        index, self.index = self.index, None
        if index is not None and self.tool is getattr(
                self.window, "drawer", None):
            self.window.place_dialog.history.dragging = False
            self.window.place_dialog.history.record()
        if index is None or self._moved or self._fresh:
            return
        tool = self.tool
        result = editing.click_result(tool.mode, len(tool.points), index,
                                      tool.finished)
        if result == editing.CLOSE and tool.mode == "path":
            self.window.place_dialog.to_polygon()
        if result is not None:
            tool.finish()

    # Подсказка у курсора.

    def hover(self, px, py):
        """Курсор над видом без нажатых кнопок, (-1, -1) - ушёл."""
        hot = self.under(px, py) if px >= 0.0 else None
        cursor = (px, py) if hot is not None else None
        if hot != self.hot or cursor != self.cursor:
            self.hot = hot
            self.cursor = cursor
            self.window.handles.update()

    def hint(self):
        """Текст подсказки для того, что под курсором, или пусто."""
        if self.hot is None:
            return ""
        kind, index = self.hot
        tool = self.tool
        if kind == editing.MIDDLE:
            return tr("Добавить вершину")
        result = editing.click_result(tool.mode, len(tool.points), index,
                                      tool.finished)
        if result == editing.CLOSE:
            return tr("Замкнуть фигуру")
        if result == editing.FINISH:
            return tr("Завершить путь")
        return ""


class ShapeEdit:
    """Форма метки в окне «Свойства…» в протоколе Ruler, который ждёт
    DrawVertices: точки, вид, перенос и вставка вершины. Фигура
    завершена, щелчок по вершине её не замыкает и не завершает.
    changed(points) получает новые точки."""

    MODES = {"point": "point", "line": "path", "polygon": "polygon"}

    def __init__(self, kind, points, changed):
        self.mode = self.MODES.get(kind, "path")
        self.points = [tuple(p) for p in points]
        self.finished = True
        self.changed = changed

    def move(self, index, lat, lon):
        self.points[index] = (lat, lon)
        self.changed(list(self.points))

    def insert(self, index, lat, lon):
        self.points.insert(index, (lat, lon))
        self.changed(list(self.points))

    def finish(self):
        return None


class TourEdit(ShapeEdit):
    """Опорные точки пути записанного облёта: тянутся, новых нет -
    их количество задаёт core.tour.key_indices."""

    fixed = True

    def __init__(self, points, changed):
        super().__init__("line", points, changed)

    def insert(self, index, lat, lon):
        return None


class PropVertices(DrawVertices):
    """Вершины метки, пока открыто её окно «Свойства…», как у Google
    Earth: вершины тянутся мышью, «OK» записывает форму, «Отмена»
    возвращает прежнюю. Просьба автора от 4 октября 2026 года."""

    def __init__(self, window, dialog, edit):
        super().__init__(window)
        self.dialog = dialog
        self.edit = edit

    @property
    def tool(self):
        return self.edit

    def active(self):
        return self.dialog.isVisible() \
            and self.window.view.sky_view is None and bool(self.edit.points)

    def drop(self):
        self.index = None
        if hasattr(self.tool, "history"):
            self.tool.history.dragging = False
            self.tool.history.record()


class Handles(QWidget):
    """Кружки вершин и середин отрезков поверх вида view."""

    def __init__(self, view):
        super().__init__(view)
        self.view = view
        self.tool = None  # DrawVertices, ставит окно
        self.setAttribute(enum(Qt, "WidgetAttribute",
                               "WA_TransparentForMouseEvents"))
        self.shown = (0, 0, "")  # вершин, середин и подсказка, для проверок
        self.hide()

    def sync(self):
        """Показать слой, пока есть что править, и перерисовать."""
        on = self.tool is not None and self.tool.active()
        if on:
            self.setGeometry(0, 0, self.view.width(), self.view.height())
            if not self.isVisible():
                self.show()
            self.update()
        elif self.isVisible():
            self.shown = (0, 0, "")
            self.hide()

    def _circles(self, painter, pixels, front, radius, fill, hot, width,
                 height):
        count = 0
        for n, ((x, y), ahead) in enumerate(zip(pixels, front)):
            if not ahead or not (0.0 <= x <= width and 0.0 <= y <= height):
                continue
            if count >= MAX_HANDLES:
                break
            painter.setBrush(HOT if n == hot else fill)
            painter.drawEllipse(QPointF(float(x), float(y)), radius, radius)
            count += 1
        return count

    def draw(self, painter, width, height, scale):
        """Кружки и подсказка на холст в пикселях кадра. scale -
        пикселей кадра на логический пиксель."""
        tool = self.tool
        vertices, vfront, middles, mfront = tool.screen()
        hot_kind, hot_index = tool.hot or (None, None)
        if tool.index is not None:
            hot_kind, hot_index = editing.VERTEX, tool.index
        painter.setRenderHint(enum(QPainter, "RenderHint", "Antialiasing"))
        pen = QPen(EDGE)
        pen.setWidthF(1.2 * scale)
        painter.setPen(pen)
        shown_middles = self._circles(
            painter, middles, mfront, MIDDLE_RADIUS * scale, MIDDLE_FILL,
            hot_index if hot_kind == editing.MIDDLE else None, width,
            height)
        shown_vertices = self._circles(
            painter, vertices, vfront, VERTEX_RADIUS * scale, FILL,
            hot_index if hot_kind == editing.VERTEX else None, width,
            height)
        if getattr(getattr(tool, "tool", None), "dimensions", False):
            self._sizes(painter, tool, middles, mfront, scale)
        text = tool.hint()
        if text and tool.cursor is not None:
            font = QFont()
            font.setPixelSize(max(6, int(round(HINT_FONT * scale))))
            painter.setFont(font)
            metrics = QFontMetricsF(font)
            w = metrics.horizontalAdvance(text) if hasattr(
                metrics, "horizontalAdvance") else metrics.width(text)
            pad = 6.0 * scale
            rect = QRectF(tool.cursor[0] + HINT_OFFSET[0] * scale,
                          tool.cursor[1] + HINT_OFFSET[1] * scale,
                          w + 2.0 * pad, metrics.height() + pad)
            # Подсказка у правого или нижнего края уходит внутрь кадра.
            if rect.right() > width:
                rect.moveRight(tool.cursor[0] - HINT_OFFSET[0] * scale)
            if rect.bottom() > height:
                rect.moveBottom(tool.cursor[1] - HINT_OFFSET[1] * scale)
            painter.setPen(enum(Qt, "PenStyle", "NoPen"))
            painter.setBrush(HINT_BACK)
            painter.drawRoundedRect(rect, 3.0 * scale, 3.0 * scale)
            painter.setPen(HINT_TEXT)
            painter.drawText(rect, enum(Qt, "AlignmentFlag", "AlignCenter"),
                             text)
        return shown_vertices, shown_middles, text

    def _sizes(self, painter, tool, middles, front, scale):
        from .measure import _xy
        points = tool.tool.points
        if not len(middles) or len(points) > 100:
            return
        da = tool.tool.da
        y, x = np.asarray(points).T
        z = tool.window._true_heights(y, x)
        painter.save()
        font = QFont()
        font.setPixelSize(max(8, round(12*scale)))
        painter.setFont(font)
        for i, ((px, py), show) in enumerate(zip(middles, front)):
            if not show:
                continue
            j = (i+1) % len(points)
            a, b = _xy([points[i], points[j]])
            length = da.measureLine(a, b)
            if length < .01:
                continue
            az = math.degrees(da.bearing(a, b)) % 360
            grade = (z[j]-z[i])/length*100
            text = "{:.2f}{} · {:.1f}° · {:+.1f}%".format(
                length, tr(" м"), az, grade)
            pos = QPointF(float(px+6*scale), float(py-6*scale))
            painter.setPen(EDGE)
            painter.drawText(pos+QPointF(scale, scale), text)
            painter.setPen(FILL)
            painter.drawText(pos, text)
        painter.restore()

    def paintEvent(self, event):
        if self.tool is None or not self.tool.active():
            return
        cam = self.view.camera
        ratio = self.view.devicePixelRatioF()
        p = QPainter(self)
        try:
            # Проекция - в пикселях кадра, холст виджета - в логических.
            p.scale(1.0 / ratio, 1.0 / ratio)
            self.shown = self.draw(p, cam.width, cam.height, ratio)
        finally:
            p.end()
