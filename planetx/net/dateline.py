# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Геометрия регионального слоя для тайлов по обе стороны 180°."""
import logging
from string import Template

from qgis.core import (Qgis, QgsCoordinateReferenceSystem,
                       QgsCoordinateTransform, QgsCsException,
                       QgsMapLayerStyle, QgsProject, QgsSQLStatement,
                       QgsUnitTypes, QgsVectorLayer, QgsVirtualLayerDefinition,
                       QgsWkbTypes)

from ..core.overlay import HALF_WORLD


# QgsVirtualLayerDefinition accepts a complete query, without bind parameters.
# Substitutions are quoted identifiers or numbers obtained from the CRS.
_DISPLAY_QUERY = Template("""
    SELECT ${columns}${uid}, CastToMultiPolygon(ST_Collect(
        ShiftCoords(${projected}, ${half_world}, 0),
        ShiftCoords(${projected}, -${half_world}, 0))) AS ${geom}
    FROM (
        SELECT ${columns}src.rowid AS ${uid},
            ST_Transform(ShiftCoords(ST_Shift_Longitude(ST_Transform(
                SetSRID(densify_by_distance(src.geometry, ${step}), ${srid}),
                4326)), -180, 0), 3857) AS ${projected}
        FROM src
    )
""")


def polygon_display(layer):
    """Виртуальное представление. Правки и атрибуты читаются из слоя."""
    if not isinstance(layer, QgsVectorLayer) or (
            layer.geometryType() != QgsWkbTypes.PolygonGeometry):
        return layer
    project = QgsProject.instance()
    crs = layer.crs()
    if (crs.isGeographic() or crs.postgisSrid() <= 0 or
            project.mapLayer(layer.id()) is None or layer.extent().isEmpty()):
        return layer
    to_geo = QgsCoordinateTransform(
        crs, QgsCoordinateReferenceSystem('EPSG:4326'), project)
    try:
        box = to_geo.transformBoundingBox(
            layer.extent(), Qgis.TransformDirection.Forward, True)
    except QgsCsException:
        return layer
    # Регион целиком лежит напротив Гринвича и пересекает разрыв.
    if not (box.xMinimum() > 0 > box.xMaximum()):
        return layer

    step = 250 * QgsUnitTypes.fromUnitToUnitFactor(
        Qgis.DistanceUnit.Meters, crs.mapUnits())
    # Сгустить прямые рёбра в родных координатах до пересчёта.
    # Географические долготы сдвигаются в окрестность нуля, где
    # проекция не рвёт кольца. Две копии разнесены на оборот Земли.
    # Граница тайла обрезает заливку, без ложной линии контура на шве.
    fields = layer.fields().names()
    uid = '_px_id'
    geom = '_px_geom'
    projected = '_px_merc'
    used = {name.lower() for name in fields}
    while uid in used:
        uid += '_'
    while geom in used:
        geom += '_'
    while projected in used:
        projected += '_'
    quote = QgsSQLStatement.quotedIdentifier
    columns = ''.join(quote(name) + ', ' for name in fields)
    definition = QgsVirtualLayerDefinition()
    definition.addSource('src', layer.id())
    definition.setUid(uid)
    definition.setGeometryField(geom)
    definition.setGeometrySrid(3857)
    definition.setGeometryWkbType(QgsWkbTypes.MultiPolygon)
    definition.setQuery(_DISPLAY_QUERY.substitute(
        columns=columns, uid=quote(uid), geom=quote(geom),
        projected=quote(projected), step=float(step),
        srid=int(crs.postgisSrid()), half_world=float(HALF_WORLD)))
    display = QgsVectorLayer(definition.toString(), layer.name(), 'virtual')
    if not display.isValid():
        return layer
    style = QgsMapLayerStyle()
    style.readFromLayer(layer)
    style.writeToLayer(display)
    display.selectByIds(layer.selectedFeatureIds())
    return display


def tile_operations(layers, destination, context):
    """Keep the PROJ operation and datum chosen by QGIS for each CRS."""
    result = []
    seen = []
    for layer in layers:
        if not isinstance(layer, QgsVectorLayer):
            continue
        src = layer.crs()
        line = layer.geometryType() == QgsWkbTypes.LineGeometry
        # Polar stereographic linework can cross the cut of Web Mercator.
        params = src.toProj().split() if line else []
        polar = '+proj=stere' in params and (
            '+lat_0=90' in params or '+lat_0=-90' in params)
        bounds = layer.extent()
        # Some geographic datasets have a seam rounded a fraction of a
        # degree beyond 180. PROJ otherwise moves it an entire world.
        rounded = src.authid() == 'EPSG:4326' and (
            -180.000001 <= bounds.xMinimum() <= bounds.xMaximum() <= 180.000001
            and (bounds.xMinimum() < -180 or bounds.xMaximum() > 180))
        if not (polar or rounded) or src in seen or bounds.isNull():
            continue
        transform = QgsCoordinateTransform(src, destination, context)
        try:
            if polar:
                to_geo = QgsCoordinateTransform(
                    src, QgsCoordinateReferenceSystem('EPSG:4326'), context)
                box = to_geo.transformBoundingBox(
                    bounds, Qgis.TransformDirection.Forward, True)
                if -180 < box.xMinimum() <= box.xMaximum() < 180:
                    continue
            transform.transform(bounds.center())
        except QgsCsException as error:
            logging.getLogger(__name__).debug("Layer %s: %s", layer.id(),
                                              error)
            continue
        operation = transform.instantiatedCoordinateOperationDetails().proj
        prefix, separator, last = operation.rpartition(' +step ')
        if not separator or not last.startswith('+proj=webmerc '):
            continue
        seen.append(src)
        result.append((src, prefix, last, polar))
    return result


def tile_context(context, destination, operations, longitude):
    """Put the cut opposite the tile and retain its EPSG:3857 bounds."""
    for src, prefix, last, polar in operations:
        if polar:
            prefix += (' +step +proj=longlat +ellps=WGS84'
                       f' +lon_wrap={longitude}')
        operation = prefix + ' +step ' + last + ' +over'
        context.addCoordinateOperation(src, destination, operation)
    return context
