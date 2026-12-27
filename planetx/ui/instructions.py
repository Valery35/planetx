# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Построение по короткому описанию относительно точки на глобусе."""
import re

from qgis.PyQt.QtWidgets import (QHBoxLayout, QLabel, QLineEdit,
                                 QPushButton, QVBoxLayout, QWidget)

from ..core.solids import KINDS
from ..i18n import tr
from .precision import construct

COMMANDS = (
    ("дом building house здание", "rectangle", "flat", 3),
    ("куб cube", "rectangle", "flat", 1),
    ("сфера sphere шар", "circle", "sphere", 1),
    ("цилиндр cylinder", "circle", "flat", 2),
    ("конус cone", "circle", "cone", 2),
    ("пирамида pyramid", "rectangle", "pyramid", 3),
    ("мачта mast", "point", "mast", 2),
    ("круг circle", "circle", "", 1),
    ("прямоугольник rectangle", "rectangle", "", 2),
    ("эллипс ellipse", "ellipse", "", 2),
    ("сектор sector", "sector", "", 3),
    ("отрезок segment", "segment", "", 2),
    ("стена wall", "segment", "wall", 3),
    ("труба pipe", "segment", "pipe", 4),
)
ROOFS = {"двускатная": "gabled", "gable": "gabled", "hip": "hipped",
         "вальмовая": "hipped", "односкатная": "skillion",
         "shed": "skillion", "мансардная": "mansard", "mansard": "mansard"}


def parse_command(text):
    tokens = re.split(r"[\s×хx*]+", text.strip().lower().replace(",", "."))
    for names, figure, kind, count in COMMANDS:
        if tokens[0] in names.split():
            break
    else:
        raise ValueError(text)
    roof = len(tokens) == 7 and names.startswith("дом")
    if roof:
        kind = ROOFS.get(tokens[4])
        if not kind:
            raise ValueError(text)
        del tokens[4]
    if len(tokens) != count + 1 + (2 if roof else 0):
        raise ValueError(text)
    args = [float(t) for t in tokens[1:]]
    if any(not 0.01 <= v <= 10000 for i, v in enumerate(args)
           if i != (4 if roof else 1 if figure in ("segment", "sector")
                    else -1)):
        raise ValueError(text)
    length = args[0]
    width = args[1] if figure == "rectangle" and count > 1 else length
    if figure == "ellipse":
        width = args[1]
    az = args[1] if figure in ("segment", "sector") else 0.
    sweep = args[2] if figure == "sector" else 90.
    ridge = args[-1] if roof else 90.
    if not (0 <= az <= 360 and sweep < 360 and 0 <= ridge <= 360):
        raise ValueError(text)
    height = (2 * length if kind == "sphere" else
              args[1] if figure == "circle" and count == 2 else
              args[2] if count >= 3 else length)
    rise = (args[3] if roof or kind == "pipe" else
            args[1] if kind == "mast" else 3.)
    return figure, length, width, az, sweep, kind, height, rise, ridge


class Command(QWidget):
    def __init__(self, dialog):
        super().__init__(dialog)
        self.dialog = dialog
        self.text = QLineEdit()
        self.text.setPlaceholderText(tr("Дом 40×15×9 двускатная 3 90"))
        self.text.setToolTip(tr("Круг 50 · Куб 20 · Мачта 30 0,5") + "\n" +
                             tr("Дом 40×15×9 · Сектор 100 90 60"))
        button = QPushButton(tr("Создать по описанию"))
        button.setAutoDefault(False)
        button.clicked.connect(self.preview)
        self.text.returnPressed.connect(self.preview)
        self.error = QLabel()
        self.error.hide()
        row = QHBoxLayout()
        row.addWidget(self.text)
        row.addWidget(button)
        layout = QVBoxLayout(self)
        layout.addLayout(row)
        layout.addWidget(self.error)

    def preview(self):
        d = self.dialog
        r = d.ruler
        self.error.show()
        if len(r.points) != 1:
            self.error.setText(tr("Нужна одна опорная точка"))
            return
        try:
            fig, a, b, az, sweep, kind, height, rise, ridge = parse_command(
                self.text.text())
        except ValueError:
            self.error.setText(tr("Проверьте команду и размеры"))
            return
        self.error.hide()
        d.history.dragging = True
        if fig != "point":
            r.points = construct(r.da, r.points[0], fig, a, b, az, sweep)
        r.mode = {"point": "point", "segment": "path"}.get(fig, "polygon")
        r.holes = ()
        r.alts = [None] * len(r.points)
        r.finished = True
        d._set_tab(r.mode)
        d.reset_name()
        r.changed.emit()
        d.solid.choice.setCurrentIndex(KINDS.index(kind))
        d.solid.floors.setValue(max(1, round(height / 3)))
        d.solid.tall.setValue(height)
        d.solid.rise.setValue(rise)
        d.solid.az.setValue(ridge)
        d.history.dragging = False
        d.history.record()
