# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Точные построения от одной опорной точки."""
import math

from qgis.core import QgsCircularString, QgsGeometry, QgsPoint, QgsPointXY
from qgis.PyQt.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox,
                                 QFormLayout,
                                 QGroupBox, QHBoxLayout, QLabel,
                                 QPushButton, QScrollArea, QSpinBox, QWidget)

from ..i18n import tr
from .measure import ellipsoid_ring


def construct(da, center, kind, length, width, bearing, sweep):
    """Размеры полные, у круга и сектора задаётся радиус."""
    lat, lon = center
    start = QgsPointXY(lon, lat)

    def project(angle, distance):
        radians = math.radians(angle % 360)
        point = da.computeSpheroidProject(start, distance, radians)
        return point.y(), point.x()

    def offset(along, right):
        angle = bearing + math.degrees(math.atan2(right, along))
        return project(angle, math.hypot(along, right))

    a, b = length / 2, width / 2
    if kind == "rectangle":
        return [offset(a, -b), offset(a, b), offset(-a, b), offset(-a, -b)]
    if kind == "ellipse":
        angles = (math.tau * i / 128 for i in range(128))
        return [offset(a * math.cos(t), b * math.sin(t)) for t in angles]
    if kind == "circle":
        return ellipsoid_ring(da, lat, lon, length)
    if kind == "sector":
        count = max(2, math.ceil(sweep / 3))
        return [center] + [
            project(bearing + sweep * (i / count - 0.5), length)
            for i in range(count + 1)]
    if kind == "segment":
        return [center, project(bearing, length)]
    raise ValueError(kind)


def scroll_editor(panel, button):
    view = QScrollArea()
    view.setWidgetResizable(True)
    view.setWidget(panel)
    view.setMinimumWidth(panel.minimumSizeHint().width() + 40)
    view.setMaximumHeight(330)
    view.hide()
    button.toggled.connect(view.setVisible)
    return view


class Precision(QWidget):
    """Координаты вершин и построение по первой точке."""

    def __init__(self, dialog, existing=False):
        super().__init__(dialog)
        self.dialog = dialog
        self.operand = None
        self.ruler = dialog.ruler
        self.form = QFormLayout(self)
        self.snap = self._number(
            tr("Привязка к меткам и слоям, м"), 0, 1000, 0)
        self.snap.setToolTip(tr(
            "Вершины, пересечения и рёбра. 0 — выключить."))
        self.pointer = QComboBox()
        self.pointer.addItem(tr("Правка вершин"), "edit")
        self.pointer.addItem(tr("Перенести за вершину"), "move")
        self.pointer.addItem(tr("Повернуть вокруг выбранной вершины"), "turn")
        self.pointer.addItem(
            tr("Изменить размер от выбранной вершины"), "size")
        if not existing:
            self.pointer.addItem(tr("Рисовать от руки"), "free")
        self.form.addRow(tr("Режим мыши"), self.pointer)
        self.vertex = QSpinBox()
        self.form.addRow(tr("Вершина"), self.vertex)
        self.lat = self._number(tr("Широта"), -90, 90, 0, 7)
        self.lon = self._number(tr("Долгота"), -180, 180, 0, 7)
        self.dimensions = QCheckBox(tr("Размеры на карте"))
        self.dimensions.toggled.connect(self._labels)
        self.form.addRow(self.dimensions)
        self.edge = QGroupBox(tr("Длина и азимут"))
        self.form.addRow(self.edge)
        self.form = QFormLayout(self.edge)
        self.edge_len = self._number(tr("Длина (м)"), .01, 1e6, 50)
        self.edge_az = self._number(tr("Азимут оси (°)"), 0, 360, 0)
        edge_button = QPushButton(tr("Задать следующее ребро"))
        edge_button.clicked.connect(self._edge)
        self.form.addRow(edge_button)
        self.form = self.layout()
        self.kind = QComboBox()
        self.kind.addItem(tr("Прямоугольник"), "rectangle")
        self.kind.addItem(tr("Эллипс"), "ellipse")
        self.kind.addItem(tr("Круг"), "circle")
        self.kind.addItem(tr("Сектор"), "sector")
        self.kind.addItem(tr("Отрезок"), "segment")
        self.form.addRow(self.kind)
        self.length = self._number(tr("Длина (м)"), 0.01, 1e6, 60)
        self.span = self._number(tr("Ширина (м)"), 0.01, 1e6, 18)
        self.axis = self._number(tr("Азимут оси (°)"), 0, 360, 0)
        self.angle = self._number(tr("Угол раскрытия (°)"), 0.01, 359.99, 90)
        self.build = QPushButton(tr("Построить фигуру"))
        self.form.addRow(self.build)
        self.build.clicked.connect(self._build)
        group = QGroupBox(tr("Преобразовать вокруг выбранной вершины"))
        self.form.addRow(group)
        self.form = QFormLayout(group)
        self.east = self._number(tr("Сдвиг на восток (м)"), -1e6, 1e6, 0)
        self.north = self._number(tr("Сдвиг на север (м)"), -1e6, 1e6, 0)
        self.rotation = self._number(tr("Поворот (°)"), -360, 360, 0)
        self.scale = self._number(tr("Масштабный коэффициент"), 0.001, 1e3, 1)
        apply = QPushButton(tr("Применить преобразование"))
        self.form.addRow(apply)
        if not existing:
            self.copies = QSpinBox()
            self.copies.setRange(1, 100)
            self.form.addRow(tr("Количество копий"), self.copies)
            duplicate = QPushButton(tr("Создать копии со сдвигом"))
            duplicate.clicked.connect(self._copies)
            self.form.addRow(duplicate)
        apply.clicked.connect(self._transform)
        self.form = self.layout()
        if existing:
            for field in (self.kind, self.length, self.span, self.axis,
                          self.angle, self.build):
                field.hide()
                label = self.form.labelForField(field)
                if label:
                    label.hide()
        self.existing = existing
        self.operations = QGroupBox(tr("Операции с геометрией"))
        self.form.addRow(self.operations)
        self.form = QFormLayout(self.operations)
        self.operation = QComboBox()
        self.operation.addItem(tr("Проверить геометрию"), "check")
        self.operation.addItem(tr("Сгладить"), "smooth")
        self.operation.addItem(tr("Упростить"), "simplify")
        self.form.addRow(self.operation)
        self.distance = self._number(tr("Допуск (м)"), 0.001, 1e5, 1)
        self.run = QPushButton(tr("Применить"))
        self.run.clicked.connect(self._operate)
        self.form.addRow(self.run)
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.form.addRow(self.message)
        self.operation.currentIndexChanged.connect(self._options)
        self.form = self.layout()
        self.kind.currentIndexChanged.connect(self.sync)
        self.vertex.valueChanged.connect(self.sync)
        self.lat.editingFinished.connect(self._move)
        self.lon.editingFinished.connect(self._move)
        self.ruler.changed.connect(self.sync)
        self.sync()

    def _number(self, label, low, high, value, digits=3):
        box = QDoubleSpinBox()
        box.setDecimals(digits)
        box.setRange(low, high)
        box.setValue(value)
        box.setSingleStep(0.000001 if digits == 7 else 0.1)
        self.form.addRow(label, box)
        return box

    def _labels(self, enabled):
        self.ruler.dimensions = enabled
        self.ruler.changed.emit()

    def _edge(self):
        r = self.ruler
        i = self.vertex.value() - 1
        if i >= len(r.points):
            return
        a = QgsPointXY(*reversed(r.points[i]))
        p = r.da.computeSpheroidProject(
            a, self.edge_len.value(), math.radians(self.edge_az.value()))
        if i+1 < len(r.points):
            r.move(i+1, p.y(), p.x())
        elif r.mode == "polygon" and r.finished:
            r.move(0, p.y(), p.x())
        else:
            r.insert(i+1, p.y(), p.x())

    def sync(self):
        points = self.ruler.points
        self.edge.setVisible(bool(points) and self.ruler.mode in (
            "path", "polygon"))
        self.vertex.setEnabled(bool(points))
        self.lat.setEnabled(bool(points))
        self.lon.setEnabled(bool(points))
        self.setToolTip("" if points else tr(
            "Укажите на глобусе центр или начало."))
        self.vertex.setRange(1, max(1, len(points)))
        if points:
            lat, lon = points[self.vertex.value() - 1]
            for box, value in ((self.lat, lat), (self.lon, lon)):
                if not box.hasFocus():
                    box.setValue(value)
        self._sync_operations()
        if self.existing:
            return
        kind = self.kind.currentData()
        radial = kind in ("circle", "sector")
        label = self.form.labelForField(self.length)
        label.setText(tr("Радиус (м)") if radial else tr("Длина (м)"))
        self.build.setEnabled(len(points) == 1)
        for field, visible in (
                (self.span, kind in ("rectangle", "ellipse")),
                (self.axis, kind != "circle"), (self.angle, kind == "sector")):
            field.setVisible(visible)
            self.form.labelForField(field).setVisible(visible)

    def _can_store(self):
        return not self.existing and self.ruler.mode == "polygon" and (
            len(self.ruler.points) >= 3)

    def _can_combine(self):
        return self._can_store() and self.operand is not None

    def _sync_operations(self):
        r = self.ruler
        count = len(r.points)
        self.operations.setVisible(
            count >= 2 and r.mode in ("polygon", "path"))
        options = self.operation
        for kind, title, enabled in (
                ("remember", tr("Запомнить полигон A"), self._can_store()),
                ("union", tr("Объединить A и B"), self._can_combine()),
                ("intersect", tr("Пересечение A и B"), self._can_combine()),
                ("subtract", tr("Вычесть B из A"), self._can_combine()),
                ("repair", tr("Исправить контур"), r.mode == "polygon"),
                ("split", tr("Разрезать A границей B"), self._can_combine()),
                ("parallel", tr("Параллельная линия"), r.mode == "path"),
                ("arc", tr("Дуга по трём точкам"),
                 r.mode == "path" and count == 3),
                ("corridor", tr("Коридор"),
                 r.mode == "path" and not self.existing),
                ("buffer", tr("Буфер"), r.mode == "polygon")):
            index = options.findData(kind)
            if enabled and index < 0:
                options.addItem(title, kind)
            elif not enabled and index >= 0:
                options.removeItem(index)
        self._options()
        if r.parts:
            self.message.setText(tr("Части сохранятся отдельными метками"))

    def _options(self):
        labels = {"parallel": tr("Смещение влево, м"),
                  "simplify": tr("Допуск (м)"),
                  "corridor": tr("Ширина коридора (м)"),
                  "buffer": tr("Размер буфера (м)")}
        op = self.operation.currentData()
        if getattr(self, "_last_op", None) != op:
            self.message.clear()
            self._last_op = op
        label = self.operations.layout().labelForField(self.distance)
        label.setText(labels.get(op, ""))
        self.distance.setMinimum(-1e5 if op in (
            "buffer", "parallel") else 0.001)
        self.distance.setVisible(op in labels)
        label.setVisible(op in labels)

    def _operate(self):
        r = self.ruler
        op = self.operation.currentData()
        try:
            extra = None if self.existing else []
            result, holes = operate(r.da, r.points, r.mode, op,
                                    self.distance.value(), r.holes,
                                    self.operand, extra)
        except ValueError as error:
            self.message.setText(str(error))
            return
        if op == "remember":
            self.operand = (tuple(r.points), r.holes)
            r.clear()
            self.dialog.hint.setText(tr("Нарисуйте полигон B"))
            return
        if op == "check":
            self.message.setText(tr("Геометрия корректна"))
            return
        if op == "corridor":
            r.mode = "polygon"
            self.dialog._set_tab(r.mode)
            self.dialog.reset_name()
        if extra:
            r.parts += tuple(extra)
        r.holes = holes
        r.points = result
        r.alts = [None] * len(result)
        r.finished = True
        r.changed.emit()

    def _move(self):
        i = self.vertex.value() - 1
        if i < len(self.ruler.points):
            self.ruler.move(i, self.lat.value(), self.lon.value(),
                            self.ruler.alts[i])

    def _build(self):
        if len(self.ruler.points) != 1:
            return
        kind = self.kind.currentData()
        points = construct(self.ruler.da, self.ruler.points[0], kind,
                           self.length.value(), self.span.value(),
                           self.axis.value(), self.angle.value())
        self.ruler.mode = "path" if kind == "segment" else "polygon"
        self.dialog._set_tab(self.ruler.mode)
        self.dialog.reset_name()
        self.ruler.points = points
        self.ruler.alts = [None] * len(points)
        self.ruler.finished = True
        self.ruler.changed.emit()

    def _copies(self):
        r = self.ruler
        if not r.points or r.mode == "circle":
            return
        x, y = self.east.value(), self.north.value()
        az = math.atan2(x, y) % math.tau
        step = math.hypot(x, y)
        if not step:
            self.east.setFocus()
            return

        def moved(ring, n):
            result = []
            for lat, lon in ring:
                p = r.da.computeSpheroidProject(
                    QgsPointXY(lon, lat), step*n, az)
                result.append((p.y(), p.x()))
            return tuple(result)

        r.parts = tuple((moved(r.points, n),
                         tuple(moved(h, n) for h in r.holes))
                        for n in range(1, self.copies.value()+1))
        r.changed.emit()

    def _transform(self):
        points = self.ruler.points
        if not points:
            return
        da = self.ruler.da
        pivot = QgsPointXY(*reversed(points[self.vertex.value() - 1]))
        east, north = self.east.value(), self.north.value()
        distance = math.hypot(east, north)
        origin = da.computeSpheroidProject(
            pivot, distance, math.atan2(east, north) % math.tau
        ) if distance else pivot
        self._map(points, self.ruler.holes, pivot, origin,
                  self.scale.value(), math.radians(self.rotation.value()))

    def drag(self, start, index, target):
        mode = self.pointer.currentData()
        if mode not in ("move", "turn", "size"):
            return False
        points, holes = start
        pivot = index if mode == "move" else self.vertex.value() - 1
        da = self.ruler.da
        a = QgsPointXY(*reversed(points[pivot]))
        b = QgsPointXY(*reversed(points[index]))
        c = QgsPointXY(*reversed(target))
        offset = da.measureLine(a, b)
        if mode == "move":
            self._map(points, holes, a, c, 1, 0)
        elif offset > .01 and da.measureLine(a, c) > .01:
            scale = da.measureLine(a, c) / offset if mode == "size" else 1.
            turn = da.bearing(a, c) - da.bearing(a, b) if mode == "turn" else 0
            self._map(points, holes, a, a, scale, turn)
        return True

    def _map(self, points, holes, pivot, origin, scale, turn):
        da = self.ruler.da

        def transform(ring):
            result = []
            for lat, lon in ring:
                end = QgsPointXY(lon, lat)
                radius = da.measureLine(pivot, end) * scale
                point = origin
                if radius:
                    angle = da.bearing(pivot, end)
                    angle += turn
                    point = da.computeSpheroidProject(
                        origin, radius, angle % math.tau)
                result.append((point.y(), point.x()))
            return result

        self.ruler.points = transform(points)
        self.ruler.holes = tuple(tuple(transform(h)) for h in holes)
        self.ruler.changed.emit()


def parallel(line, distance):
    normals = []
    for a, b in zip(line, line[1:]):
        x, y = b.x() - a.x(), b.y() - a.y()
        length = math.hypot(x, y)
        if length < 1e-8:
            raise ValueError(tr("Ошибка геометрии или вырожденная фигура"))
        normals.append((-y / length, x / length))
    result = []
    for p, (a, b), (u, v) in zip(line, normals[:1]+normals,
                                 normals+normals[-1:]):
        denom = 1 + a*u + b*v
        if denom < .02:
            raise ValueError(tr("Ошибка геометрии или вырожденная фигура"))
        result.append(QgsPointXY(p.x() + distance*(a+u)/denom,
                                 p.y() + distance*(b+v)/denom))
    return result


def operate(da, points, mode, op, distance, holes=(), operand=None,
            extra=None):
    """Плоская операция в метрах относительно первой точки."""
    invalid = tr("Ошибка геометрии или вырожденная фигура")
    limit = tr("Уменьшите охват до 500 км")
    origin = QgsPointXY(*reversed(points[0]))

    def project(ring):
        local = []
        for lat, lon in ring:
            end = QgsPointXY(lon, lat)
            radius = da.measureLine(origin, end)
            if not math.isfinite(radius) or radius > 500000:
                raise ValueError(limit)
            az = da.bearing(origin, end) if radius else 0
            local.append(QgsPointXY(radius * math.sin(az),
                                    radius * math.cos(az)))
        return local

    def area(exterior, inner):
        rings = [exterior] + [project(h) for h in inner]
        return QgsGeometry.fromPolygonXY([r + r[:1] for r in rings])

    local = project(points)
    polygon = mode == "polygon"
    geom = area(local, holes) if polygon else QgsGeometry.fromPolylineXY(local)
    split = []
    if op == "repair":
        geom = geom.makeValid()
    if not geom.isGeosValid() or geom.isEmpty() or not geom.isSimple():
        raise ValueError(invalid)
    if op in ("check", "remember"):
        return points, holes
    if op == "repair":
        geom.removeDuplicateNodes()
    elif op == "parallel":
        geom = QgsGeometry.fromPolylineXY(parallel(local, distance))
    elif op == "arc":
        arc = QgsCircularString()
        arc.setPoints([QgsPoint(p) for p in local])
        if not arc.hasCurvedSegments() or len(local) != 3:
            raise ValueError(invalid)
        a, b, c = local
        det = b.x() * c.y() - b.y() * c.x()
        if abs(det) <= 1e-10 * max(a.sqrDist(b), a.sqrDist(c)):
            raise ValueError(invalid)
        geom = QgsGeometry(arc.curveToLine())
    elif op in ("union", "intersect", "subtract", "split"):
        if not operand:
            raise ValueError(tr("Сначала нарисуйте полигон A"))
        first = area(project(operand[0]), operand[1])
        if not first.isGeosValid():
            raise ValueError(invalid)
        action = {"union": first.combine, "intersect": first.intersection,
                  "subtract": first.difference}
        if op == "split":
            split = first.intersection(geom).asGeometryCollection()
            geom = first.difference(geom)
            if not split:
                raise ValueError(invalid)
        else:
            geom = action[op](geom)
    elif op == "simplify":
        geom = geom.simplify(distance)
    elif op == "smooth":
        geom = geom.smooth(1)
    elif op in ("buffer", "corridor"):
        geom = geom.buffer(distance / 2 if op == "corridor" else distance, 32)
        polygon = True
    else:
        raise ValueError(invalid)
    if geom.isEmpty() or not geom.isGeosValid() or not geom.isSimple():
        raise ValueError(invalid)
    if geom.isMultipart():
        pieces = geom.asGeometryCollection()
        geom, split = pieces[0], pieces[1:] + split
    if split and extra is None:
        raise ValueError(tr("Для результата нужны несколько контуров"))

    def geographic(coords):
        result = []
        for coord in coords:
            radius = math.hypot(coord.x(), coord.y())
            if not math.isfinite(radius) or radius > 500000:
                raise ValueError(limit)
            az = math.atan2(coord.x(), coord.y()) % math.tau
            point = da.computeSpheroidProject(origin, radius, az)
            result.append((point.y(), point.x()))
        return result

    if polygon:
        from qgis.core import QgsWkbTypes
        if QgsWkbTypes.displayString(geom.wkbType()) != "Polygon":
            raise ValueError(invalid)
        for piece in split:
            if QgsWkbTypes.displayString(piece.wkbType()) != "Polygon":
                raise ValueError(invalid)
            part = piece.asPolygon()
            extra.append((tuple(geographic(part[0][:-1])), tuple(
                tuple(geographic(h[:-1])) for h in part[1:])))
        rings = geom.asPolygon()
        return geographic(rings[0][:-1]), tuple(
            tuple(geographic(h[:-1])) for h in rings[1:])
    return geographic(geom.asPolyline()), ()


class History:
    """История точек одной открытой формы, до 64 шагов."""

    def __init__(self, parent, ruler, restore=None):
        self.ruler = ruler
        self.restore = restore
        self.panel = None
        self.undo = QPushButton(tr("Отменить действие"), parent)
        self.redo = QPushButton(tr("Повторить действие"), parent)
        self.undo.setShortcut("Ctrl+Z")
        self.redo.setShortcut("Ctrl+Y")
        self.undo.clicked.connect(lambda: self._step(False))
        self.redo.clicked.connect(lambda: self._step(True))
        row = QHBoxLayout()
        row.addWidget(self.undo)
        row.addWidget(self.redo)
        self.row = row
        self.dragging = False
        self.past = []
        self.future = []
        self.reset_history()
        ruler.changed.connect(self.record)

    def _state(self):
        r = self.ruler
        return (r.mode, tuple(r.points), tuple(r.alts), r.finished,
                r.holes, r.parts, self.panel.state() if self.panel else None)

    def reset_history(self):
        self.past.clear()
        self.future.clear()
        self.current = self._state()
        self._buttons()

    def _buttons(self):
        self.undo.setEnabled(bool(self.past))
        self.redo.setEnabled(bool(self.future))

    def record(self):
        if self.dragging:
            return
        state = self._state()
        if state != self.current:
            self.past.append(self.current)
            del self.past[:-64]
            self.future.clear()
            self.current = state
            self._buttons()

    def _step(self, redo):
        src, dst = (self.future, self.past) if redo else (
            self.past, self.future)
        if not src or self.dragging:
            return
        dst.append(self.current)
        self.current = src.pop()
        (mode, points, alts, finished, self.ruler.holes,
         self.ruler.parts, model) = self.current
        self.ruler.mode = mode
        self.ruler.points = list(points)
        self.ruler.alts = list(alts)
        self.ruler.finished = finished
        if self.panel and model:
            self.dragging = True
            self.panel.restore_state(model)
            self.dragging = False
        if self.restore:
            self.restore(mode)
        self._buttons()
        self.ruler.changed.emit()
