# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Наблюдения авиационных метеостанций NOAA Aviation Weather Center."""
import csv
import gzip
import io
import math

URL = "https://aviationweather.gov/data/cache/metars.cache.csv.gz"
CREDIT = ("NOAA Aviation Weather Center", "https://aviationweather.gov/")


def number(value):
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (ValueError, TypeError):
        return None


def observations(data):
    """По одному последнему сообщению с координатами на станцию."""
    if data.startswith(b"\x1f\x8b"):
        data = gzip.decompress(data)
    reports = {}
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    for row in reader:
        station, utc = row["station_id"], row["observation_time"]
        lat, lon = number(row["latitude"]), number(row["longitude"])
        if not station or not utc or lat is None or lon is None:
            continue
        if abs(lat) > 90 or abs(lon) > 180:
            continue
        rank = (utc, (row.get("corrected") or "").upper() == "TRUE")
        if station in reports and reports[station][0] >= rank:
            continue
        speed = number(row.get("wind_speed_kt"))
        gust = number(row.get("wind_gust_kt"))
        attributes = [station, utc, number(row.get("temp_c")),
                      number(row.get("dewpoint_c")),
                      row.get("wind_dir_degrees"),
                      round(speed * 1852 / 3600, 2) if speed is not None
                      else None, round(gust * 1852 / 3600, 2)
                      if gust is not None else None,
                      number(row.get("sea_level_pressure_mb")),
                      row.get("raw_text")]
        reports[station] = (rank, lon, lat, attributes)
    if not reports:
        raise ValueError("empty METAR feed")
    return [record[1:] for record in reports.values()]
