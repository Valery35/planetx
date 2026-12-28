# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Окно свойств метки из «Моих меток», как «Свойства» Google Earth.

Название, описание, цвет и толщина линии, заливка многоугольника,
подъём над землёй с ползунком «Поверхность земли - Космос», стена
до земли и вид метки, как вкладка «Вид» Google Earth. Вид - точка
взгляда, расстояние, азимут и наклон, по нему идут перелёт к метке
и тур. Окно немодальное, вид глобуса можно крутить, пока оно
открыто. Каждая правка сразу уходит сигналом changed как объект для
предпросмотра. Записывает значения окно глобуса через MyPlaces.update
по кнопке «OK», «Отмена» возвращает прежний вид. Решение автора
от 29 сентября 2026 года.
"""
import math

from qgis.core import QgsApplication
from qgis.gui import QgsColorButton
from qgis.PyQt.QtCore import (QDateTime, QPointF, QRectF, Qt,
                              pyqtSignal)
from qgis.PyQt.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from qgis.PyQt.QtWidgets import (QCheckBox, QComboBox, QDateTimeEdit,
                                 QDialog, QDialogButtonBox,
                                 QDoubleSpinBox, QFormLayout, QGroupBox,
                                 QHBoxLayout, QLabel, QLineEdit,
                                 QPlainTextEdit, QPushButton, QSlider,
                                 QTableWidget, QTableWidgetItem,
                                 QVBoxLayout, QWidget)

from ..core import icons, lookat, region, tour, when
from ..core.features import (ABSOLUTE, CLAMP, MAX_HEIGHT, RELATIVE,
                             RELATIVE_FLOOR, SEAFLOOR, altitude_mode,
                             has_alts, height_share, share_height,
                             uses_height)
from ..core.flight import lon_span, wrap_lon
from ..i18n import tr
from ..qt_compat import enum
from ..render.labels import svg_file
from . import regionfield
from .myplaces import DEFAULT_FILL, data_text, label_text

# Цвет подписи по умолчанию - белый, как у надписи метки на глобусе
# (render.labels, класс «mark»). Такой цвет в файл не пишется.
LABEL_COLOR = (255, 255, 255, 245)
# Размеры значка и подписи - доли обычного, как scale KML. 0 - нет.
SCALE_MAX = 4.0
SCALE_STEP = 0.25

SLIDER_STEPS = 1000  # делений ползунка высоты
# Наименьшая абсолютная высота, м: дно Марианского жёлоба около -11 км.
MIN_ALTITUDE = -11000.0


def _rgba(color):
    return (color.red(), color.green(), color.blue(), color.alpha())


def _color_text(rgba):
    return ",".join(str(int(c)) for c in rgba)


def icon_names():
    """Названия значков core.icons для списка."""
    return {"dot": tr("Кружок"), "pushpin": tr("Кнопка"), "flag": tr("Флаг"),
            "info": tr("Справка"), "camera": tr("Фотоаппарат"),
            "house": tr("Дом"), "peak": tr("Вершина"), "tree": tr("Лес"),
            "water": tr("Вода"), "survey": tr("Геодезический пункт"),
            "quarry": tr("Карьер"), "hiker": tr("Пеший маршрут"),
            "camp": tr("Лагерь"), "car": tr("Автомобиль"),
            "bus": tr("Автобус"), "rail": tr("Железная дорога"),
            "tram": tr("Трамвай"), "airport": tr("Аэропорт"),
            "ship": tr("Судно"), "fuel": tr("Заправка"),
            "parking": tr("Стоянка"), "hospital": tr("Больница"),
            "pharmacy": tr("Аптека"), "school": tr("Школа"),
            "church": tr("Храм"), "museum": tr("Музей"),
            "hotel": tr("Гостиница"), "food": tr("Ресторан"),
            "cafe": tr("Кафе"), "shop": tr("Магазин"),
            "police": tr("Полиция"), "fire": tr("Пожарная часть"),
            "post": tr("Почта"), "ski": tr("Горные лыжи"),
            "swim": tr("Купание")}


def icon_image(icon, color, size=20):
    """QIcon значка icon цвета color для списков."""
    pixmap = QPixmap(size, size)
    pixmap.fill(QColor(0, 0, 0, 0))
    painter = QPainter(pixmap)
    painter.setRenderHint(enum(QPainter, "RenderHint", "Antialiasing"))
    # У кружка и значка-картинки своего SVG нет, в списке они кружком.
    svg = icons.svg(icon)
    path = svg_file(svg) if svg else None
    image = None
    if path is not None:
        image, _ = QgsApplication.svgCache().svgAsImage(
            path, size - 2.0, QColor(*color), QColor(40, 30, 0, 230), 1.0,
            1.0)
    if image is not None and not image.isNull():
        painter.drawImage(QPointF((size - image.width()) / 2.0,
                                  (size - image.height()) / 2.0), image)
    else:
        painter.setPen(QPen(QColor(60, 40, 0, 230), 1.2))
        painter.setBrush(QColor(*color))
        painter.drawEllipse(QRectF(size * 0.25, size * 0.25, size * 0.5,
                                   size * 0.5))
    painter.end()
    return QIcon(pixmap)


NONE, MOMENT, SPAN = 0, 1, 2
UTC = "yyyy-MM-ddTHH:mm:ssZ"


class TimeField(QWidget):
    """Время метки или вида, как TimeStamp и TimeSpan KML: нет, момент
    или промежуток. Дата и время - местные, в файл уходят UTC. Строки
    из файла, которые не правили, остаются как были, в том числе
    неполные даты «2026-09»."""

    changed = pyqtSignal()

    def __init__(self, time, parent=None):
        super().__init__(parent)
        self.original = time
        self.mode = QComboBox(self)
        self.mode.addItems([tr("Нет"), tr("Момент"), tr("Промежуток")])
        self.begin = QDateTimeEdit(self)
        self.end = QDateTimeEdit(self)
        for edit in (self.begin, self.end):
            edit.setCalendarPopup(True)
            edit.setDisplayFormat("yyyy-MM-dd HH:mm")
            edit.dateTimeChanged.connect(self._edited)
        self.dash = QLabel("-", self)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.mode)
        row.addWidget(self.begin, 1)
        row.addWidget(self.dash)
        row.addWidget(self.end, 1)
        self.touched = False
        self._fill(time)
        self.mode.currentIndexChanged.connect(self._mode_changed)

    def _fill(self, time):
        now = QDateTime.currentDateTime()
        begin = when.parse(time[0]) if time else None
        end = when.parse(time[1]) if time else None
        for edit, value in ((self.begin, begin), (self.end, end)):
            edit.blockSignals(True)
            edit.setDateTime(QDateTime.fromSecsSinceEpoch(int(value))
                             if value is not None else now)
            edit.blockSignals(False)
        mode = NONE if not time else MOMENT if time[0] == time[1] else SPAN
        self.mode.blockSignals(True)
        self.mode.setCurrentIndex(mode)
        self.mode.blockSignals(False)
        self._show()

    def _show(self):
        mode = self.mode.currentIndex()
        self.begin.setEnabled(mode != NONE)
        self.end.setVisible(mode == SPAN)
        self.dash.setVisible(mode == SPAN)

    def _mode_changed(self, *args):
        self.touched = True
        self._show()
        self.changed.emit()

    def _edited(self, *args):
        self.touched = True
        self.changed.emit()

    def set_value(self, time):
        self.original = time
        self.touched = False
        self._fill(time)

    def value(self):
        """Пара строк core.when или None."""
        if not self.touched:
            return self.original
        mode = self.mode.currentIndex()
        if mode == NONE:
            return None
        begin = self.begin.dateTime().toUTC().toString(UTC)
        if mode == MOMENT:
            return (begin, begin)
        return (begin, self.end.dateTime().toUTC().toString(UTC))


def _form(form):
    """Форма окна свойств: в узкой панели подпись встаёт над полем,
    иначе окно шире панели и обрезается справа."""
    form.setRowWrapPolicy(enum(QFormLayout, "RowWrapPolicy",
                               "WrapLongRows"))
    form.setFieldGrowthPolicy(enum(QFormLayout, "FieldGrowthPolicy",
                                   "AllNonFixedFieldsGrow"))
    return form


class PlaceProperties(QDialog):
    """Свойства метки place (myplaces.Place). changed несёт объект
    core.features.Shape с правками для предпросмотра на глобусе."""

    changed = pyqtSignal(object)

    def __init__(self, place, parent=None, current_view=None,
                 current_layers=None):
        super().__init__(parent)
        self.place = place
        # Вид глобуса сейчас, для кнопки «Снимок текущего вида».
        self.current_view = current_view
        # Строки «Слоёв» сейчас {ключ: включена}, для того же снимка.
        self.current_layers = current_layers
        self.layers = getattr(place, "layers", None)
        shape = place.shape
        # Вершины формы. Пока окно открыто, их тянут мышью на глобусе
        # (ui/handles.py, PropVertices), set_points ставит новые.
        self.points = list(shape.points)
        # Записанный облёт: вершины - опорные позы пути, ползунок -
        # множитель высоты камеры (core.tour.edit_samples).
        self.tour_keys = None
        self.factor = 1.0
        if place.tour:
            self.tour_keys = tour.key_indices(place.tour)
            self.points = [(place.tour[k][1], place.tour[k][2])
                           for k in self.tour_keys]
            self.key_points = list(self.points)
        self.setModal(False)
        self.setWindowTitle(tr("Свойства: {name}",
                               name=place.name or tr("Без названия")))
        # Поля идут сверху вниз группами, лишняя высота окна уходит
        # вниз, над кнопками. Прежде одна форма на всю высоту боковой
        # панели раздвигала строки пустотами, замечание автора от
        # 17 октября 2026 года.
        form = self._top_form = _form(QFormLayout())
        self.name = QLineEdit(place.name, self)
        self.name.setToolTip(tr("Название в «Моих метках» и подпись точки "
                                "на глобусе."))
        self.name.textChanged.connect(self._changed)
        form.addRow(tr("Название"), self.name)
        self.description = QPlainTextEdit(place.description, self)
        self.description.setToolTip(tr(
            "Описание метки. Оно сохраняется в файле меток и уходит "
            "в KML."))
        self.description.setMaximumHeight(90)
        form.addRow(tr("Описание"), self.description)
        self.color = self.line_width = self.fill = self.icon = None
        self.icon_scale = self.label_color = self.label_scale = None
        look_box, form = self._group(tr("Оформление"))
        if place.kind == "point":
            self.color = QgsColorButton(self)
            self.color.setAllowOpacity(True)
            self.color.setColor(QColor(*shape.color))
            self.color.setToolTip(tr(
                "Цвет значка метки на глобусе и в списке."))
            self.color.colorChanged.connect(self._color_changed)
            self.icon = QComboBox(self)
            names = icon_names()
            for icon in icons.IDS:
                self.icon.addItem(icon_image(icon, shape.color),
                                  names[icon], icon)
            if icons.is_picture(shape.icon):
                # Картинка значка из KMZ или сложной подписи слоя QGIS.
                self.icon.addItem(tr("Картинка"), shape.icon)
                self.icon.setCurrentIndex(self.icon.count() - 1)
            else:
                self.icon.setCurrentIndex(icons.IDS.index(
                    icons.normal(shape.icon)))
            self.icon.setToolTip(tr(
                "Значок точки на глобусе и в списке. В KML он уходит "
                "адресом стандартного значка той же темы."))
            self.icon.currentIndexChanged.connect(self._changed)
            form.addRow(tr("Значок"), self.icon)
            form.addRow(tr("Цвет"), self.color)
            self.icon_scale = self._scale_box(
                getattr(shape, "icon_scale", 1.0), tr("Без значка"),
                tr("Размер значка, доля обычного, как scale IconStyle "
                   "в KML. 0 - на глобусе только подпись."))
            form.addRow(tr("Размер значка"), self.icon_scale)
            self.label_color = QgsColorButton(self)
            self.label_color.setAllowOpacity(True)
            self.label_color.setColor(QColor(*(
                getattr(shape, "label_color", None) or LABEL_COLOR)))
            self.label_color.setToolTip(tr(
                "Цвет подписи метки на глобусе, как LabelStyle в KML. "
                "Тёмная подпись получает светлую обводку."))
            self.label_color.colorChanged.connect(self._changed)
            form.addRow(tr("Цвет подписи"), self.label_color)
            self.label_scale = self._scale_box(
                getattr(shape, "label_scale", 1.0), tr("Без подписи"),
                tr("Размер подписи, доля обычного. 0 - на глобусе только "
                   "значок, название остаётся в списке."))
            form.addRow(tr("Размер подписи"), self.label_scale)
        if place.kind != "point":
            self.color = QgsColorButton(self)
            self.color.setAllowOpacity(True)
            self.color.setColor(QColor(*shape.color))
            self.color.setToolTip(tr("Цвет линии или контура."))
            self.color.colorChanged.connect(self._changed)
            form.addRow(tr("Цвет"), self.color)
            self.line_width = QDoubleSpinBox(self)
            self.line_width.setRange(1.0, 10.0)
            self.line_width.setSingleStep(0.5)
            self.line_width.setValue(float(shape.width))
            self.line_width.setToolTip(tr(
                "Толщина линии и контура в пикселях экрана. От масштаба "
                "не зависит."))
            self.line_width.valueChanged.connect(self._changed)
            form.addRow(tr("Толщина"), self.line_width)
        self.flow = None
        if place.kind == "line":
            # Поток грузов по пути, просьба автора от 15 октября 2026
            # года - для показа логистики, без дуг над землёй.
            self.flow = QCheckBox(tr("Поток по пути"), self)
            self.flow.setChecked(bool(getattr(shape, "flow", False)))
            self.flow.setToolTip(tr(
                "По пути от первой точки к последней бегут короткие "
                "штрихи цвета линии, как поток грузов. Путь лежит на "
                "земле. Признак сохраняется в KML."))
            self.flow.toggled.connect(self._changed)
            form.addRow("", self.flow)
        if place.kind == "polygon":
            self.fill = QgsColorButton(self)
            self.fill.setAllowOpacity(True)
            self.fill.setColor(QColor(*(shape.fill or DEFAULT_FILL)))
            self.fill.setToolTip(tr(
                "Цвет заливки многоугольника. Прозрачность задаётся "
                "здесь же. Заливкой красится и стена до земли."))
            self.fill.colorChanged.connect(self._changed)
            form.addRow(tr("Заливка"), self.fill)
        height_box, form = self._group(tr("Высота"))
        self.altmode = QComboBox(self)
        for mode, title in ((CLAMP, tr("На поверхности")),
                            (SEAFLOOR, tr("Вдоль морского дна")),
                            (RELATIVE, tr("Относительно поверхности")),
                            (RELATIVE_FLOOR,
                             tr("Относительно морского дна")),
                            (ABSOLUTE, tr("Абсолютная"))):
            self.altmode.addItem(title, mode)
        self.altmode.setCurrentIndex(max(self.altmode.findData(
            altitude_mode(shape)), 0))
        self.altmode.setToolTip(tr(
            "От чего отсчитывается высота. На поверхности - метка лежит "
            "на земле, над морем на воде. Вдоль морского дна - на дне. "
            "Относительно поверхности и дна - подъём над ними. "
            "Абсолютная - высота над уровнем моря. Режим сохраняется "
            "в KML."))
        # У 3D-пути и 3D-многоугольника высоты у каждой вершины.
        self.altmode.setEnabled(not has_alts(shape))
        self.altmode.currentIndexChanged.connect(self._mode_changed)
        form.addRow(tr("Отсчёт высоты"), self.altmode)
        self.lift = QDoubleSpinBox(self)
        self.lift.setRange(MIN_ALTITUDE, MAX_HEIGHT)
        self.lift.setDecimals(1)
        self.lift.setSuffix(tr(" м"))
        self.lift.setValue(float(shape.height or 0.0))
        self.lift.setToolTip(tr(
            "Подъём над поверхностью или дном, в абсолютном режиме - "
            "высота над уровнем моря."))
        self.lift.valueChanged.connect(self._height_typed)
        form.addRow(tr("Высота"), self.lift)
        self.slider = QSlider(enum(Qt, "Orientation", "Horizontal"), self)
        self.slider.setRange(0, SLIDER_STEPS)
        self.slider.setValue(int(round(
            height_share(self.lift.value()) * SLIDER_STEPS)))
        self.slider.setToolTip(tr(
            "Высота ползунком. Шкала логарифмическая, "
            "у земли шаг - метры, выше - сотни метров и километры."))
        self.slider.valueChanged.connect(self._height_slid)
        slider_row = QWidget(self)
        row = QHBoxLayout(slider_row)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(QLabel(tr("Земля"), slider_row))
        row.addWidget(self.slider, 1)
        row.addWidget(QLabel(tr("Космос"), slider_row))
        form.addRow("", slider_row)
        self.extrude = QCheckBox(tr("Выдавить до земли"), self)
        self.extrude.setChecked(bool(shape.extrude))
        self.extrude.setToolTip(tr(
            "Стена от поднятого объекта до земли, у точки - стойка. "
            "Работает при высоте больше нуля."))
        self.extrude.toggled.connect(self._changed)
        form.addRow("", self.extrude)
        self._mode_fields()
        if self.tour_keys is not None:
            form.addRow(tr("Высота облёта"), self._factor_row())
        time_box, form = self._group(tr("Время и видимость"))
        self.time = TimeField(place.time, self)
        self.time.setToolTip(tr(
            "Собственное время метки, как TimeStamp и TimeSpan "
            "в KML. Метка со временем видна, пока её время "
            "попадает в промежуток шкалы времени вверху вида. Метка "
            "без времени видна всегда."))
        form.addRow(tr("Время"), self.time)
        self.far = regionfield.make(self, getattr(place, "region", None))
        form.addRow(tr("Скрывать дальше"), self.far)
        self.look = self._view_group(place.view)
        self.fields_box = self._fields_group(getattr(place, "data", None))
        buttons = QDialogButtonBox(
            enum(QDialogButtonBox, "StandardButton", "Ok")
            | enum(QDialogButtonBox, "StandardButton", "Cancel"), self)
        self.model_ok = buttons.button(
            enum(QDialogButtonBox, "StandardButton", "Ok")
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(self._top_form)
        for box in (look_box, height_box, time_box, self.look,
                    self.fields_box):
            layout.addWidget(box)
        layout.addStretch(1)
        layout.addWidget(buttons)

    def geometry_editor(self):
        """Общие точки для ручек на глобусе и числовой правки."""
        from .measure import Ruler
        from .precision import History, Precision, scroll_editor

        if hasattr(self, "ruler"):
            return self.ruler
        r = self.ruler = Ruler(self)
        r.mode = {"line": "path"}.get(self.place.kind, self.place.kind)
        r.points = [tuple(point) for point in self.points]
        r.holes = tuple(self.place.shape.holes or ())
        r.alts = [None] * len(r.points)
        r.finished = True
        r.changed.connect(lambda: self.set_points(r.points))
        self.history = History(self, r)
        r.history = self.history
        self.precision = Precision(self, existing=True)
        toggle = QPushButton(tr("Точное построение"), self)
        toggle.setCheckable(True)
        panel = scroll_editor(self.precision, toggle)
        self.layout().insertLayout(1, self.history.row)
        self.layout().insertWidget(2, toggle)
        self.layout().insertWidget(3, panel)
        from .solid import SolidPanel
        self.solid = SolidPanel(self, self._changed, self.place.shape)
        self.solid.sync(r)
        r.changed.connect(lambda: self.solid.sync(r))
        self.layout().insertWidget(4, self.solid)
        return r

    def _fields_group(self, data):
        """Группа «Поля объекта» - таблица имя и значение, как
        ExtendedData KML. Поля из выгрузки ГИС правятся здесь, в исходный
        слой правка не возвращается, она уходит в KML."""
        group = QGroupBox(tr("Поля объекта"), self)
        layout = QVBoxLayout(group)
        self.fields = QTableWidget(0, 2, group)
        self.fields.setHorizontalHeaderLabels([tr("Поле"), tr("Значение")])
        self.fields.horizontalHeader().setStretchLastSection(True)
        self.fields.verticalHeader().hide()
        self.fields.setToolTip(tr(
            "Поля объекта, как ExtendedData в KML. Их показывают карточка "
            "метки и окно «Объекты», «Объясни это» отдаёт их помощнику. "
            "Поле без имени не сохраняется."))
        for name, value in data or ():
            self._add_field(name, value)
        self.fields.setMinimumHeight(110)
        layout.addWidget(self.fields)
        row = QHBoxLayout()
        add = QPushButton(tr("Добавить поле"), group)
        add.clicked.connect(lambda: self._add_field("", "", edit=True))
        remove = QPushButton(tr("Удалить поле"), group)
        remove.clicked.connect(self._remove_field)
        row.addWidget(add)
        row.addWidget(remove)
        row.addStretch(1)
        layout.addLayout(row)
        return group

    def _add_field(self, name, value, edit=False):
        n = self.fields.rowCount()
        self.fields.insertRow(n)
        self.fields.setItem(n, 0, QTableWidgetItem(str(name)))
        self.fields.setItem(n, 1, QTableWidgetItem(str(value)))
        if edit:
            self.fields.setCurrentCell(n, 0)
            self.fields.editItem(self.fields.item(n, 0))

    def _remove_field(self):
        rows = sorted({i.row() for i in self.fields.selectedIndexes()}
                      or ({self.fields.currentRow()}
                          if self.fields.currentRow() >= 0 else set()),
                      reverse=True)
        for n in rows:
            self.fields.removeRow(n)

    def field_pairs(self):
        """Поля из таблицы парами (имя, значение), без пустых имён."""
        out = []
        for n in range(self.fields.rowCount()):
            name = self.fields.item(n, 0)
            value = self.fields.item(n, 1)
            name = name.text().strip() if name is not None else ""
            if name:
                out.append((name, value.text() if value is not None
                            else ""))
        return out

    def _scale_box(self, value, zero, tip):
        """Поле размера от 0 до SCALE_MAX, 0 показывается словом zero."""
        box = QDoubleSpinBox(self)
        box.setRange(0.0, SCALE_MAX)
        box.setSingleStep(SCALE_STEP)
        box.setDecimals(2)
        box.setSpecialValueText(zero)
        box.setValue(float(1.0 if value is None else value))
        box.setToolTip(tip)
        box.valueChanged.connect(self._changed)
        return box

    def _label(self):
        """Цвет подписи из окна, белый по умолчанию - None."""
        rgba = _rgba(self.label_color.color())
        return None if rgba == LABEL_COLOR else rgba

    def _group(self, title):
        """Группа окна с формой: (группа, форма)."""
        box = QGroupBox(title, self)
        form = _form(QFormLayout(box))
        return box, form

    def _factor_row(self):
        """Ползунок высоты облёта: множитель расстояния камеры по
        логарифмической шкале, посередине - запись как есть."""
        row = QWidget(self)
        box = QHBoxLayout(row)
        box.setContentsMargins(0, 0, 0, 0)
        self.factor_slider = QSlider(enum(Qt, "Orientation", "Horizontal"),
                                     row)
        self.factor_slider.setRange(0, SLIDER_STEPS)
        self.factor_slider.setValue(SLIDER_STEPS // 2)
        self.factor_slider.setToolTip(tr(
            "Камера облёта ближе к земле или дальше от неё во всех позах "
            "записи. Посередине - высота записи, края - вчетверо ниже "
            "и вчетверо выше. Точки пути тянутся мышью на глобусе, позы "
            "между ними следуют за ними."))
        self.factor_label = QLabel("×1.00", row)
        self.factor_slider.valueChanged.connect(self._factor_slid)
        box.addWidget(self.factor_slider, 1)
        box.addWidget(self.factor_label)
        return row

    def _factor_slid(self, position):
        low, high = tour.HEIGHT_FACTORS
        share = position / float(SLIDER_STEPS)
        self.factor = math.exp(math.log(low)
                               + share * (math.log(high) - math.log(low)))
        self.factor_label.setText("×{:.2f}".format(self.factor))
        self._changed()

    def edited_tour(self):
        """Позы облёта после правки или None, если правок нет."""
        if self.tour_keys is None:
            return None
        if [tuple(p) for p in self.points] \
                == [tuple(p) for p in self.key_points] \
                and abs(self.factor - 1.0) < 1e-9:
            return None
        return tour.edit_samples(self.place.tour, self.tour_keys,
                                 self.points, self.factor)

    def _view_group(self, view):
        """Раздел «Вид»: точка взгляда, расстояние, азимут, наклон.
        Снятый флажок - у метки нет своего вида."""
        group = QGroupBox(tr("Вид метки"), self)
        group.setCheckable(True)
        group.setChecked(view is not None)
        group.setToolTip(tr(
            "Откуда смотрит камера, когда летит к метке или стоит на ней "
            "в туре. Без своего вида камера "
            "берёт метку в кадр целиком."))
        form = _form(QFormLayout(group))
        view = view or self._default_view()
        self.look_fields = []
        for text, low, high, decimals, suffix, value, tip in (
                (tr("Широта"), -90.0, 90.0, 6, "°", view[0], tr(
                    "Широта точки, на которую смотрит камера. Она может "
                    "не совпадать с меткой.")),
                (tr("Долгота"), -180.0, 180.0, 6, "°", view[1], tr(
                    "Долгота точки, на которую смотрит камера.")),
                (tr("Расстояние"), 1.0, 5.0e7, 0, tr(" м"), view[2], tr(
                    "Расстояние от камеры до точки взгляда. "
                    "Больше - вид шире.")),
                (tr("Азимут"), 0.0, 360.0, 1, "°", view[3], tr(
                    "Куда смотрит камера. 0 - север "
                    "вверху кадра.")),
                (tr("Наклон"), 0.0, lookat.MAX_TILT, 1, "°", view[4], tr(
                    "Наклон камеры. 0 - взгляд "
                    "отвесно вниз, больше - к горизонту."))):
            field = QDoubleSpinBox(group)
            field.setRange(low, high)
            field.setDecimals(decimals)
            field.setSuffix(suffix)
            field.setValue(float(value))
            field.setToolTip(tip)
            form.addRow(text, field)
            self.look_fields.append(field)
        self.view_time = TimeField(self.place.view_time, group)
        self.view_time.setToolTip(tr(
            "Дата и время вида. Перелёт к метке "
            "и тур ставят шкалу времени на это время."))
        form.addRow(tr("Дата/время"), self.view_time)
        self.keep_layers = QCheckBox(self._layers_label(), group)
        self.keep_layers.setChecked(bool(self.layers))
        self.keep_layers.setEnabled(bool(self.layers))
        self.keep_layers.setToolTip(tr(
            "Строки раздела «Слои», которые были включены при снимке вида. "
            "Перелёт к метке и тур включают их и выключают остальные - "
            "так остановка тура показывает свои слои. Снимок текущего "
            "вида запоминает их заново."))
        form.addRow("", self.keep_layers)
        pause, speed = getattr(self.place, "pace", None) or (None, 1.0)
        self.stop_pause = QDoubleSpinBox(group)
        # Наименьшее значение - «как у тура», пауза с панели тура.
        self.stop_pause.setRange(-1.0, 120.0)
        self.stop_pause.setDecimals(1)
        self.stop_pause.setSingleStep(1.0)
        self.stop_pause.setSuffix(tr(" с"))
        self.stop_pause.setSpecialValueText(tr("как у тура"))
        self.stop_pause.setValue(-1.0 if pause is None else pause)
        self.stop_pause.setToolTip(tr(
            "Сколько секунд камера стоит на этой остановке тура. "
            "«Как у тура» - пауза с панели тура."))
        form.addRow(tr("Пауза в туре"), self.stop_pause)
        self.stop_speed = QDoubleSpinBox(group)
        self.stop_speed.setRange(*tour.SPEED_RANGE)
        self.stop_speed.setDecimals(2)
        self.stop_speed.setSingleStep(0.25)
        self.stop_speed.setPrefix("×")
        self.stop_speed.setValue(speed)
        self.stop_speed.setToolTip(tr(
            "Во сколько раз перелёт тура к этой метке быстрее обычного. "
            "Меньше единицы - медленнее, плавнее для показа."))
        form.addRow(tr("Скорость перелёта"), self.stop_speed)
        row = QWidget(group)
        buttons = QHBoxLayout(row)
        buttons.setContentsMargins(0, 0, 0, 0)
        snap = QPushButton(tr("Снимок текущего вида"), row)
        snap.setToolTip(tr(
            "Взять вид глобуса сейчас: точку взгляда, расстояние, азимут, "
            "наклон и включённые строки раздела «Слои»."))
        snap.clicked.connect(self._snapshot)
        snap.setEnabled(self.current_view is not None)
        reset = QPushButton(tr("Сброс"), row)
        reset.setToolTip(tr(
            "Вернуть вид, который был у метки при открытии окна."))
        reset.clicked.connect(self._reset_view)
        buttons.addWidget(snap)
        buttons.addWidget(reset)
        buttons.addStretch(1)
        form.addRow("", row)
        return group

    def _default_view(self):
        """Вид без своего вида метки: точка взгляда - метка или
        середина охвата, отвесно."""
        points = self.place.shape.points
        lats = [p[0] for p in points] or [0.0]
        # Середина по наименьшей дуге долгот - и через линию перемены дат.
        west, east = lon_span([p[1] for p in points] or [0.0])
        return ((min(lats) + max(lats)) / 2.0, wrap_lon((west + east) / 2.0),
                3000.0, 0.0, 0.0)

    def _set_view(self, view):
        for field, value in zip(self.look_fields, view):
            field.setValue(float(value))

    def _snapshot(self):
        view = self.current_view() if self.current_view else None
        if view is not None:
            self._set_view(view)
            self.look.setChecked(True)
        layers = self.current_layers() if self.current_layers else None
        if layers:
            self.layers = dict(layers)
            self.keep_layers.setEnabled(True)
            self.keep_layers.setChecked(True)
            self.keep_layers.setText(self._layers_label())

    def _layers_label(self):
        """Подпись флажка слоёв вида: сколько строк включено."""
        count = sum(1 for on in lookat.switches(self.layers).values() if on)
        return tr("Слои глобуса со снимка, включено строк {count}",
                  count=count)

    def _reset_view(self):
        view = self.place.view
        self.look.setChecked(view is not None)
        self._set_view(view or self._default_view())

    def view(self):
        """Вид метки из окна, None без своего вида."""
        if not self.look.isChecked():
            return None
        return lookat.make(*(field.value() for field in self.look_fields))

    def _color_changed(self, *args):
        """Цвет точки: значки списка перекрашиваются."""
        rgba = _rgba(self.color.color())
        for n, icon in enumerate(icons.IDS):
            self.icon.setItemIcon(n, icon_image(icon, rgba))
        self._changed()

    def _mode_fields(self):
        """Высота и стена доступны в режимах с высотой. Отрицательная
        высота - только у абсолютной, это впадины ниже уровня моря."""
        mode = self.altmode.currentData()
        on = uses_height(mode)
        for widget in (self.lift, self.slider, self.extrude):
            widget.setEnabled(on)
        if mode != ABSOLUTE and self.lift.value() < 0.0:
            self.lift.setValue(0.0)

    def _mode_changed(self, *args):
        self._mode_fields()
        self._changed()

    def _height_typed(self, value):
        self.slider.blockSignals(True)
        self.slider.setValue(int(round(height_share(value) * SLIDER_STEPS)))
        self.slider.blockSignals(False)
        self._changed()

    def _height_slid(self, position):
        height = share_height(position / float(SLIDER_STEPS))
        # Ниже 100 м - метры, выше - десятки метров, чтобы число было
        # круглым.
        height = round(height) if height < 100.0 else round(height, -1)
        self.lift.blockSignals(True)
        self.lift.setValue(height)
        self.lift.blockSignals(False)
        self._changed()

    def _changed(self, *args):
        self.changed.emit(self.preview())

    def set_points(self, points):
        """Новые вершины формы с глобуса."""
        self.points = list(points)
        self._changed()

    def shape_changed(self):
        """Изменена ли форма в окне."""
        if self.tour_keys is not None:
            return self.edited_tour() is not None
        if hasattr(self, "ruler") and self.ruler.holes != tuple(
                self.place.shape.holes or ()):
            return True
        return [tuple(p) for p in self.points] \
            != [tuple(p) for p in self.place.shape.points]

    def preview(self):
        """Объект метки с правками окна, для глобуса."""
        points = list(self.points)
        if self.tour_keys is not None:
            # Путь облёта целиком - точки взгляда всех поз.
            samples = self.edited_tour() or self.place.tour
            points = [(s[1], s[2]) for s in samples]
        values = {"points": points,
                  "name": self.name.text().strip(),
                  "height": float(self.lift.value()),
                  "extrude": self.extrude.isChecked(),
                  "mode": self.altmode.currentData()}
        if self.color is not None:
            values["color"] = _rgba(self.color.color())
        if self.line_width is not None:
            values["width"] = float(self.line_width.value())
        if self.fill is not None:
            values["fill"] = _rgba(self.fill.color())
        if self.icon is not None:
            values["icon"] = self.icon.currentData()
            values["icon_scale"] = float(self.icon_scale.value())
            values["label_color"] = self._label()
            values["label_scale"] = float(self.label_scale.value())
        if self.flow is not None:
            values["flow"] = self.flow.isChecked()
        if hasattr(self, "ruler"):
            values["holes"] = self.ruler.holes or None
        shape = self.place.shape._replace(**values)
        if hasattr(self, "solid"):
            return self.solid.apply_to(shape)
        return shape

    def values(self):
        """Поля файла меток для MyPlaces.update."""
        out = {"name": self.name.text().strip(),
               "description": self.description.toPlainText().strip(),
               "height": float(self.lift.value()),
               "extrude": int(self.extrude.isChecked()),
               "altmode": self.altmode.currentData(),
               "view": lookat.text(self.view()),
               "region": region.text(regionfield.value(
                   self.far, self.points,
                   getattr(self.place, "region", None))),
               "time": when.pack(self.time.value()),
               "view_time": when.pack(self.view_time.value()
                                     if self.look.isChecked() else None),
               "layers": lookat.layers_text(
                   self.layers if self.look.isChecked()
                   and self.keep_layers.isChecked() else None),
               "pace": tour.pace_text((
                   None if self.stop_pause.value() < 0.0
                   else self.stop_pause.value(), self.stop_speed.value())),
               "data": data_text(self.field_pairs())}
        if hasattr(self, "solid"):
            model = self.preview()
            pairs = [(k, v) for k, v in self.field_pairs() if k != "px_model"]
            if model.model:
                pairs.append(("px_model", model.model))
                out.update(height=model.height, extrude=1, altmode=model.mode)
            out["data"] = data_text(pairs)
        if self.color is not None:
            out["color"] = _color_text(_rgba(self.color.color()))
        if self.line_width is not None:
            out["width"] = float(self.line_width.value())
        if self.icon is not None:
            out["icon"] = self.icon.currentData()
            out["iconscale"] = float(self.icon_scale.value())
            out["label"] = label_text(self._label(),
                                      self.label_scale.value())
        if self.fill is not None:
            out["fill"] = _color_text(_rgba(self.fill.color()))
        if self.flow is not None:
            out["flow"] = int(self.flow.isChecked())
        return out
