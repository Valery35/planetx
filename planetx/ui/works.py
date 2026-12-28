# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Размеры, профиль и предварительный расчёт по оси метки."""

from qgis.PyQt.QtCore import QPointF
from qgis.PyQt.QtGui import QColor, QPainter, QPen, QPolygonF
from qgis.PyQt.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from ..core import works
from ..i18n import tr

ROWS = {
    "bridge": (0, 1, 2, 3),
    "dam": (0, 4, 5),
    "pit": (4, 6, 7, 10),
    "placer": (0, 1, 8, 9, 10),
    "channel": (0, 4, 5, 11, 10),
}


def height_labels():
    return (
        tr("Высота в начале, м"),
        tr("Превышение гребня, м"),
        tr("Глубина карьера, м"),
        tr("Мощность в начале, м"),
        tr("Высота борта, м"),
    )


def labels():
    return (
        tr("Ширина, м"),
        tr("Высота в конце, м"),
        tr("Толщина пролётного строения, м"),
        tr("Макс. пролёт, м (0 без опор)"),
        tr("Левый откос Г/В"),
        tr("Правый откос Г/В"),
        tr("Число уступов"),
        tr("Ширина бермы, м"),
        tr("Мощность торфов, м"),
        tr("Содержание золота, г/м³"),
        tr("Приподнять для просмотра"),
        tr("Уклон дна, ‰"),
        tr("Шероховатость n"),
        tr("Глубина воды, м"),
        tr("Заданный расход, м³/с"),
        tr("Найти глубину"),
        tr("Эффективная длина, м"),
        tr("Полный напор, м"),
        tr("Коэффициент C, м½/с"),
    )


class Profile(QWidget):
    """Схема поперечного сечения или продольного профиля."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setFixedHeight(68)
        self.line = []
        self.water = []

    def paintEvent(self, event):
        if not self.line:
            return
        painter = QPainter(self)
        try:
            painter.fillRect(self.rect(), QColor("#132a3b"))
            xs, ys = zip(*self.line)
            x, y = min(xs), min(ys)
            dx = (self.width() - 20) / max(max(xs) - x, 0.001)
            dy = (self.height() - 16) / max(max(ys) - y, 0.001)

            def path(points):
                return QPolygonF(
                    [
                        QPointF(
                            10 + dx * (a - x),
                            self.height() - 8 - dy * (b - y),
                        )
                        for a, b in points
                    ]
                )

            if self.water:
                painter.setBrush(QColor("#226a90"))
                painter.setPen(QPen(QColor("#55d8ed"), 1))
                painter.drawPolygon(path(self.water))
            painter.setPen(QPen(QColor("#ffcb77"), 2))
            painter.drawPolyline(path(self.line))
        finally:
            painter.end()


class Works(QWidget):
    def __init__(self, parent, values, callback):
        super().__init__(parent)
        self.tabs = QTabWidget(self)
        self.cards = [QWidget(), QWidget()]
        self.forms = [QFormLayout(card) for card in self.cards]
        self.tabs.addTab(self.cards[0], tr("Модель"))
        self.tabs.addTab(self.cards[1], tr("Вода"))
        self.inputs = []
        self.labels = []
        self.valid = True
        names = labels()
        for i, value in enumerate(values):
            label = QLabel(names[i], self)
            label.setWordWrap(True)
            if i in (10, 15):
                box = QCheckBox(self)
                box.setChecked(bool(value))
                box.toggled.connect(callback)
            else:
                box = QSpinBox(self) if i == 6 else QDoubleSpinBox(self)
                if i != 6:
                    box.setDecimals(6 if i == 12 else 3)
                    box.setSingleStep(0.001 if i == 12 else 0.1)
                box.setRange(works.MINIMUM[i], works.MAXIMUM[i])
                box.setValue(value)
                box.valueChanged.connect(callback)
            self.inputs.append(box)
            self.labels.append(label)
            self.forms[int(i >= 12)].addRow(label, box)
        warning = QLabel(
            tr("Эскиз без подпора и затопления. Паводок не рассчитывается.")
        )
        warning.setWordWrap(True)
        self.forms[1].addRow(warning)
        self.graph = Profile(self)
        self.summary = QLabel(self)
        self.summary.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.tabs)
        layout.addWidget(self.graph)
        layout.addWidget(self.summary)

    def state(self):
        return tuple(
            int(b.isChecked()) if i in (10, 15) else b.value()
            for i, b in enumerate(self.inputs)
        )

    def restore(self, values):
        for i, (box, value) in enumerate(zip(self.inputs, values)):
            if i in (10, 15):
                box.setChecked(bool(value))
            else:
                box.setValue(value)

    def refresh(self, kind, height, points):
        self.valid = True
        self.setVisible(kind in ROWS)
        if kind not in ROWS:
            return
        v = self.state()
        active = list(ROWS[kind])
        if kind == "dam":
            active += [16, 17, 18]
        if kind == "channel":
            active += [12, 15, 14 if v[15] else 13]
        if kind in ("dam", "channel"):
            if self.tabs.count() == 1:
                self.tabs.addTab(self.cards[1], tr("Вода"))
        elif self.tabs.count() > 1:
            self.tabs.removeTab(1)
        names = labels()
        widths = {
            "dam": tr("Ширина гребня, м"),
            "channel": tr("Ширина по дну, м"),
            "placer": tr("Ширина песков, м"),
        }
        self.labels[0].setText(widths.get(kind, names[0]))
        self.labels[1].setText(
            tr("Мощность в конце, м") if kind == "placer" else names[1]
        )
        self.labels[4].setText(
            tr("Заложение откоса Г/В") if kind == "pit" else names[4]
        )
        for i, box in enumerate(self.inputs):
            box.setVisible(i in active)
            self.labels[i].setVisible(i in active)
        self.graph.water = []
        self.graph.line = []
        self.graph.update()
        try:
            layout = works.layout(points, kind, height, v)
        except ValueError:
            self.valid = False
            self.summary.setText(
                tr("Проверьте контур, повороты и размеры.")
            )
            return
        xy, normal, stations = layout[:3]
        length = stations[-1]
        w, end, slab, span, left, right, count, berm = v[:8]
        h = height
        text = []

        def show(key, number):
            text.append(key + "  " + format(number, ".3f"))

        if kind != "pit":
            show(tr("Длина оси, м"), length)
        if kind == "bridge":
            import math

            self.graph.line = [
                (0, h),
                (length, end),
                (length, end - slab),
                (0, h - slab),
                (0, h),
            ]
            if span:
                show(
                    tr("Длина пролёта, м"),
                    length / math.ceil(length / span),
                )
        elif kind == "pit":
            inset = h * left + berm * (count - 1)
            floor = xy + normal * inset
            area = sum(
                a[0] * b[1] - a[1] * b[0]
                for a, b in zip(floor, list(floor[1:]) + [floor[0]])
            )
            show(tr("Высота уступа, м"), h / count)
            show(tr("Отступ до дна, м"), inset)
            show(tr("Площадь дна, м²"), abs(area) / 2)
            self.graph.line = [(0, 0)]
            for j in range(1, count + 1):
                d = j * h / count
                x = left * d + (j - 1) * berm
                self.graph.line.append((x, -d))
                if j < count:
                    self.graph.line.append((x + berm, -d))
        elif kind == "placer":
            self.graph.line = [
                (0, 0),
                (length, 0),
                (length, -end),
                (0, -h),
                (0, 0),
            ]
            volume = length * w * (h + end) / 2
            show(tr("Объём песков, м³"), volume)
            if v[9]:
                show(tr("Масса золота, кг"), volume * v[9] / 1000)
            text.append(
                tr(
                    "Без извлечения. Запасы не оцениваются."
                )
            )
        elif kind == "dam":
            self.graph.line = [
                (-left * h, 0),
                (0, h),
                (w, h),
                (w + right * h, 0),
            ]
            q = works.spill(length, v)
            if q is None:
                text.append(
                    tr(
                        "Задайте C в СИ и длину в пределах оси."
                    )
                )
            else:
                show(tr("Расход, м³/с"), q)
        else:
            self.graph.line = [
                (-left * h, h),
                (0, 0),
                (w, 0),
                (w + right * h, h),
            ]
            result = works.flow(h, v)
            if result:
                d = result[1]
                self.graph.water = [
                    (-left * d, d),
                    (0, 0),
                    (w, 0),
                    (w + right * d, d),
                ]
                for label, value in zip(
                    (
                        tr("Расход, м³/с"),
                        tr("Нормальная глубина, м"),
                        tr("Площадь сечения, м²"),
                        tr("Средняя скорость, м/с"),
                        tr("Число Фруда"),
                        tr("Запас до бровки, м"),
                    ),
                    result,
                ):
                    show(label, value)
            elif v[11] and v[12]:
                full = list(v)
                full[13], full[15] = h, 0
                show(tr("Расход до бровки, м³/с"), works.flow(h, full)[0])
                text.append(
                    tr(
                        "Значение вне диапазона до бровки."
                    )
                )
            else:
                text.append(
                    tr("Уклон и шероховатость должны быть положительными.")
                )
        self.summary.setText("   ·   ".join(text))
