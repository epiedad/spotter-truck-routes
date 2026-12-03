from __future__ import annotations

from dataclasses import dataclass
from math import asin, atan2, cos, degrees, radians, sin, sqrt

EARTH_RADIUS_MILES = 3958.7613


@dataclass(frozen=True)
class LatLon:
    lat: float
    lon: float


def haversine_miles(start: LatLon, end: LatLon) -> float:
    lat1 = radians(start.lat)
    lat2 = radians(end.lat)
    dlat = lat2 - lat1
    dlon = radians(end.lon - start.lon)
    hav = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * asin(min(1.0, sqrt(hav)))


def bearing_degrees(start: LatLon, end: LatLon) -> float:
    lat1 = radians(start.lat)
    lat2 = radians(end.lat)
    dlon = radians(end.lon - start.lon)
    east = sin(dlon) * cos(lat2)
    north = cos(lat1) * sin(lat2) - sin(lat1) * cos(lat2) * cos(dlon)
    return (degrees(atan2(east, north)) + 360) % 360


def destination(start: LatLon, bearing: float, miles: float) -> LatLon:
    angular = miles / EARTH_RADIUS_MILES
    theta = radians(bearing)
    lat1 = radians(start.lat)
    lon1 = radians(start.lon)
    lat2 = asin(sin(lat1) * cos(angular) + cos(lat1) * sin(angular) * cos(theta))
    lon2 = lon1 + atan2(
        sin(theta) * sin(angular) * cos(lat1),
        cos(angular) - sin(lat1) * sin(lat2),
    )
    longitude = (degrees(lon2) + 540) % 360 - 180
    return LatLon(degrees(lat2), longitude)


def decode_polyline(encoded: str, precision: int = 6) -> list[LatLon]:
    """Decode a Google-style polyline. Valhalla shapes use precision 6."""
    index = 0
    lat = 0
    lon = 0
    factor = 10**precision
    points: list[LatLon] = []
    length = len(encoded)
    while index < length:
        deltas = []
        for _ in range(2):
            shift = 0
            result = 0
            while True:
                chunk = ord(encoded[index]) - 63
                index += 1
                result |= (chunk & 0x1F) << shift
                shift += 5
                if chunk < 0x20:
                    break
            deltas.append(~(result >> 1) if result & 1 else result >> 1)
        lat += deltas[0]
        lon += deltas[1]
        points.append(LatLon(lat / factor, lon / factor))
    return points
