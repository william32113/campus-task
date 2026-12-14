from math import asin, cos, radians, sin, sqrt

# 建築中心取自 OpenStreetMap，實際集合位置仍以任務說明為準。
# https://www.openstreetmap.org/copyright
# 各項依序為：緯度、經度、OSM 物件連結。
LOCATIONS = {
    '中美堂': (25.0381231, 121.4318801, 'https://www.openstreetmap.org/way/251590397'),
    '理工學院': (25.0341721, 121.4321137, 'https://www.openstreetmap.org/way/366345813'),
    '濟時樓': (25.0359347, 121.4303389, 'https://www.openstreetmap.org/way/366345788'),
    '國璽樓': (25.0385141, 121.4310420, 'https://www.openstreetmap.org/way/537357524'),
    '食科系館': (25.0346568, 121.4348183, 'https://www.openstreetmap.org/way/366900846'),
    '校門口': (25.0329096, 121.4341122, 'https://www.openstreetmap.org/node/13563504362'),
}
RADIUS_METERS = 150
MAX_ACCURACY_METERS = 100


def check_in_rule(location):
    return {
        'required': location != '線上任務',
        'available': location == '線上任務' or location in LOCATIONS,
        'radiusMeters': RADIUS_METERS,
        'maxAccuracyMeters': MAX_ACCURACY_METERS,
    }


def distance_meters(latitude, longitude, target_latitude, target_longitude):
    lat1, lat2 = radians(latitude), radians(target_latitude)
    delta_lat = lat2 - lat1
    delta_lon = radians(target_longitude - longitude)
    value = sin(delta_lat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(delta_lon / 2) ** 2
    return 6371000 * 2 * asin(sqrt(min(1, max(0, value))))
