"""围面后将 WGS84 几何转换为高德坐标；算法授权见 COORDTRANSFORM-LICENSE。"""
import math


def to_gcj02(point):
    lon, lat = point[:2]
    if lon <= 73.66 or lon >= 135.05 or lat <= 3.86 or lat >= 53.55:
        return list(point)
    x, y = lon - 105, lat - 35
    pi = math.pi
    dlat = -100 + 2*x + 3*y + .2*y*y + .1*x*y + .2*math.sqrt(abs(x))
    dlat += (20*math.sin(6*x*pi) + 20*math.sin(2*x*pi))*2/3
    dlat += (20*math.sin(y*pi) + 40*math.sin(y/3*pi))*2/3
    dlat += (160*math.sin(y/12*pi) + 320*math.sin(y*pi/30))*2/3
    dlon = 300 + x + 2*y + .1*x*x + .1*x*y + .1*math.sqrt(abs(x))
    dlon += (20*math.sin(6*x*pi) + 20*math.sin(2*x*pi))*2/3
    dlon += (20*math.sin(x*pi) + 40*math.sin(x/3*pi))*2/3
    dlon += (150*math.sin(x/12*pi) + 300*math.sin(x/30*pi))*2/3
    rad = lat/180*pi
    eccentricity = 0.00669342162296594323
    axis = 6378245.0
    magic = 1 - eccentricity*math.sin(rad)**2
    root = math.sqrt(magic)
    dlat = dlat*180/((axis*(1-eccentricity))/(magic*root)*pi)
    dlon = dlon*180/(axis/root*math.cos(rad)*pi)
    return [lon + dlon, lat + dlat, *point[2:]]


def transform_coordinates(value):
    if isinstance(value[0], (int, float)):
        return to_gcj02(value)
    return [transform_coordinates(child) for child in value]


def prepare_amap(spec):
    """仅转换 WGS84 Spec，点、线、面及补线统一转换，原始响应保持不变。"""
    if spec['coordinateSystem'] != 'WGS84':
        return
    for place in spec['entities']['places']:
        place['position'] = to_gcj02(place['position'])
    for kind in ['routes', 'regions']:
        for entity in spec['entities'][kind]:
            geometry = entity['geometry']
            geometry['coordinates'] = transform_coordinates(geometry['coordinates'])
            if 'labelPosition' in entity:
                entity['labelPosition'] = to_gcj02(entity['labelPosition'])
    spec['coordinateSystem'] = 'GCJ-02'


def to_wgs84(point):
    """Iteratively invert the same GCJ02 transform used for display."""
    original = list(point)
    for _ in range(12):
        projected = to_gcj02(original)
        original[0] -= projected[0] - point[0]
        original[1] -= projected[1] - point[1]
    return original
