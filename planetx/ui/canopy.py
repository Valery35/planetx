# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Высота растительности WRI и Meta в разделе «Земля и жизнь»."""
import threading
from collections import OrderedDict

import numpy as np
from qgis.PyQt.QtCore import QObject

from ..core import canopy, cog, watermask
from ..core.clouds import source_key
from ..core.mipmap import mip_chain
from ..core.rows import Row
from ..i18n import tr
from ..net import ranges
from .threadtiles import ThreadTiles

LAYER = "emag"
MAP = "chmv2"
CROWNS = "chmv2_3d"


class CanopyTiles(ThreadTiles):
    def __init__(self, parent):
        super().__init__(3, 6, "CHMv2", parent)
        self.files = OrderedDict()
        self.blocks = OrderedDict()
        self.file_lock = threading.Lock()

    def archive(self, url):
        # Заголовок с каталогами обзоров занимает около 90 КБ.
        # Открытие файла не должно задерживать опрос точки в окне.
        with self.file_lock:
            if url not in self.files:
                try:
                    self.files[url] = cog.Cog(
                        lambda start, size: ranges.fetch(url, start, size),
                        head=128 * 1024, cache=0)
                except ranges.Missing:
                    self.files[url] = None
                if len(self.files) > 24:
                    self.files.popitem(last=False)
            self.files.move_to_end(url)
            return self.files[url]

    def work(self, key):
        if key[0] < canopy.MIN_LEVEL:
            return None, None
        url, level, col, row = canopy.location(key)
        archive = self.archive(url)
        if archive is None:
            return None, None
        values = canopy.read(archive, level, col, row)
        if values is None:
            return None, None
        rgba = canopy.RGBA[values]
        return values, mip_chain(rgba)

    def remember(self, key, values):
        if values is not None:
            self.blocks[key] = values
            self.blocks.move_to_end(key)
            if len(self.blocks) > 320:
                self.blocks.popitem(last=False)

    def under(self, lat, lon):
        if abs(lat) > 85.05112878 or abs(lon) > 180:
            return None
        for z in range(canopy.MAX_LEVEL, canopy.MIN_LEVEL - 1, -1):
            key, u, v = watermask.tile_of(lat, lon, z)
            if self.blocks.get(key) is not None:
                self.blocks.move_to_end(key)
                side = canopy.SIDE
                i = min(side - 1, max(0, int(u * side)))
                j = min(side - 1, max(0, int(v * side)))
                return int(self.blocks[key][j, i]), z
        return None


class Scale:
    key = MAP
    stops = canopy.STOPS
    ticks = (0, 5, 10, 20, 30, 50)


class CanopyTool(QObject):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.shown_key = None
        self.tiles = None
        self.built = {}

    def turn(self, key, on):
        if not on and self.shown_key != key:
            return False
        window = self.window
        view = window.view
        self.close()
        if not on or not window.planet.earth:
            return True
        self.shown_key = key
        self.tiles = CanopyTiles(self)
        self.tiles.loaded.connect(self._loaded)
        window.gibs_loaders[LAYER] = self.tiles
        layer = view.gibs[LAYER]
        layer.max_level = canopy.MAX_LEVEL
        layer.min_level = canopy.MIN_LEVEL
        view.set_gibs(LAYER, True, self.tiles)
        legend = window.field_legend
        legend.set_field(Scale)
        legend.title = tr("Высота растительности, м")
        legend.show()
        return True

    def _loaded(self, key, values, levels):
        if self.tiles is not None and self.sender() is self.tiles:
            self.tiles.remember(key, values)
            self.window.view.add_gibs(LAYER, key, levels)

    def identify(self, lat, lon, tolerance=0.0):
        from .identify import Group
        if self.tiles is None:
            return []
        result = self.tiles.under(lat, lon)
        if result is None:
            return []
        height, z = result
        data = [(tr("Высота растительности, м"), str(height)),
                (tr("Источник"), canopy.SOURCE)]
        if z < canopy.MAX_LEVEL:
            data.append((tr("Масштаб"), tr(
                "Обзорный пиксель. Приблизьте глобус.")))
        return [(Group("CHMv2"), [(tr("Высота растительности"), data, None)])]

    def credit(self):
        return (canopy.SOURCE, canopy.TERMS) if self.shown_key else None

    def close(self):
        if self.tiles is None:
            return
        window = self.window
        view = window.view
        if self.shown_key == CROWNS:
            view.crown_builder = None
            view.crowns.clear()
            self.built.clear()
        if window.gibs_loaders.get(LAYER) is self.tiles:
            window.gibs_loaders.pop(LAYER)
            view.gibs[LAYER].min_level = 0
            view.set_gibs(LAYER, False)
            window.field_legend.hide()
        self.tiles.abort()
        self.tiles.deleteLater()
        self.tiles = None
        self.shown_key = None


class HeightTiles(CanopyTiles):
    def work(self, key):
        url, level, col, row = canopy.location(key)
        archive = self.archive(url)
        if archive is None:
            return None, None
        return canopy.read(archive, level, col, row), None


def crown_controls(dialog, form):
    from qgis.PyQt.QtWidgets import QCheckBox, QDoubleSpinBox
    dialog.canopy = QCheckBox(tr("Проверить кроны CHMv2"), dialog)
    dialog.canopy.setToolTip(tr(
        "Только для модели земли без деревьев. Просвет под кроной "
        "задаётся условно. Плотность листвы неизвестна."))
    dialog.clearance = QDoubleSpinBox(dialog)
    dialog.clearance.setRange(0, 100)
    dialog.clearance.setSuffix(tr(" м"))
    dialog.clearance.setEnabled(False)
    dialog.canopy.toggled.connect(dialog.clearance.setEnabled)
    form.addRow("", dialog.canopy)
    form.addRow(tr("Условный низ кроны"), dialog.clearance)


def request_trees(window, dialog, lat, lon, reach):
    if not window.planet.earth or not dialog.canopy.isChecked():
        return None
    area = canopy.cover(lat, lon, reach)
    if not area:
        dialog.status.setText(tr(
            "Для CHMv2 уменьшите радиус. Предел 100 блоков, "
            "широта до 85°."))
        return False
    trees = HeightTiles(window)
    trees.loaded.connect(lambda k, a, _: trees.remember(k, a))
    trees.expected = len(area)
    trees.want_many((k, 0) for k in area)
    return trees


def waiting(job, dialog, waited, cancel):
    trees = job.get("trees")
    if trees is None:
        return False
    if trees.busy() and waited < 90:
        dialog.status.setText(tr(
            "CHMv2, загружено {done} из {total}",
            done=len(trees.blocks), total=trees.expected))
        return True
    if len(trees.blocks) != trees.expected:
        cancel()
        dialog.status.setText(tr(
            "Нет полных данных CHMv2. Расчёт остановлен."))
        return True
    return False


def sampler(job):
    trees = job.pop("trees", None)
    if trees is None:
        return None
    blocks = trees.blocks
    trees.abort()
    trees.deleteLater()
    return lambda ys, xs: canopy.sample(blocks, ys, xs)


def solar_crowns(job, heights):
    from ..core import insolation
    sample = sampler(job)
    if sample is None:
        return None
    grid = (insolation.GRID, insolation.GRID)
    bare = np.concatenate(job.pop("terrain")).reshape(grid)
    return insolation.CrownShade(
        job["lat"], job["lon"], job["radius"], bare, heights.reshape(grid),
        sample, job["clearance"], insolation.ellipsoid.A)


def sun_note(job):
    if job.get("clearance") is None:
        return ""
    return " " + tr(
        "Кроны до 150 м от узла считаются непрозрачными от {h} м. "
        "CHMv2 · WRI / Meta · CC BY 4.0", h=job["clearance"])


def tree_dialog(window, lat, lon, apply):
    from .area import OptionalArea
    from qgis.PyQt.QtWidgets import (QComboBox, QDialog, QDoubleSpinBox,
                                     QFormLayout, QHBoxLayout, QLabel,
                                     QPushButton, QVBoxLayout)
    dialog = QDialog(window)
    dialog.setWindowTitle(tr("Деревья в 3D…"))
    layout = QVBoxLayout(dialog)
    layout.addWidget(QLabel(f"{lat:.5f}°, {lon:.5f}° · CHMv2"))
    form = QFormLayout()
    layout.addLayout(form)

    def number(title, value, low, high, suffix, decimals=0):
        box = QDoubleSpinBox()
        box.setDecimals(decimals)
        box.setRange(low, high)
        box.setValue(value)
        box.setSuffix(suffix)
        form.addRow(title, box)
        return box

    shape = QComboBox()
    shape.addItems([tr("Круг"), tr("Прямоугольник"), tr("Многоугольник")])
    form.addRow(tr("Участок"), shape)
    unit = tr(" м")
    radius = number(tr("Радиус"), 150, 10, 1000, unit)
    width = number(tr("Ширина с запада на восток"), 300, 20, 2000, unit)
    length = number(tr("Длина с юга на север"), 300, 20, 2000, unit)
    dialog.status = QLabel()
    dialog.status.setWordWrap(True)
    area = dialog.area = OptionalArea(window, dialog, 0.3, 2)
    form.addRow(area.widget)
    area.widget.hide()
    crown = QComboBox()
    crown.addItems([tr("Округлая"), tr("Коническая")])
    form.addRow(tr("Форма кроны"), crown)
    low = number(tr("Условный низ кроны"), 2, 0, 100, unit, 1)
    scale = number(tr("Ширина кроны, % от расчётной"), 100, 25, 200, " %")
    note = QLabel(tr("Деревья ниже заданного просвета или равные ему "
                      "пропускаются."))
    note.setWordWrap(True)
    layout.addWidget(note)
    layout.addWidget(dialog.status)
    warning = QLabel(tr("Уменьшите участок или выберите точку ближе "
                         "к экватору."))
    warning.setWordWrap(True)
    layout.addWidget(warning)
    buttons = QHBoxLayout()
    layout.addLayout(buttons)
    buttons.addStretch()
    build = QPushButton(tr("Построить"))
    build.setDefault(True)
    cancel = QPushButton(tr("Отмена"))
    buttons.addWidget(build)
    buttons.addWidget(cancel)
    build.clicked.connect(dialog.accept)
    cancel.clicked.connect(dialog.reject)

    def site():
        if area.enabled and area.closed():
            y, x = area.centre()
            return canopy.TreeSite(y, x, max(area.reach(), 10),
                                   low=low.value(), cone=bool(
                                       crown.currentIndex()),
                                   scale=scale.value() / 100,
                                   ring=tuple(area.ring))
        rect = shape.currentIndex() == 1
        reach = (max(width.value(), length.value()) / 2
                 if rect else radius.value())
        return canopy.TreeSite(lat, lon, reach, width.value() if rect else 0,
                               length.value() if rect else 0, low.value(),
                               bool(crown.currentIndex()), scale.value() / 100)

    def update():
        for box in (width, length, radius):
            show = shape.currentIndex() == int(box is not radius)
            form.labelForField(box).setVisible(show)
            box.setVisible(show)
        selection = site()
        problem = area.check() if area.enabled else None
        valid = not problem and bool(canopy.cover(
            selection.lat, selection.lon, selection.reach))
        build.setEnabled(valid)
        warning.setText(problem or tr(
            "Уменьшите участок или выберите точку ближе к экватору."))
        warning.setVisible(not valid)

    def finished(code):
        window.areas.remove(area)
        area.end()
        dialog.deleteLater()
        if code and build.isEnabled() and window.planet.earth:
            apply(site())

    dialog.finished.connect(finished)
    shape.currentIndexChanged.connect(
        lambda index: area.enable(index == 2, (lat, lon)))
    area.changed.connect(update)
    shape.currentIndexChanged.connect(update)
    for box in (radius, width, length):
        box.valueChanged.connect(update)
    update()
    dialog.setMinimumWidth(390)
    return dialog


class CrownsTool(CanopyTool):
    def __init__(self, window):
        super().__init__(window)
        self.center = None
        self.small = {}

    def local(self, lat, lon):
        if getattr(self, "dialog", None) is not None:
            self.dialog.reject()
        dialog = self.dialog = tree_dialog(self.window, lat, lon, self._apply)
        dialog.finished.connect(lambda _: setattr(self, "dialog", None))
        dialog.show()
        dialog.raise_()

    def _apply(self, site):
        self.window.set_extra(CROWNS, True)
        self.center = site
        distance = max(80, site.reach * 2.4)
        self.window.view.fly_pose(site.lat, site.lon, distance, 0, 52)
        self.window.view.update()

    def turn(self, key, on):
        self.close()
        if on and self.window.planet.earth:
            self.shown_key = key
            self.tiles = HeightTiles(self)
            self.tiles.loaded.connect(self._loaded)
            self.window.view.crown_builder = self.build
        self.window.view.update()
        return True

    def _loaded(self, key, values, levels):
        if self.tiles is not None and self.sender() is self.tiles:
            if values is None:
                self.tiles.blocks[key] = None
                if len(self.tiles.blocks) > 320:
                    self.tiles.blocks.popitem(last=False)
            else:
                self.tiles.remember(key, values)
                self.small[key] = canopy.maxima(values)
            self.window.view.update()

    def build(self, draw):
        view = self.window.view
        level = canopy.MAX_LEVEL
        keys = {source_key(k, level) for k in draw if k[0] >= level}
        if self.center:
            site = self.center
            keys &= canopy.cover(site.lat, site.lon, site.reach)
        blocks = self.tiles.blocks
        self.tiles.retain(keys)
        self.tiles.want_many((k, 0) for k in sorted(keys) if k not in blocks)
        for k in keys.intersection(blocks):
            blocks.move_to_end(k)
        for k in self.small.keys() - blocks.keys():
            del self.small[k]
        keys.intersection_update(self.small)
        for key in self.built.keys() - keys:
            view.crowns.set_mesh(key, None)
            del self.built[key]
        surface = view.surface_version()
        for key in sorted(keys):
            _, x, y = key
            neighbours = tuple(
                (level, (x + dx) % (1 << level), y + dy) in self.small
                for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            version = (surface, neighbours, self.center)
            if self.built.get(key) == version:
                continue
            if self.center:
                mesh = canopy.trees(key, blocks[key], view.label_heights,
                                    self.center)
            else:
                mesh = canopy.crown_mesh(key, blocks[key], view.label_heights,
                                         1, self.small)
            view.crowns.set_mesh(key, mesh)
            self.built[key] = version
            view.update()
            break

    def identify(self, lat, lon, tolerance=0.0):
        if self.window.extras.get(MAP):
            return []
        return super().identify(lat, lon, tolerance)

    def close(self):
        self.center = None
        self.small.clear()
        super().close()


def row(key, names, after):
    tool = CrownsTool if key == CROWNS else CanopyTool
    layer = LAYER if key == MAP else None
    return Row(key, "life", names, tool, source=canopy.SOURCE,
               colors=tuple(color for _, color in canopy.STOPS[1::2]),
               words=("CHMv2", "лес", "кроны", "деревья", "canopy height",
                      "vegetation", "forest"),
               fades=(LAYER,) if layer else (),
               view_map=layer, after=after)


ROWS = (
    row(MAP, lambda: (tr("Высота растительности · CHMv2"),
        tr("Оценка высоты над землёй по спутниковым снимкам. Приблизьте "
           "глобус до города. Нулевые значения прозрачны. Для просмотра "
           "снимка под картой уменьшите непрозрачность слоя.")), "worldcover"),
    row(CROWNS, lambda: (tr("Кроны в 3D · CHMv2"),
        tr("Вблизи над рельефом строится поверхность по максимумам блоков "
           "4 × 4 пикселя. Щелчок показывает значение исходного растра. "
           "Это модель полога, положение стволов неизвестно.")), MAP),
)
