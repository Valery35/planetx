# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2027 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Срезы анализа и прогноза GEOS-FP с сервера GrADS NASA NCCS, DAP2."""
from datetime import datetime, timedelta
import re
import struct

import numpy as np

BASE = "https://opendap.nccs.nasa.gov/dods/GEOS-5/fp/0.25_deg/"
ROOT = BASE + "assim/"
FORECAST = BASE + "fcast/"
AER = "tavg3_2d_aer_Nx"
SETS = dict.fromkeys(("duexttau", "ssexttau", "totexttau", "bcexttau",
                      "ocexttau", "suexttau", "niexttau"), AER)
SETS.update(tqv="inst3_2d_asm_Nx", prectot="tavg3_2d_smp_Nx")
PREDICT = dict(SETS, tqv="tavg1_2d_slv_Nx")
FIVE_DAYS = 40
ROWS, COLS = 721, 1152
DY, DX = 0.25, 0.3125
STEP = timedelta(hours=3)
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()


def _issue(name):
    try:
        return datetime.strptime(name, "%Y%m%d_%H")
    except ValueError:
        return None


def runs(data):
    """Только выпуски 00 и 12 UTC. Ссылки из ответа не открываем."""
    pattern = re.escape(AER) + r"\.(\d{8}_(?:00|12))\.das\b"
    names = re.findall(pattern, data.decode("ascii", "replace"))
    return sorted(filter(None, {_issue(n) for n in names}), reverse=True)


def dataset(key, run=None):
    if run is None:
        return ROOT + SETS[key]
    name = PREDICT[key]
    return FORECAST + name + "/" + name + run.strftime(".%Y%m%d_%H")


def catalog(key, run=None):
    return dataset(key, run) + ".das"


def times(data, key, run=None):
    """Начало архива меняется. Номер среза берём из текущего каталога."""
    text = data.decode("ascii", "replace")
    if not re.search(r"\b" + key + r"\s*\{", text):
        raise ValueError(key)
    block = re.search(r"\btime\s*\{([^}]+)\}", text)
    if not block:
        raise ValueError("time")
    attrs = dict(re.findall(r'grads_(\w+)\s+"([^"]+)"', block[1]))
    date = re.fullmatch(r"(\d+)(?::(\d+))?z(\d+)([a-z]{3})(\d{4})",
                        attrs.get("min", "").lower())
    count = int(attrs.get("size", "0"))
    hourly = run is not None and key == "tqv"
    step = "60mn" if hourly else "180mn"
    if not date or attrs.get("step") != step or not 0 < count < 10**6:
        raise ValueError("grads")
    start = datetime(int(date[5]), MONTHS.index(date[4]) + 1,
                     int(date[3]), int(date[1]), int(date[2] or 0))
    if run is not None:
        # Начало ряда может предшествовать запуску. У водяного пара
        # берём средний час каждой тройки на общей оси прогноза.
        delta = timedelta(hours=1) if hourly else STEP
        result = []
        for n in range(FIVE_DAYS):
            stamp = run + n * STEP + STEP / 2
            i, remainder = divmod(stamp - start, delta)
            if remainder or not 0 <= i < count:
                raise ValueError("incomplete forecast")
            result.append((i, stamp))
        return result[::-1]
    return [(i, start + STEP * i)
            for i in range(count - 1, max(-1, count - 241), -1)]


def sequence(series, first, last):
    """Срезы от раннего к позднему. В одном трёхчасовом интервале
    водяной пар дан в начале, осадки и аэрозоли - в середине.
    Возвращаем настоящие сроки каждого поля, без интерполяции."""
    if last <= first or (last - first) % STEP:
        raise ValueError("period")

    def slot(stamp):
        return stamp.replace(hour=stamp.hour // 3 * 3, minute=0)

    lookup = {key: {slot(t): (i, t) for i, t in dates}
              for key, dates in series.items()}
    frames = []
    for n in range((last - first) // STEP + 1):
        instant = slot(first) + n * STEP
        if any(instant not in times for times in lookup.values()):
            raise ValueError("missing")
        frames.append({k: times[instant] for k, times in lookup.items()})
    return frames


def url(key, index, run=None):
    return (dataset(key, run) + ".dods?" + key
            + "[{}][0:720][0:1151]".format(index))


def decode(data, key, stamp):
    """Проверяем размеры и все оси, разворачиваем строки на север."""
    head, sep, body = data.partition(b"Data:\n")
    spec = "Float32 " + key + "[time=1][lat=721][lon=1152];"
    if not sep or spec not in re.sub(r"\s*=\s*", "=", head.decode(
            "ascii", "replace")):
        raise ValueError("DAP2")
    pos = 0

    def vector(size, dtype):
        nonlocal pos
        if body[pos:pos + 8] != struct.pack(">II", size, size):
            raise ValueError("XDR")
        pos += 8
        values = np.frombuffer(body, dtype, size, pos)
        pos += values.nbytes
        return values

    field = vector(ROWS * COLS, ">f4").reshape(ROWS, COLS)
    day = vector(1, ">f8")[0]
    lat = vector(ROWS, ">f8")
    lon = vector(COLS, ">f8")
    # На этом сервере 27.02.2026 01:30 UTC = 739675.0625.
    expected = stamp.toordinal() + 1 + (stamp.hour * 60 + stamp.minute) / 1440
    if (pos != len(body) or abs(day - expected) > 1e-6
            or not np.isfinite(day)
            or not np.array_equal(lat, np.arange(ROWS) * DY - 90)
            or not np.array_equal(lon, np.arange(COLS) * DX - 180)):
        raise ValueError("grid")
    result = field[::-1].astype(np.float32)
    result[~np.isfinite(result) | (result >= 1e14) | (result < 0)] = np.nan
    if not np.isfinite(result).any():
        raise ValueError("NoData")
    if key == "prectot":
        result *= 3600  # кг/(м²·с) в мм/ч
    return result
