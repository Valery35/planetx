# -*- coding: utf-8 -*-
# PlanetX - трёхмерный глобус для QGIS.
# Copyright (C) 2026 ООО «Информ++». Лицензия GNU GPL версии 3.
import json
import math

# Keep the network footprint bounded even in dense cities.
_GBIF = ('https://api.gbif.org/v1/occurrence/search?hasCoordinate=true'
         '&hasGeospatialIssue=false&limit=200')
_USGS = ('https://api.waterdata.usgs.gov/ogcapi/v1/collections/'
         'latest-continuous/items?f=json&limit=200&parameter_code=')
FEEDS = {
    'gbif': (_GBIF, 0.025, 'gbif', [51, 201, 97]),
    'flora': (_GBIF + '&taxonKey=6', 0.025, 'gbif', [67, 181, 79]),
    'birds': (_GBIF + '&taxonKey=212', 0.025, 'gbif', [255, 202, 63]),
    'mammals': (_GBIF + '&taxonKey=359', 0.025, 'gbif', [235, 141, 74]),
    'fish': (_GBIF + '&taxonKey=204', 0.025, 'gbif', [65, 182, 232]),
    'insects': (_GBIF + '&taxonKey=216', 0.025, 'gbif', [208, 235, 51]),
    'fungi': (_GBIF + '&taxonKey=5', 0.025, 'gbif', [203, 121, 241]),
    'gulls': (_GBIF + '&datasetKey=df50c722-070a-4c6a-a260-3a186ce72fe1'
              '&organismID=L907124', 0, 'gbif', [248, 159, 36]),
    'flow_us': (_USGS + '00060', 1, 'flow_us', [46, 170, 255]),
    'stage_us': (_USGS + '00065', 1, 'flow_us', [25, 212, 190]),
    'tides': ('https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/'
              'stations.json?type=waterlevels', 0, 'tides', [70, 180, 255]),
    'cyclones': ('https://services9.arcgis.com/RHVPKKiFTONKtxq3/arcgis/'
                 'rest/services/Active_Hurricanes_v1/FeatureServer/0/query'
                 '?where=1%3D1&outFields=*&outSR=4326&f=geojson',
                 0, 'cyclones', [255, 87, 48]),
    'dust_pm': ('https://data.sensor.community/airrohr/v1/filter/box=',
                0.1, 'dust_pm', [237, 165, 46]),
}

SCHEMA = {'gbif': ('results',
          'decimalLatitude',
          'decimalLongitude',
          'scientificName',
          {'gbif_id': 'key',
           'species': 'species',
           'date': 'eventDate',
           'accuracy_m': 'coordinateUncertaintyInMeters',
           'observer': 'recordedBy',
           'license': 'license',
           'dataset': 'datasetKey',
           'animal': 'organismID',
           'photo': 'media/0/identifier',
           'photo_by': 'media/0/creator',
           'photo_lic': 'media/0/license'}),
 'flow_us': ('features',
             'geometry/coordinates/1',
             'geometry/coordinates/0',
             'properties/monitoring_location_id',
             {'date': 'properties/time',
              'value': 'properties/value',
              'units': 'properties/unit_of_measure',
              'status': 'properties/approval_status',
              'parameter': 'properties/parameter_code'}),
 'cyclones': ('features',
              'geometry/coordinates/1',
              'geometry/coordinates/0',
              'properties/STORMNAME',
              {'issue': 'properties/ADVDATE',
               'valid': 'properties/VALIDTIME',
               'lead_h': 'properties/TAU',
               'wind_kt': 'properties/MAXWIND',
               'gust_kt': 'properties/GUST',
               'basin': 'properties/BASIN',
               'source': 'properties/STORMSRC'}),
 'tides': ('stations',
           'lat',
           'lng',
           'name',
           {'station': 'id', 'tide_type': 'tideType', 'state': 'state'}),
 'dust_pm': ('',
             'location/latitude',
             'location/longitude',
             'sensor/id',
             {'date': 'timestamp',
              'sensor': 'sensor/sensor_type/name',
              'country': 'location/country'})}

def urls(key, lat, lon, distance):
    url, step, _, _ = FEEDS[key]
    if key == 'cyclones':
        return (url.replace('/0/query', '/4/query'), url)
    if not step:
        return (url,)
    if distance > {0.025: 15000, 0.1: 30000, 1: 150000}[step]:
        return ()
    h = step if distance > step * 100000 else step / 4
    x = math.floor(((lon + 180) % 360 - 180) / h) * h + h / 2
    y = math.floor(lat / h) * h + h / 2
    s, n = max(-90, y - h), min(90, y + h)
    w, e = x - h, x + h
    boxes = [(max(-180, w), min(180, e))]
    if w < -180:
        boxes.append((w + 360, 180))
    if e > 180:
        boxes.append((-180, e - 360))
    def query(a, b):
        if key == 'dust_pm':
            return f'{s:.6f},{a:.6f},{n:.6f},{b:.6f}'
        if step == 1:
            return f'&bbox={a:.6f},{s:.6f},{b:.6f},{n:.6f}'
        return (f'&decimalLatitude={s:.6f},{n:.6f}'
                f'&decimalLongitude={a:.6f},{b:.6f}')
    return tuple(url + query(a, b) for a, b in boxes)


def field(obj, path):
    for k in path.split('/'):
        if isinstance(obj, dict):
            obj = obj.get(k)
        elif isinstance(obj, list) and k.isdigit() and int(k) < len(obj):
            obj = obj[int(k)]
        else:
            return ''
    return str(obj) if isinstance(obj, (str, float, int)) else ''


def parse(key, data):
    kind = FEEDS[key][2]
    root, lat, lon, title, cols = SCHEMA[kind]
    doc = json.loads(data)
    rows = doc.get(root) if root and isinstance(doc, dict) else doc
    if not isinstance(rows, list):
        raise ValueError('invalid feed')
    points = {}
    for r in rows:
        try:
            x, y = float(field(r, lon)), float(field(r, lat))
        except ValueError:
            x = y = math.nan
        if not (-180 <= x <= 180 and -90 <= y <= 90):
            continue
        a = {name: field(r, path) for name, path in cols.items()}
        name = field(r, title)
        if kind == 'gbif':
            if key == 'gulls' and a['animal'] != 'L907124':
                continue
            a['record'] = 'https://www.gbif.org/occurrence/' + a['gbif_id']
            if not a['photo'].startswith('https://'):
                a['photo'] = ''
        if kind == 'tides':
            if not r.get('tidal'):
                continue
            a.update(obs_utc='', m_mllw='', hilo_utc_m='')
            a['levels'] = ("https://tidesandcurrents.noaa.gov/waterlevels.ht"
                           "ml?id="
                           + a['station'])
            a['forecast'] = ("https://tidesandcurrents.noaa.gov/noaatidepred"
                             "ictions.html?id="
                             + a['station'])
        if kind == 'flow_us':
            a['graph'] = ('https://waterdata.usgs.gov/monitoring-location/'
                          + name + '/')
        if kind == 'dust_pm':
            if field(r, 'location/indoor') != '0':
                continue
            vals = {field(v, 'value_type'): field(v, 'value')
                    for v in r.get('sensordatavalues') or []}
            a.update(pm25=vals.get('P2', ''), pm10=vals.get('P1', ''))
            if not (a['pm25'] or a['pm10']):
                continue
        idx = name if kind in ('dust_pm', 'flow_us') else len(points)
        if (idx not in points
                or a.get('date', '') > points[idx][2].get('date', '')):
            points[idx] = x, y, dict(name=name, **a)
    return list(points.values())


def tidal_urls(station):
    root = 'https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?'
    params = ('&station=' + station + '&datum=MLLW&time_zone=gmt'
              '&units=metric&format=json')
    return [root + 'product=water_level&date=latest' + params,
            root + 'product=predictions&date=today&interval=hilo' + params]


def tide_values(payload, attrs):
    doc = json.loads(payload)
    if doc.get('data') and field(doc, 'metadata/id') == attrs['station']:
        row = doc['data'][-1]
        attrs.update(obs_utc=field(row, 't'), m_mllw=field(row, 'v'))
    if doc.get('predictions'):
        attrs['hilo_utc_m'] = ' / '.join(
            ' '.join(field(r, k) for k in ('t', 'type', 'v'))
            for r in doc['predictions'])
