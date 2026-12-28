# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Новая метка, путь или многоугольник в «Мои метки», как в Google Earth.

Точки ставит тот же механизм, что у линейки (ui/measure.py): щелчок
по глобусу добавляет точку, перетаскивание двигает Землю, за курсором
тянется резинка. Окно задаёт название, цвет и толщину.
"""
from qgis.gui import QgsColorButton
from qgis.PyQt.QtCore import pyqtSignal
from qgis.PyQt.QtGui import QColor
from qgis.PyQt.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QTabBar,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..i18n import tr
from ..qt_compat import enum
from .solid import SolidPanel
from .precision import History, Precision
from .instructions import Command
from .myplaces import DEFAULT_COLOR, DEFAULT_FILL, DEFAULT_WIDTH

MODES = ("point", "path", "polygon", "circle")


def _rgba(color):
    return (color.red(), color.green(), color.blue(), color.alpha())


class PlaceDialog(QDialog):
    """Окно «Новая метка». Сигнал save_requested - кнопка «Сохранить»."""

    save_requested = pyqtSignal()
    style_changed = pyqtSignal()

    def __init__(self, ruler, namer=None, parent=None):
        super().__init__(parent)
        self.ruler = ruler
        # namer(вид) - название новой метки с номером, как «Моя метка 3».
        self.namer = namer
        self.auto_name = ""
        # Заливка метки, форму которой правят, иначе None.
        self.setWindowTitle(tr("Новая метка"))
        self.setModal(False)
        self.tabs = QTabBar(self)
        for title in (tr("Метка"), tr("Путь"), tr("Многоугольник"),
                      tr("Круг")):
            self.tabs.addTab(title)
        self.tabs.currentChanged.connect(self._mode)
        self.hint = QLabel(self)
        self.hint.setWordWrap(True)
        self.name = QLineEdit(self)
        self.name.setPlaceholderText(tr("Без названия"))
        self.name.setToolTip(tr(
            "Название в «Моих метках» и подпись точки на глобусе."))
        self.color = QgsColorButton(self)
        self.color.setAllowOpacity(True)
        self.color.setToolTip(tr(
            "Цвет линии и контура. Заливка многоугольника того же цвета, "
            "полупрозрачная."))
        self.color.colorChanged.connect(self.style_changed)
        self.line_width = QDoubleSpinBox(self)
        self.line_width.setRange(1.0, 10.0)
        self.line_width.setSingleStep(0.5)
        self.line_width.setValue(DEFAULT_WIDTH)
        self.line_width.setToolTip(tr(
            "Толщина линии и контура в пикселях экрана. От масштаба "
            "не зависит."))
        self.line_width.valueChanged.connect(self.style_changed)
        form = QFormLayout()
        form.addRow(tr("Название"), self.name)
        form.addRow(tr("Цвет"), self.color)
        form.addRow(tr("Толщина"), self.line_width)
        self.save = QPushButton(tr("Сохранить"), self)
        self.save.setToolTip(tr("Записать объект в «Мои метки»."))
        clear = QPushButton(tr("Очистить"), self)
        clear.setToolTip(tr("Убрать поставленные точки."))
        buttons = QDialogButtonBox(self)
        role = enum(QDialogButtonBox, "ButtonRole", "ActionRole")
        buttons.addButton(self.save, role)
        buttons.addButton(clear, role)
        self.save.setAutoDefault(False)
        clear.setAutoDefault(False)
        self.save.clicked.connect(self.save_requested)
        clear.clicked.connect(self.ruler.clear)
        layout = QVBoxLayout(self)
        layout.addWidget(self.tabs)
        self.history = History(self, self.ruler, self._restore_mode)
        layout.addLayout(self.history.row)
        layout.addWidget(self.hint)
        pages = QTabWidget(self)
        layout.addWidget(pages, 1)
        self.precision = Precision(self)
        self.solid = SolidPanel(self, self.style_changed.emit)
        self.command = Command(self)
        model = QWidget(self)
        column = QVBoxLayout(model)
        column.addWidget(self.command)
        column.addWidget(self.solid)
        column.addStretch(1)
        style = QWidget(self)
        style.setLayout(form)
        for widget, title in (
            (model, tr("Модель")),
            (self.precision, tr("Вершины")),
            (style, tr("Оформление")),
        ):
            scroll = QScrollArea(pages)
            scroll.setWidgetResizable(True)
            scroll.setWidget(widget)
            pages.addTab(scroll, title)
        self.resize(510, 680)
        layout.addWidget(buttons)
        self.ruler.changed.connect(self._update)
        self._mode(0)
        self.history.reset_history()

    def _restore_mode(self, mode):
        self._set_tab(mode)
        self.reset_name()

    def set_mode(self, mode):
        """Вкладка вида объекта - пункт меню значка «Новая метка»."""
        if mode in MODES:
            self.tabs.setCurrentIndex(MODES.index(mode))

    def _mode(self, index):
        mode = MODES[index]
        default = DEFAULT_COLOR[{"path": "line", "circle": "polygon"}
                                .get(mode, mode)]
        self.color.setColor(QColor(*default))
        self.ruler.set_mode(mode)
        self.reset_name()

    def reset_name(self):
        """Название с номером для нового объекта. Своё название,
        введённое вручную, сменой вида не затирается."""
        if self.namer is None:
            return
        text = self.name.text().strip()
        if text and text != self.auto_name:
            return
        self.auto_name = self.namer(MODES[self.tabs.currentIndex()])
        self.name.setText(self.auto_name)

    def to_polygon(self):
        """Путь замкнули щелчком по первой точке: вкладка
        «Многоугольник» с теми же точками."""
        self._set_tab("polygon")
        self.ruler.mode = "polygon"
        self.reset_name()
        self.ruler.changed.emit()

    def _set_tab(self, mode):
        """Сменить вкладку, не трогая поставленные точки."""
        self.tabs.blockSignals(True)
        self.tabs.setCurrentIndex(MODES.index(mode))
        self.tabs.blockSignals(False)

    def _update(self):
        self.solid.sync(self.ruler)
        hints = {
            "point": tr("Щелчок по глобусу ставит метку. Метка "
                        "перетаскивается мышью."),
            "path": tr("Щелчками по глобусу отметьте точки пути. "
                       "Щелчок по последней точке завершает путь, "
                       "по первой - замыкает фигуру."),
            "polygon": tr("Щелчками по глобусу отметьте вершины "
                          "многоугольника. Щелчок по первой вершине "
                          "завершает рисование."),
            "circle": tr("Первый щелчок по глобусу ставит центр круга, "
                         "второй - точку окружности. Обе точки "
                         "перетаскиваются мышью. Круг сохраняется "
                         "многоугольником.")}
        text = hints[self.ruler.mode]
        if self.ruler.finished:
            text = tr("Вершины перетаскиваются мышью. Кружок в середине "
                      "отрезка ставит новую вершину. Правая кнопка "
                      "открывает меню.")
        self.hint.setText(text)
        self.save.setEnabled(self.ruler.shape(rubber=False) is not None
                             and self.solid.section.valid)

    def style(self):
        """Цвет, толщина и заливка для фигуры."""
        color = _rgba(self.color.color())
        fill = (color[0], color[1], color[2], DEFAULT_FILL[3])
        return {"color": color, "width": self.line_width.value(), "fill": fill}

    def parts(self, shape):
        return [shape._replace(points=list(pts), holes=holes or None,
                               name="{} · {}".format(shape.name, i))
                for i, (pts, holes) in enumerate(self.ruler.parts, 2)]

    def shape(self, rubber=True):
        shape = self.ruler.shape(rubber=rubber, name=self.name.text().strip(),
                                 **self.style())
        return self.solid.apply_to(shape)
