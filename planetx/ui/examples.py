# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Создание примеров по точке на Земле."""
from qgis.PyQt.QtWidgets import (QComboBox, QDialog, QDialogButtonBox,
                                 QFormLayout, QMessageBox, QSpinBox)
from ..core import examples
from ..i18n import tr
from ..qt_compat import enum


def create(window, lat, lon):
    title = tr("Примеры моделей")
    if not -85 <= lat <= 85:
        message = tr("Выберите точку между 85° ю. ш. и 85° с. ш.")
        QMessageBox.information(window, title, message)
        return
    dialog = QDialog(window)
    dialog.setWindowTitle(title)
    form = QFormLayout(dialog)
    names = [tr("Учебный участок"),
             tr("Мост и съезд"),
             tr("Плотина и канал"),
             tr("Карьер и россыпь"),
             tr("Автодорожный мост"),
             tr("Петлевой съезд"),
             tr("Карьер с уступами"),
             tr("Грунтовая плотина"),
             tr("Золотая россыпь"),
             tr("Открытый канал")]
    scene = QComboBox(dialog)
    scene.addItems(names)
    scene.setCurrentIndex(1)
    form.addRow(scene)
    variant = QSpinBox(dialog)
    variant.setRange(1, 16)
    scene.currentIndexChanged.connect(lambda i: variant.setEnabled(i > 0))
    form.addRow(tr("Вариант"), variant)
    angle = QSpinBox(dialog)
    angle.setRange(-180, 180)
    form.addRow(tr("По часовой стрелке, °"), angle)
    buttons = QDialogButtonBox(dialog)
    buttons.setStandardButtons(enum(QDialogButtonBox, "StandardButton", "Ok")
                               | enum(QDialogButtonBox, "StandardButton",
                                      "Cancel"))
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    form.addRow(buttons)
    try:
        if not dialog.exec():
            return
        tree = examples.make(lat, lon, names, scene.currentIndex(),
                             variant.value(), angle.value())
        key = window.myplaces.import_tree(tree, body="earth")
        if key is not None:
            window.panel.select_place(key)
            window._fly_to(lat, lon, 780.0, 0.0, 35.0)
    finally:
        dialog.deleteLater()
