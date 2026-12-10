# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Наложение: слои QGIS, нарисованные в картинки тайлов глобуса.

Картинку тайла рисует QgsMapRendererParallelJob в EPSG:3857
по границам тайла Web Mercator. Задание считает в потоках QGIS,
главный поток только запускает его и забирает картинку. Картинка
в массив с премноженной альфой и мипмапы - в своём пуле потоков,
как у загрузчика тайлов.

Устройство то же, что у TileLoader в net/loader.py: want_many, retain,
busy, сигналы loaded, failed и idle. Окно глобуса работает с обоими
одинаково.

Первый источник - векторные тайлы OpenFreeMap. Адрес тайлов меняется
с каждой сборкой планеты, поэтому он берётся из TileJSON. Стиль свой,
только линии. Подписей нет: в картинке тайла они поворачивались бы
вместе с Землёй.
"""
import json
import time
from urllib.parse import urlencode

import numpy as np
from qgis.core import (Qgis, QgsCoordinateReferenceSystem,
                       QgsExpressionContext, QgsExpressionContextUtils,
                       QgsFillSymbol, QgsLineSymbol, QgsProject,
                       QgsProperty, QgsSimpleLineSymbolLayer,
                       QgsSymbolLayer,
                       QgsMapRendererParallelJob, QgsMapSettings,
                       QgsRectangle,
                       QgsVectorTileBasicRenderer,
                       QgsVectorTileBasicRendererStyle, QgsVectorTileLayer,
                       QgsWkbTypes)
from qgis.PyQt.QtCore import (QObject, QRunnable, QSize, QTimer,
                              QUrl, pyqtSignal)
from qgis.PyQt import sip
from qgis.PyQt.QtGui import QColor, QImage, QPainter
from qgis.PyQt.QtNetwork import QNetworkRequest

from ..core import sources
from ..core.mipmap import mip_chain
from ..core.overlay import HALF_WORLD, mercator_bounds
from ..core.tile_queue import TileQueue
from ..qt_compat import enum
from . import pools
from .dateline import polygon_display, tile_context, tile_operations
from .loader import (ALWAYS_NETWORK, CACHE_CONTROL, HTTP_STATUS, MARK,
                     NO_ERROR, PREFER_CACHE, REDIRECT, SAFE_REDIRECT,
                     STALL, Throttle, network)

MANUAL_REDIRECT = enum(QNetworkRequest, "RedirectPolicy",
                       "ManualRedirectPolicy")
REDIRECT_TARGET = enum(QNetworkRequest, "Attribute",
                       "RedirectionTargetAttribute")

TILE_SIZE = 256
MAX_JOBS = 6  # отрисовок одновременно, считает QGIS в своих потоках

OPENFREEMAP_TILEJSON = sources.VECTOR_TILEJSON  # core/sources.py
OPENFREEMAP_ATTRIBUTION = (
    "OpenFreeMap © OpenMapTiles, © OpenStreetMap contributors",
    "https://openfreemap.org/")

LINE = QgsWkbTypes.GeometryType.LineGeometry
PREMULTIPLIED = enum(QImage, "Format", "Format_RGBA8888_Premultiplied")

# Группы векторной основы, их включают по отдельности. Линии рисует
# наложение, названия пунктов - надписи вида, render/labels.py.
BORDERS, RIVERS, WATER, ROADS, RAILWAYS, PARKS, AIRPORTS = (
    "borders", "rivers", "water", "roads", "railways", "parks", "airports")
PLACES, WATER_NAMES, PEAKS, ROAD_REFS = (
    "places", "water_names", "peaks", "road_refs")
# Группы, у которых есть линии или контуры в наложении.
LINE_GROUPS = (BORDERS, RIVERS, WATER, ROADS, RAILWAYS, PARKS, AIRPORTS)
# Группы, у которых есть надписи, и их классы из core/places.py.
LABEL_KINDS = {
    PLACES: ("country", "capital", "city", "state", "town", "village",
             "suburb"),
    WATER_NAMES: ("water", "river"),
    PEAKS: ("peak",),
    ROAD_REFS: ("road_ref",),
    PARKS: ("park",),
    AIRPORTS: ("airport",),
}
VECTOR_GROUPS = (BORDERS, PLACES, WATER_NAMES, ROADS, ROAD_REFS, RAILWAYS,
                 AIRPORTS, RIVERS, WATER, PEAKS, PARKS)


def label_kinds(groups):
    """Классы надписей для включённых групп."""
    return {kind for group in groups for kind in LABEL_KINDS.get(group, ())}

POLYGON = QgsWkbTypes.GeometryType.PolygonGeometry
BLUE = "70,130,230"  # вода, как слой «Водоёмы» Google Earth


def _line(color, width, dash=None):
    props = {"color": color, "width": str(width), "width_unit": "Pixel",
             "capstyle": "round", "joinstyle": "round"}
    if dash:
        props.update({"use_custom_dash": "1", "customdash": dash,
                      "customdash_unit": "Pixel", "capstyle": "flat"})
    return props


# Стиль: группа, слой схемы OpenMapTiles, условие, наименьший уровень,
# геометрия и слои символа. Толщины - в пикселях картинки тайла. Цвета
# и толщины сверены с Google Earth Pro 26 сентября 2026 года: страны
# ярко-жёлтые, области тонкие белые, вода синяя с контуром водоёмов,
# магистрали жёлтые, остальные дороги тонкие белые.
LINE_STYLES = (
    (BORDERS, "boundary", '"admin_level" = 2 AND "maritime" = 0', 0,
     LINE, [_line("255,255,0,255", 2.0)]),
    # Общий отрезок границ несёт наименьший уровень. Граница Пермского
    # края со Свердловской областью - ещё и граница федеральных
    # округов, уровень 3. С одним уровнем 4 такие отрезки пропадали.
    (BORDERS, "boundary", '"admin_level" IN (3, 4) AND "maritime" = 0',
     3, LINE, [_line("255,255,255,150", 1.0)]),
    (RIVERS, "waterway", "\"class\" = 'river'", 8, LINE,
     [_line(BLUE + ",200", 1.0)]),
    # Большая река в OpenStreetMap - полигон воды, Google Earth обводит
    # её берега. Полигоны водохранилищ разрезаны на куски, и контур
    # проходит и по разрезам, ось реки тоже идёт через воду. Заливка
    # поверх осей пробовалась и не помогла: куски перекрываются,
    # и шов виден разницей оттенков. 26 сентября 2026 года.
    (WATER, "water", "\"class\" IN ('lake', 'river')", 6, POLYGON,
     {"color": "0,0,0,0", "outline_color": BLUE + ",210",
      "outline_width": "1.0", "outline_width_unit": "Pixel"}),
    (ROADS, "transportation", "\"class\" IN ('motorway', 'trunk')", 6,
     LINE, [_line("255,204,40,235", 1.5)]),
    (ROADS, "transportation", "\"class\" = 'primary'", 8, LINE,
     [_line("255,230,120,210", 1.1)]),
    (ROADS, "transportation", "\"class\" IN ('secondary', 'tertiary')",
     10, LINE, [_line("255,255,255,140", 0.8)]),
    (ROADS, "transportation", "\"class\" IN ('minor', 'service')", 13,
     LINE, [_line("255,255,255,110", 0.6)]),
    # Заповедники, национальные парки и заказники: зелёный контур
    # и едва заметная заливка, как слой «Парки» Google Earth. С уровня 6
    # контур виден с тех же тайлов глобуса, что магистрали, примерно
    # до 2500 км. С уровня 5 он оставался и с 5000 км, автор просил
    # убирать заповедники дальше 3000 км, 27 сентября 2026 года.
    (PARKS, "park",
     "\"class\" IN ('national_park', 'nature_reserve', "
     "'protected_area', 'wildlife_refuge')", 6, POLYGON,
     {"color": "90,190,90,28", "outline_color": "110,200,110,200",
      "outline_width": "1.0", "outline_width_unit": "Pixel"}),
    (AIRPORTS, "aeroway", "\"class\" = 'runway'", 10, LINE,
     [_line("215,215,215,230", 2.0)]),
)


# Железная дорога: светлая линия и тёмный пунктир поверх. Тёмная линия
# с белым пунктиром терялась на тёмном лесу и была заметно тусклее
# дорог. Вариант выбрал автор по снимкам трёх вариантов 27 сентября
# 2026 года. Пути станций и подъездные пути с полем service
# не рисуются.
RAIL_FILTER = "\"class\" = 'rail' AND \"service\" IS NULL"
RAIL_LINES = ((_line("235,235,235,245", 3.6), 3.6),
              (_line("40,40,40,240", 1.8, "7;6"), 1.8))
# В векторных тайлах OpenFreeMap железные дороги есть только с уровня 8.
# Слой железных дорог берёт тайлы не грубее этого уровня и потому
# рисует их и на тайлах глобуса уровня 7. Грубее уровня RAIL_FROM
# слой не подключается. Магистрали со стилем от векторного уровня 6
# QGIS рисует с того же тайла глобуса 7, и железные дороги пропадают
# при отдалении вместе с ними. Уровень 6 давал их слишком далеко,
# решение автора 27 сентября 2026 года.
RAIL_ZMIN = 8
RAIL_FROM = 7
# Толщина линии падает при отдалении, иначе на уровне 6 сеть дорог
# сливалась в сплошной узор. z - уровень тайла по масштабу отрисовки,
# 559082264 - знаменатель масштаба уровня 0 при 96 точках на дюйм.
RAIL_WIDTH = ("{} * min(1, max(0.4, "
              "(log(2, 559082264 / @map_scale) - 5) / 4))")
# Свойство толщины линии: в QGIS 4 областное имя, в QGIS 3 плоское.
# Плоское имя читается строкой. Проверка Qt 6 каталога считает запись
# QgsSymbolLayer.PropertyStrokeWidth ошибкой и в ветке для QGIS 3.
if hasattr(QgsSymbolLayer, "Property") and \
        hasattr(QgsSymbolLayer.Property, "StrokeWidth"):
    STROKE_WIDTH = QgsSymbolLayer.Property.StrokeWidth
else:
    STROKE_WIDTH = getattr(QgsSymbolLayer, "PropertyStrokeWidth")


def railway_layer(tiles_url, max_zoom=14):
    """Слой железных дорог OpenFreeMap, тайлы не грубее RAIL_ZMIN."""
    uri = "type=xyz&url={}&zmin={}&zmax={}".format(tiles_url, RAIL_ZMIN,
                                                   max_zoom)
    layer = QgsVectorTileLayer(uri, "OpenFreeMap rail")
    # Символ строится так же, как в _symbol. Конструктор
    # QgsLineSymbol([слой]) в QGIS 3 не забирал слой символа у Python,
    # слой удалялся дважды, и QGIS 3.36 падал при открытии глобуса,
    # 27 сентября 2026 года.
    symbol = _symbol(LINE, [props for props, _ in RAIL_LINES])
    for index, (_, width) in enumerate(RAIL_LINES):
        symbol.symbolLayer(index).setDataDefinedProperty(
            STROKE_WIDTH, QgsProperty.fromExpression(
                RAIL_WIDTH.format(width)))
    style = QgsVectorTileBasicRendererStyle("rail", "transportation", LINE)
    style.setSymbol(symbol)
    style.setFilterExpression(RAIL_FILTER)
    renderer = QgsVectorTileBasicRenderer()
    renderer.setStyles([style])
    layer.setRenderer(renderer)
    return layer


def plate_layer(plates_data, names):
    """Слой в памяти с границами плит core.plates.Plates, цвет по группе
    границы. names - подписи групп для легенды слоя. Слой не входит
    в проект, его рисует наложение глобуса, как векторную основу."""
    from qgis.core import (QgsCategorizedSymbolRenderer, QgsFeature,
                           QgsGeometry, QgsPointXY, QgsRendererCategory,
                           QgsVectorLayer)
    from ..core import plates as core_plates
    layer = QgsVectorLayer(
        "LineString?crs=EPSG:4326&field=code:string(4)&field=grp:string(12)"
        "&field=pair:string(12)&field=speed:double", "PlanetX plates",
        "memory")
    features = []
    for b in plates_data.boundaries:
        feature = QgsFeature(layer.fields())
        feature.setGeometry(QgsGeometry.fromPolylineXY(
            [QgsPointXY(lo, la) for la, lo in zip(b.lats, b.lons)]))
        feature.setAttributes([b.code, core_plates.group(b.code), b.pair,
                               b.speed])
        features.append(feature)
    layer.dataProvider().addFeatures(features)
    categories = []
    for key, rgba in core_plates.COLORS.items():
        symbol = QgsLineSymbol.createSimple(_line(
            ",".join(str(c) for c in rgba), core_plates.WIDTH))
        categories.append(QgsRendererCategory(key, symbol,
                                              names.get(key, key)))
    layer.setRenderer(QgsCategorizedSymbolRenderer("grp", categories))
    return layer


def cable_layer(cables_data, names):
    """Слой в памяти с подводными кабелями core.cables.Cables, цвет по
    виду кабеля. names - подписи видов для легенды слоя. Слой не входит
    в проект, его рисует наложение глобуса, как границы плит."""
    from qgis.core import (QgsCategorizedSymbolRenderer, QgsFeature,
                           QgsGeometry, QgsPointXY, QgsRendererCategory,
                           QgsVectorLayer)
    from ..core import cables as core_cables
    layer = QgsVectorLayer(
        "LineString?crs=EPSG:4326&field=kind:string(8)"
        "&field=name:string(200)&field=operator:string(200)"
        "&field=voltage:string(40)&field=osm:string(40)",
        "PlanetX cables", "memory")
    features = []
    for c in cables_data.cables:
        feature = QgsFeature(layer.fields())
        feature.setGeometry(QgsGeometry.fromPolylineXY(
            [QgsPointXY(lo, la) for la, lo in zip(c.lats, c.lons)]))
        feature.setAttributes([c.kind, c.name, c.operator, c.voltage,
                               c.osm])
        features.append(feature)
    layer.dataProvider().addFeatures(features)
    categories = []
    for key, rgba in core_cables.COLORS.items():
        symbol = QgsLineSymbol.createSimple(_line(
            ",".join(str(v) for v in rgba), core_cables.WIDTH))
        categories.append(QgsRendererCategory(key, symbol,
                                              names.get(key, key)))
    layer.setRenderer(QgsCategorizedSymbolRenderer("kind", categories))
    return layer


def fault_layer(faults_data, names):
    """Слой в памяти с активными разломами core.faults.Faults, цвет по
    виду смещения. names - подписи видов для легенды слоя. Слой не
    входит в проект, его рисует наложение глобуса, как границы плит."""
    from qgis.core import (QgsCategorizedSymbolRenderer, QgsFeature,
                           QgsGeometry, QgsPointXY, QgsRendererCategory,
                           QgsVectorLayer)
    from ..core import faults as core_faults
    layer = QgsVectorLayer(
        "LineString?crs=EPSG:4326&field=kind:string(8)"
        "&field=name:string(200)&field=slip_type:string(40)"
        "&field=slip_rate:double&field=dip:double"
        "&field=dip_dir:string(20)&field=catalog:string(80)",
        "PlanetX faults", "memory")
    features = []
    for f in faults_data.faults:
        feature = QgsFeature(layer.fields())
        feature.setGeometry(QgsGeometry.fromPolylineXY(
            [QgsPointXY(lo, la) for la, lo in zip(f.lats, f.lons)]))
        feature.setAttributes([f.kind, f.name, f.slip_type, f.rate, f.dip,
                               f.dip_dir, f.catalog])
        features.append(feature)
    layer.dataProvider().addFeatures(features)
    categories = []
    for key in core_faults.KINDS:
        rgba = core_faults.COLORS[key]
        symbol = QgsLineSymbol.createSimple(_line(
            ",".join(str(v) for v in rgba), core_faults.WIDTH))
        categories.append(QgsRendererCategory(key, symbol,
                                              names.get(key, key)))
    layer.setRenderer(QgsCategorizedSymbolRenderer("kind", categories))
    return layer


def openfreemap_layer(tiles_url, max_zoom=14, groups=LINE_GROUPS):
    """Слой векторных тайлов OpenFreeMap со стилем из линий."""
    uri = "type=xyz&url={}&zmin=0&zmax={}".format(tiles_url, max_zoom)
    layer = QgsVectorTileLayer(uri, "OpenFreeMap")
    set_line_groups(layer, groups)
    return layer


def _symbol(geometry, layers):
    if geometry == POLYGON:
        return QgsFillSymbol.createSimple(layers)
    symbol = QgsLineSymbol.createSimple(layers[0])
    for props in layers[1:]:
        symbol.appendSymbolLayer(QgsSimpleLineSymbolLayer.create(props))
    return symbol


def set_line_groups(layer, groups):
    """Оставить в стиле слоя OpenFreeMap только линии групп groups."""
    styles = []
    for index, (group, source, expression, zmin, geometry, layers) in \
            enumerate(LINE_STYLES):
        if group not in groups:
            continue
        style = QgsVectorTileBasicRendererStyle(
            "line {}".format(index), source, geometry)
        style.setSymbol(_symbol(geometry, layers))
        style.setFilterExpression(expression)
        style.setMinZoomLevel(zmin)
        styles.append(style)
    renderer = QgsVectorTileBasicRenderer()
    renderer.setStyles(styles)
    layer.setRenderer(renderer)


def fetch_bytes(url, done, prefer_cache=True, fresh=False, headers=None):
    """Асинхронно получить ответ и вызвать done(байты или None, ошибка).

    Запрос идёт через менеджер PlanetX (loader.network), как запросы
    тайлов, ответ ложится в кэш QGIS. Возвращает ответ, его
    нужно держать до конца. fresh - всегда с сервера: без него Qt
    отдаёт из кэша ответ, который сервер разрешил хранить, и картинка
    по ссылке с обновлением не менялась бы. headers - свои заголовки,
    например Range для части файла прогноза погоды.
    """
    reply = _get(url, prefer_cache, fresh, headers)

    def finished():
        if reply.error() != NO_ERROR:
            done(None, reply.errorString())
        else:
            done(bytes(reply.readAll()), "")
        reply.deleteLater()

    reply.finished.connect(finished)
    return reply


def resolve_redirect(url, headers, done):
    """Адрес, на который сервер переадресует запрос, без перехода по
    нему: done(адрес или None, ошибка). Так берётся подписанный адрес
    файла хранилища NASA LP DAAC по ключу Earthdata - GDAL читает
    подписанный адрес уже без ключа, и ключ не уходит на S3, который
    отвергает второй способ входа. Возвращает ответ, его нужно держать
    до конца."""
    request = QNetworkRequest(QUrl(url))
    request.setAttribute(MARK, True)
    request.setAttribute(CACHE_CONTROL, ALWAYS_NETWORK)
    request.setAttribute(REDIRECT, MANUAL_REDIRECT)
    for name, value in (headers or {}).items():
        request.setRawHeader(name.encode("ascii"), value.encode("ascii"))
    # GET, а не HEAD: подпись адреса S3 годится только для метода
    # запроса, которым её получили. Тело переадресации короткое.
    reply = network().get(request)
    state = {"direct": False}

    def headers_arrived():
        # Файл без переадресации не скачивается целиком: ответ 200 -
        # адрес годен как есть, запрос снимается.
        if reply.attribute(HTTP_STATUS) == 200 and not state["direct"]:
            state["direct"] = True
            reply.abort()

    def finished():
        target = reply.attribute(REDIRECT_TARGET)
        status = reply.attribute(HTTP_STATUS)
        if target is not None and not target.isEmpty():
            done(reply.url().resolved(target).toString(), "")
        elif state["direct"]:
            done(url, "")
        else:
            done(None, reply.errorString() or "HTTP {}".format(status))
        reply.deleteLater()

    reply.metaDataChanged.connect(headers_arrived)
    reply.finished.connect(finished)
    return reply


def _get(url, prefer_cache=True, fresh=False, headers=None):
    request = QNetworkRequest(QUrl(url))
    request.setAttribute(MARK, True)
    # Qt 5 по переадресации сам не идёт, а файлы выпусков GitHub
    # отдаются ею. Qt 6 так делает по умолчанию.
    request.setAttribute(REDIRECT, SAFE_REDIRECT)
    for name, value in (headers or {}).items():
        request.setRawHeader(name.encode("ascii"), value.encode("ascii"))
    if fresh:
        request.setAttribute(CACHE_CONTROL, ALWAYS_NETWORK)
    elif prefer_cache:
        request.setAttribute(CACHE_CONTROL, PREFER_CACHE)
    return network().get(request)


# Ответы, после которых сервер считается исправным: файла нет или
# доступа к нему нет у всех зеркал одинаково.
NOT_SERVER = (400, 401, 403, 404, 410, 416)


class MirrorFetch:
    """Запрос файла с зеркал службы (core/mirrors.py): fetch_mirror."""

    def __init__(self, pool, path, done, base, kwargs):
        self.pool = pool
        self.path = path
        self.done = done
        self.base = base
        self.kwargs = kwargs
        self.tries = len(pool.mirrors)
        self.reply = None
        self.stopped = False
        self._send()

    def _send(self):
        now = time.monotonic()
        url = self.base or self.pool.pick(now)[0]
        self.pool.sent(url, now)
        self.tries -= 1
        reply = _get(url + self.path, **self.kwargs)
        self.reply = reply
        reply.finished.connect(
            lambda: self._finished(reply, url, now))

    def abort(self):
        """Снять запрос. done зовётся с ошибкой, отказом сервера это
        не считается."""
        self.stopped = True
        if self.reply is not None:
            self.reply.abort()

    def _finished(self, reply, url, started):
        reply.deleteLater()
        if reply is not self.reply:
            return
        self.reply = None
        now = time.monotonic()
        if reply.error() == NO_ERROR:
            self.pool.ok(url, now - started)
            self.done(bytes(reply.readAll()), "", url)
            return
        error = reply.errorString()
        status = reply.attribute(HTTP_STATUS)
        if self.stopped or status in NOT_SERVER:
            self.done(None, error, url)
            return
        pause = self.pool.failed(url, now - started, now)
        journal_note("mirror {}: {}, pause {:.0f} s; {}".format(
            url.split("//")[-1].split("/")[0], status or error, pause,
            self.pool.describe(now)))
        if self.base is None and self.tries > 0:
            self._send()
            return
        self.done(None, error, url)


def fetch_mirror(pool, path, done, base=None, **kwargs):
    """Файл path с зеркал pool и вызов done(байты или None, ошибка,
    адрес зеркала). Сервер выбирает pool по отказам и времени ответа,
    отказ сервера (не 404 и не снятие) ведёт к следующему зеркалу, пока
    они не кончатся. base - только это зеркало, без перехода: нужно,
    когда файл должен прийти с того же зеркала, что и прежний, например
    поле прогноза по индексу. kwargs - как у fetch_bytes. Возвращает
    запрос с методом abort, его нужно держать до конца."""
    return MirrorFetch(pool, path, done, base, kwargs)


def journal_note(text):
    from .. import journal
    journal.note(text)


POST_TIMEOUT = 120000  # мс: ответ модели помощника бывает долгим


def post_json(url, headers, body, done):
    """Асинхронный POST с телом JSON и вызов done(ответ JSON или None,
    ошибка). Тело ответа разбирается и при ошибке HTTP: сервисы моделей
    кладут в него причину. Кэш не используется. Возвращает ответ, его
    нужно держать до конца."""
    request = QNetworkRequest(QUrl(url))
    request.setAttribute(MARK, True)
    for name, value in headers.items():
        request.setRawHeader(name.encode("ascii"), value.encode("utf-8"))
    if hasattr(request, "setTransferTimeout"):
        request.setTransferTimeout(POST_TIMEOUT)
    reply = network().post(
        request, json.dumps(body, ensure_ascii=False).encode("utf-8"))

    def finished():
        raw = bytes(reply.readAll())
        failed = reply.error() != NO_ERROR
        try:
            data = json.loads(raw) if raw else None
        except ValueError:
            data = None
        done(data, reply.errorString() if failed else "")
        reply.deleteLater()

    reply.finished.connect(finished)
    return reply


def post_form(url, fields, done):
    """Асинхронный POST формы (application/x-www-form-urlencoded) и вызов
    done(ответ JSON или None, ошибка). Так идут запросы Overpass:
    запасной сервер на GET с длинным адресом отвечал 500. Возвращает
    ответ, его нужно держать до конца."""
    request = QNetworkRequest(QUrl(url))
    request.setAttribute(MARK, True)
    request.setHeader(enum(QNetworkRequest, "KnownHeaders",
                           "ContentTypeHeader"),
                      "application/x-www-form-urlencoded")
    body = urlencode(fields).encode("utf-8")
    reply = network().post(request, body)

    def finished():
        raw = bytes(reply.readAll())
        failed = reply.error() != NO_ERROR
        try:
            data = json.loads(raw) if raw and not failed else None
        except ValueError:
            data = None
            failed = True
        done(data, reply.errorString() if failed else "")
        reply.deleteLater()

    reply.finished.connect(finished)
    return reply


# мс без единого байта, после которых поток ответа модели обрывается.
STREAM_TIMEOUT = 300000


def post_stream(url, headers, body, chunk, done):
    """Асинхронный POST с ответом потоком событий: chunk(байты) зовётся
    по мере прихода данных, done(ошибка сети или пустая строка) -
    в конце. Так принимается длинный ответ модели: пока идут байты,
    соединение не считается простаивающим. Ответ целиком ждать нельзя -
    запрос без движения данных обрывается по сроку из настроек сети
    QGIS, у потока срок свой, STREAM_TIMEOUT. Возвращает ответ, его нужно
    держать до конца, abort() обрывает поток и тоже приводит к done."""
    request = QNetworkRequest(QUrl(url))
    request.setAttribute(MARK, True)
    for name, value in headers.items():
        request.setRawHeader(name.encode("ascii"), value.encode("utf-8"))
    request.setRawHeader(b"Accept", b"text/event-stream")
    if hasattr(request, "setTransferTimeout"):
        request.setTransferTimeout(STREAM_TIMEOUT)
    reply = network().post(
        request, json.dumps(body, ensure_ascii=False).encode("utf-8"))

    def ready():
        data = bytes(reply.readAll())
        if data:
            chunk(data)

    def finished():
        ready()
        failed = reply.error() != NO_ERROR
        done(reply.errorString() if failed else "")
        reply.deleteLater()

    reply.readyRead.connect(ready)
    reply.finished.connect(finished)
    return reply


def fetch_json(url, done, prefer_cache=True):
    """Асинхронно получить JSON и вызвать done(данные или None, ошибка).

    Запрос идёт через менеджер PlanetX (loader.network), как запросы
    тайлов. Возвращает ответ, его нужно держать до конца.
    prefer_cache=False - для данных, которые меняются каждую минуту:
    кэш QGIS тогда отдаёт ответ только по заголовкам сервера.
    """
    request = QNetworkRequest(QUrl(url))
    request.setAttribute(MARK, True)
    if prefer_cache:
        request.setAttribute(CACHE_CONTROL, PREFER_CACHE)
    reply = network().get(request)

    def finished():
        if reply.error() != NO_ERROR:
            done(None, reply.errorString())
        else:
            try:
                done(json.loads(bytes(reply.readAll())), "")
            except ValueError as error:
                done(None, str(error))
        reply.deleteLater()

    reply.finished.connect(finished)
    return reply


class _Prepared(QObject):
    """Живёт в главном потоке. Сигнал из рабочего потока идёт очередью."""

    done = pyqtSignal(object, object)


class _PrepareTask(QRunnable):
    """Картинка в массив с премноженной альфой и мипмапы.

    Только QImage и NumPy, без OpenGL. Предупреждения NumPy гасятся,
    предупреждение Python в рабочем потоке роняет QGIS. Картинка без
    единого непрозрачного пикселя идёт как None: в лесу и в поле линий
    на тайле часто нет, мипмапы и загрузка в видеокарту ему не нужны.
    """

    def __init__(self, key, image, sink):
        super().__init__()
        self.key = key
        self.image = image
        self.sink = sink

    def run(self):
        if not pools.running(self):
            return  # наложение снято
        with np.errstate(all="ignore"):
            image = self.image
            if image.format() != PREMULTIPLIED:
                image = image.convertToFormat(PREMULTIPLIED)
            ptr = image.constBits()
            ptr.setsize(image.sizeInBytes())
            rows = np.frombuffer(ptr, dtype=np.uint8).reshape(
                image.height(), image.bytesPerLine())
            rgba = rows[:, :image.width() * 4].reshape(
                image.height(), image.width(), 4)
            levels = mip_chain(rgba.copy()) if rgba[..., 3].any() else None
        if pools.running(self):
            self.sink.done.emit(self.key, levels)


# Контекст выражений картинок слоёв - глобальные переменные и переменные
# проекта - собирается не чаще раза в CONTEXT_REFRESH секунд. На каждую
# картинку тайла globalScope заново читал настройки QGIS, при облёте это
# была заметная доля главного потока, выборка 18 октября 2026 года.
# Выбор помощника - 10 с, новая переменная проекта доходит до картинок
# за это время.
CONTEXT_REFRESH = 10.0
_context = {"time": None, "project": None, "value": None}


def _expression_context(project):
    now = time.monotonic()
    if _context["value"] is None or _context["project"] is not project \
            or now - _context["time"] > CONTEXT_REFRESH:
        context = QgsExpressionContext()
        context.appendScope(QgsExpressionContextUtils.globalScope())
        context.appendScope(QgsExpressionContextUtils.projectScope(project))
        _context.update(time=now, project=project, value=context)
    return _context["value"]


class _WorldJob(QObject):
    """Render two half-width views at the same resolution as the world tile."""
    finished = pyqtSignal()

    def __init__(self, halves):
        super().__init__()
        self.parts = [QgsMapRendererParallelJob(s) for s in halves]
        self.remaining = len(self.parts)
        for part in self.parts:
            part.finished.connect(self._part_finished)

    def _part_finished(self):
        self.remaining -= 1
        if not self.remaining:
            self.finished.emit()

    def start(self):
        for part in self.parts:
            part.start()

    def cancel(self):
        for part in self.parts:
            part.cancel()

    def cancelWithoutBlocking(self):
        for part in self.parts:
            part.cancelWithoutBlocking()

    def errors(self):
        return [error for part in self.parts for error in part.errors()]

    def renderedImage(self):
        result = QImage(TILE_SIZE, TILE_SIZE, PREMULTIPLIED)
        result.fill(0)
        painter = QPainter(result)
        for i, part in enumerate(self.parts):
            painter.drawImage(i * (TILE_SIZE // 2), 0, part.renderedImage())
        painter.end()
        return result


class LayerOverlay(QObject):
    """Картинки тайлов из слоёв QGIS.

    loaded несёт ключ, уровни мипмапов и None, как у TileLoader.
    Уровни None - картинка пустая.
    """

    loaded = pyqtSignal(object, object, object)
    failed = pyqtSignal(object, str)
    idle = pyqtSignal()

    def __init__(self, layers, parent=None, min_levels=None,
                 time_range=None):
        super().__init__(parent)
        self.layers = list(layers)
        self._display = {layer.id(): polygon_display(layer)
                         for layer in self.layers}
        # Наименьший уровень тайла, с которого слой рисуется, по id слоя.
        self.min_levels = dict(min_levels or {})
        # Промежуток шкалы времени глобуса, QgsDateTimeRange или None.
        # Слои с действующими временными свойствами рисуются в нём.
        self.time_range = time_range
        self.crs = QgsCoordinateReferenceSystem("EPSG:3857")
        context = QgsProject.instance().transformContext()
        self.operations = tile_operations(self._display.values(), self.crs,
                                          context)
        self.queue = TileQueue(max_active=MAX_JOBS)
        self.jobs = {}
        # Задания, которые уже не нужны, но ещё живы. Отпустить объект
        # задания, пока в нём работают потоки QGIS или идёт рассылка
        # его сигнала, значит уронить QGIS. Они отпускаются в следующем
        # проходе цикла событий после своего сигнала finished.
        self.retired = set()
        self.sink = _Prepared()
        self.lane = pools.Lane("prepare", self.sink)
        self.sink.done.connect(self._prepared)
        self.preparing = {}
        self.last_start = 0.0
        self.pump_timer = QTimer(self)
        self.pump_timer.setSingleShot(True)
        self.pump_timer.timeout.connect(self._pump)
        self.stopped = False
        # Сведения для проверочных скриптов: время отрисовки по ключам.
        self.render_times = {}
        self.started_at = {}

    def want_many(self, items):
        now = time.monotonic()
        for key, priority in items:
            self.queue.want(key, priority, now=now)
        self._later()

    def retain(self, keys):
        for key in self.queue.retain(keys):
            job = self.jobs.pop(key, None)
            if job is not None:
                job.finished.disconnect()
                job.finished.connect(lambda job=job: self._retire(job))
                self.retired.add(job)
                job.cancelWithoutBlocking()
            self.queue.done(key, ok=True)
        self._later()

    def _later(self):
        """Запустить запросы после текущего кадра.

        want_many и retain зовутся из paintGL. Запуск запроса стоит
        главному потоку до нескольких миллисекунд. Между кадрами у него
        есть время простоя, кадр от запуска не удлиняется.

        Таймер Qt на Windows бывает просрочен секундами, пока очередь
        событий занята. Загрузка тогда вставала совсем, 28 сентября
        2026 года. Просроченный дольше STALL таймер не ждётся.
        """
        if not self.pump_timer.isActive():
            self.pump_timer.start(0)
        elif self.pump_timer.remainingTime() == 0 \
                and time.monotonic() - self.last_start > STALL:
            self._pump()

    def pump_if_due(self):
        """Запустить запрос, если он ждёт и общий отсчёт разрешает.

        Зовёт вид после каждого показанного кадра. Пока вид
        перерисовывается подряд, очередь сообщений Windows не пустеет,
        и таймер запуска Qt не срабатывает секундами.
        """
        if self.queue.waiting and Throttle.wait(self.last_start) <= 0.0:
            self._pump()

    def busy(self):
        return len(self.queue) + len(self.preparing)

    def _settings(self, key, half=None):
        # Слой могли удалить из проекта, пока наложение ещё не
        # пересобрано, например замена группы слоёв другим модулем.
        # Обращение к удалённому слою давало ошибку
        # Python в конце отрисовки, и QGIS падал в окне этой ошибки,
        # 10 октября 2026 года.
        self.layers = [layer for layer in self.layers
                       if not sip.isdeleted(layer)]
        settings = QgsMapSettings()
        settings.setLayers([self._display[layer.id()] for layer in self.layers
                            if key[0] >= self.min_levels.get(layer.id(), 0)])
        settings.setDestinationCrs(self.crs)
        west, south, east, north = mercator_bounds(*key)
        if half == 0:
            east = 0.0
        elif half == 1:
            west = 0.0
        settings.setExtent(QgsRectangle(west, south, east, north))
        width = TILE_SIZE if half is None else TILE_SIZE // 2
        settings.setOutputSize(QSize(width, TILE_SIZE))
        settings.setOutputDpi(96)
        settings.setBackgroundColor(QColor(0, 0, 0, 0))
        # Картинка сразу в формате текстуры, перевод в рабочем потоке
        # не нужен.
        settings.setOutputImageFormat(PREMULTIPLIED)
        settings.setFlag(Qgis.MapSettingsFlag.DrawLabeling, False)
        settings.setFlag(Qgis.MapSettingsFlag.Antialiasing, True)
        # Знаки и линии без обрезки на стыках соседних тайлов.
        settings.setFlag(Qgis.MapSettingsFlag.RenderMapTile, True)
        # Слои проекта в своих системах координат и со стилями на
        # выражениях: преобразования и переменные берутся из проекта.
        project = QgsProject.instance()
        longitude = (west + east) * 90.0 / HALF_WORLD
        settings.setTransformContext(tile_context(
            project.transformContext(), self.crs, self.operations, longitude))
        settings.setExpressionContext(_expression_context(project))
        if self.time_range is not None:
            settings.setIsTemporal(True)
            settings.setTemporalRange(self.time_range)
        return settings

    def _job(self, key):
        if key[0] == 0 and any(polar for _, _, _, polar in self.operations):
            return _WorldJob([self._settings(key, half) for half in (0, 1)])
        return QgsMapRendererParallelJob(self._settings(key))

    def _pump(self):
        wait = Throttle.wait(self.last_start)
        if wait > 0.0:
            if self.queue.waiting and not self.pump_timer.isActive():
                self.pump_timer.start(int(wait * 1000) + 1)
            return
        key = self.queue.next()
        if key is None:
            return
        job = self._job(key)
        job.finished.connect(lambda key=key, job=job: self._finished(key, job))
        self.jobs[key] = job
        self.started_at[key] = time.perf_counter()
        job.start()
        self.last_start = time.monotonic()
        Throttle.started()
        if self.queue.waiting and not self.pump_timer.isActive():
            self.pump_timer.start(int(Throttle.gap() * 1000) + 1)

    def _retire(self, job):
        QTimer.singleShot(0, lambda: self.retired.discard(job))

    def _finished(self, key, job):
        if self.jobs.get(key) is not job:
            return
        del self.jobs[key]
        self.retired.add(job)
        self._retire(job)
        self.render_times[key] = time.perf_counter() - \
            self.started_at.pop(key, time.perf_counter())
        errors = job.errors()
        if errors:
            self.queue.done(key, ok=False, now=time.monotonic())
            self.failed.emit(key, errors[0].message)
        else:
            self.queue.done(key, ok=True)
            self.preparing[key] = True
            self.lane.start(_PrepareTask(key, job.renderedImage(),
                                         self.sink))
        self._pump()
        self._check_idle()

    def _prepared(self, key, levels):
        self.preparing.pop(key, None)
        self.loaded.emit(key, levels, None)
        self._check_idle()

    def _check_idle(self):
        if not self.busy():
            self.idle.emit()

    def abort(self):
        """Снять всё. Сигналы по снятым заданиям не приходят. Повторный
        вызов ничего не делает: связь sink.done уже снята."""
        if self.stopped:
            return
        self.stopped = True
        self.pump_timer.stop()
        for job in list(self.jobs.values()):
            job.finished.disconnect()
            job.cancel()
        self.jobs.clear()
        for job in list(self.retired):
            job.cancel()
        self.retired.clear()
        self.retain([])
        self.sink.done.disconnect()
        self.lane.stop()
        # Слои вне проекта (растры картинок, векторная основа) живут, пока
        # на них есть ссылка. Список снимается здесь, иначе они
        # удаляются при разборе Python после выхода QGIS, и QGIS 3.36
        # падает с нарушением доступа.
        self.layers = []
