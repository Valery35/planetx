# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Параметры модели для новой и сохранённой метки."""
from qgis.PyQt.QtWidgets import (QComboBox, QDoubleSpinBox, QFormLayout,
                                 QLabel, QSpinBox, QWidget)

from ..core import works
from ..core.solids import KINDS as BASE, decode
from .works import height_labels, Works
from ..i18n import tr

KINDS = BASE + works.TYPES


class SolidPanel(QWidget):
    def __init__(self, parent, changed, shape=None):
        super().__init__(parent)
        self.history = parent.history
        self.history.panel = self

        self.ruler = None
        self.owner = parent
        def update_model(*args):
            self._refresh()
            changed()
            self.history.record()

        self.changed_model = update_model
        self.form = QFormLayout(self)
        self.choice = QComboBox(self)
        self.form.addRow(tr("Объёмный объект"), self.choice)
        self.tall = QDoubleSpinBox(self)
        self.tall.setRange(-10000, 100000)
        self.tall.setValue(shape.height if shape and shape.model else 9.)
        self.form.addRow(tr("Высота объекта, м"), self.tall)
        self.rise = QDoubleSpinBox(self)
        self.rise.setRange(.01, 10000)
        self.profile = QLabel(self)
        self.form.addRow(self.profile, self.rise)
        self.az = QDoubleSpinBox(self)
        self.az.setRange(0, 360)
        self.bearing = QLabel(self)
        self.form.addRow(self.bearing, self.az)
        self.floors = QSpinBox(self)
        self.floors.setRange(1, 300)
        self.form.addRow(tr("Этажей"), self.floors)
        kind, rise, az, floors = decode(shape.model if shape else "")
        self.choice.addItems([
            tr("Без модели"), tr("Плоская крыша / призма"),
            tr("Двускатная крыша"), tr("Вальмовая крыша"),
            tr("Односкатная крыша"), tr("Мансардная крыша"),
            tr("Пирамида"), tr("Конус"), tr("Сфера"),
            tr("Наклонная площадка"), tr("Стена"),
            tr("Трубопровод"), tr("Мачта")])
        self.choice.addItems(
            [
                tr("Мост / съезд"),
                tr("Грунтовая плотина"),
                tr("Карьер"),
                tr("Золотая россыпь"),
                tr("Открытый канал"),
            ]
        )
        values = works.DEFAULT
        section = works.read(shape.model if shape else "")
        if section:
            kind, values = section
        self.section = Works(self, values, update_model)
        self.form.addRow(self.section)
        self.choice.setCurrentIndex(KINDS.index(kind))
        self.rise.setValue(rise)
        self.az.setValue(az)
        self.floors.setValue(floors if kind else 3)
        self.choice.currentIndexChanged.connect(self._select)
        for spin in (self.tall, self.rise, self.az):
            spin.valueChanged.connect(lambda *_: update_model())
        self.floors.valueChanged.connect(
            lambda n: self.tall.setValue(n * 3.))
        self._rows()
        self.history.reset_history()

    def state(self):
        return (self.choice.currentIndex(), self.floors.value(),
                self.tall.value(), self.rise.value(), self.az.value(),
                self.section.state())

    def restore_state(self, state):
        i, floors, height, rise, az, section = state
        self.choice.setCurrentIndex(i)
        self.floors.setValue(floors)
        self.tall.setValue(height)
        self.rise.setValue(rise)
        self.az.setValue(az)
        self.section.restore(section)
        self._refresh()

    def _refresh(self):
        if self.ruler is None:
            return
        kind = KINDS[self.choice.currentIndex()]
        shape = self.ruler.shape(rubber=False)
        self.section.refresh(
            kind, self.tall.value(), shape.points if shape else []
        )
        if hasattr(self.owner, "save") and hasattr(
            self.owner.save, "setEnabled"
        ):
            self.owner.save.setEnabled(
                shape is not None and self.section.valid
            )
        if hasattr(self.owner, "model_ok"):
            self.owner.model_ok.setEnabled(self.section.valid)

    def sync(self, ruler):
        self.ruler = ruler
        allowed = {0, 12} if ruler.mode == "point" else (
            {0, 10, 11} if ruler.mode == "path" else
            {0, 1, 9} if ruler.holes or len(ruler.points) > 256 else
            set(range(10)))
        if not ruler.holes and not ruler.parts and len(ruler.points) <= 256:
            if ruler.mode == "path":
                allowed.update((13, 14, 16, 17))
            elif ruler.mode == "polygon":
                allowed.add(15)
        for i in range(len(KINDS)):
            self.choice.model().item(i).setEnabled(i in allowed)
        if self.choice.currentIndex() not in allowed:
            self.choice.setCurrentIndex(0)
        self._refresh()
        self.choice.setToolTip(
            tr("Для вырезов доступна плоская крыша") if ruler.holes else "")

    def _select(self, index):
        self._rows()
        self.changed_model()

    def _rows(self):
        i = self.choice.currentIndex()
        label = (
            height_labels()[i - len(BASE)]
            if i >= len(BASE)
            else tr("Высота объекта, м")
        )
        self.form.labelForField(self.tall).setText(label)
        self.section.setVisible(i >= len(BASE))
        self.profile.setText(tr("Уклон площадки, %") if i == 9 else
                             tr("Радиус сечения, м") if i >= 11 else
                             tr("Подъём крыши, м"))
        self.bearing.setText(tr("Направление подъёма, °") if i == 9
                             else tr("Азимут конька, °"))
        for box, show in ((self.tall, i > 0), (self.floors, 1 <= i <= 5),
                          (self.rise, i in (2, 3, 4, 5, 9, 11, 12)),
                          (self.az, i in (2, 3, 4, 5, 9))):
            self.form.labelForField(box).setVisible(show)
            box.setVisible(show)

    def apply_to(self, shape):
        i = self.choice.currentIndex()
        if not i or shape is None:
            return shape._replace(model="") if shape and shape.model else shape
        if shape.kind == "line" and i < 10:
            return shape
        if i >= len(BASE):
            if shape.kind != ("polygon" if i == 15 else "line"):
                return shape
            return shape._replace(
                model=works.encode(KINDS[i], self.section.state()),
                extrude=True,
                height=self.tall.value(),
                mode="relativeToGround",
            )
        text = "{}|{}|{}|{}".format(KINDS[i], self.rise.value(),
                                    self.az.value(), self.floors.value())
        return shape._replace(model=text, extrude=True,
                              height=self.tall.value(),
                              mode="relativeToGround")
