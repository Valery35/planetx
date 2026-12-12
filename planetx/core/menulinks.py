# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Свои пункты меню на глобусе: адрес-шаблон точки для браузера.

Просьба автора от 8 октября 2026 года - погоду в точке пользователи
добавят сами, нужен инструмент. Пункт - название и адрес с местами
{lat}, {lon} и {zoom}: широта и долгота точки под курсором и уровень
масштаба карты по ширине вида (geocode.link_zoom). Адрес открывает
браузер, модуль сам в сеть не ходит. Список хранится в настройках
QGIS строкой JSON.

Модуль Qt не знает.
"""
import json

FIELDS = ("lat", "lon", "zoom")
SCHEMES = ("https://", "http://")
# Карта Windy для встраивания: на ней единицы задаёт адрес - °C и м/с,
# у windy.com их задают только настройки сайта в браузере. Просьба
# автора от 9 октября 2026 года, проверено в браузере в тот же день.
EXAMPLE = ("Windy", "https://embed.windy.com/embed.html?type=map"
           "&location=coordinates&metricTemp=%C2%B0C&metricWind=m%2Fs"
           "&overlay=temp&product=ecmwf&level=surface&zoom={zoom}"
           "&lat={lat}&lon={lon}&detailLat={lat}&detailLon={lon}"
           "&detail=true")

# Google принимает широту первой, Яндекс — долготу.
STREET_VIEW = ("https://www.google.com/maps/@?api=1"
               "&map_action=pano&viewpoint={lat},{lon}")
YANDEX_PANORAMAS = ("https://yandex.com/maps/?ll={lon}%2C{lat}"
                    "&panorama%5Bpoint%5D={lon}%2C{lat}&z=17")

MAPILLARY = "https://www.mapillary.com/app/?lat={lat}&lng={lon}&z=17"

# Готовые сайты окна списка: название по-русски и по-английски, адрес.
# Адреса - форматы ссылок из описаний сайтов, подстановка проверена
# шагом menu_links, Google Карты в браузере открыл автор. Просьба
# автора от 20 октября 2026 года - «хочу, к примеру, гугл мапс
# добавить». Названия сайтов - данные, а не строки интерфейса.
PRESETS = (
    ("Google Карты", "Google Maps",
     "https://www.google.com/maps/@?api=1&map_action=map"
     "&center={lat},{lon}&zoom={zoom}&basemap=satellite"),
    ("Яндекс Карты", "Yandex Maps",
     "https://yandex.ru/maps/?ll={lon},{lat}&z={zoom}&pt={lon},{lat}"),
    ("2ГИС", "2GIS", "https://2gis.ru/?m={lon},{lat}/{zoom}"),
    ("OpenStreetMap", "OpenStreetMap",
     "https://www.openstreetmap.org/?mlat={lat}&mlon={lon}"
     "#map={zoom}/{lat}/{lon}"),
    ("Windy", "Windy", EXAMPLE[1]),
)


def check(name, template):
    """Причина, по которой пункт не годится, или "" - годится. Строки
    причин - ключи перевода окна (ui/menulinks.py)."""
    if not name.strip():
        return "name"
    if not template.strip().lower().startswith(SCHEMES):
        return "scheme"
    if "{lat}" not in template or "{lon}" not in template:
        return "place"
    try:
        fill(template, 0.0, 0.0, 1)
    except (KeyError, IndexError, ValueError):
        return "braces"
    return ""


def fill(template, lat, lon, zoom):
    """Адрес точки: места {lat} и {lon} - градусы с шестью знаками,
    {zoom} - уровень масштаба. Другие места в фигурных скобках - ошибка
    KeyError, лишняя скобка - ValueError."""
    return template.strip().format(lat="{:.6f}".format(lat),
                                   lon="{:.6f}".format(lon),
                                   zoom=int(zoom))


def load(text):
    """Пункты из строки настроек: список пар (название, шаблон).
    Испорченная строка и негодные пункты пропускаются."""
    try:
        items = json.loads(text) if text else []
    except ValueError:
        return []
    out = []
    if not isinstance(items, list):
        return out
    for item in items:
        if isinstance(item, (list, tuple)) and len(item) == 2 \
                and all(isinstance(part, str) for part in item) \
                and not check(*item):
            out.append((item[0].strip(), item[1].strip()))
    return out


def dump(items):
    """Строка настроек для пунктов."""
    return json.dumps([[name, template] for name, template in items],
                      ensure_ascii=False)
