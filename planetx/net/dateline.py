# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
"""Геометрия регионального слоя для тайлов по обе стороны 180°."""
from qgis.core import (Qgis, QgsCoordinateReferenceSystem,
                       QgsCoordinateTransform, QgsCsException,
                       QgsMapLayerStyle, QgsProject, QgsUnitTypes,
                       QgsVectorLayer, QgsVirtualLayerDefinition, QgsWkbTypes)

from ..core.overlay import HALF_WORLD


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
    srid = crs.postgisSrid()
    dense = f'SetSRID(densify_by_distance(geometry,{step!r}),{srid})'
    shifted = f'ST_Shift_Longitude(ST_Transform({dense},4326))'
    local = f'ShiftCoords({shifted},-180,0)'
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
    columns = ''.join('"' + name.replace('"', '""') + '", ' for name in fields)
    definition = QgsVirtualLayerDefinition()
    definition.addSource('src', layer.id())
    definition.setUid(uid)
    definition.setGeometryField(geom)
    definition.setGeometrySrid(3857)
    definition.setGeometryWkbType(QgsWkbTypes.MultiPolygon)
    definition.setQuery(
        f'SELECT {columns}{uid}, CastToMultiPolygon(ST_Collect('
        f'ShiftCoords({projected},{HALF_WORLD},0),'
        f'ShiftCoords({projected},{-HALF_WORLD},0))) AS {geom} '
        f'FROM (SELECT {columns}src.rowid AS {uid}, '
        f'ST_Transform({local},3857) AS {projected} FROM src)')
    display = QgsVectorLayer(definition.toString(), layer.name(), 'virtual')
    if not display.isValid():
        return layer
    style = QgsMapLayerStyle()
    style.readFromLayer(layer)
    style.writeToLayer(display)
    display.selectByIds(layer.selectedFeatureIds())
    return display
