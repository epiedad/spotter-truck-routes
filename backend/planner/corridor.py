from __future__ import annotations

from planner.geo import LatLon, bearing_degrees, destination, haversine_miles
from planner.sampling import measure_track, point_at

# Spacing stays under twice the drawn radius so the corridor reads as one field.
STATION_MILES = 24
OFFSETS_MILES = (0, 16, -16)
MAX_POINTS = 420
DEDUP_MILES = 8


def build_corridor(routes: list[list[LatLon]]) -> list[LatLon]:
    grouped = [_stations(coords) for coords in routes if len(coords) >= 2]
    if not grouped:
        return []
    unique: list[LatLon] = []
    longest = max(len(group) for group in grouped)
    for index in range(longest):
        for group in grouped:
            if index >= len(group):
                continue
            candidate = group[index]
            if _near_existing(candidate, unique):
                continue
            unique.append(candidate)
            if len(unique) >= MAX_POINTS:
                return unique
    return unique


def _stations(coords: list[LatLon]) -> list[LatLon]:
    vertices = measure_track(coords)
    total = vertices[-1][1]
    points: list[LatLon] = []
    mile = 0.0
    heading = 0.0
    while True:
        point = point_at(vertices, mile)
        if mile < total:
            heading = bearing_degrees(point, point_at(vertices, min(total, mile + 1)))
        for offset in OFFSETS_MILES:
            if offset == 0:
                points.append(point)
            else:
                side = (heading + 90 if offset > 0 else heading - 90) % 360
                points.append(destination(point, side, abs(offset)))
        if mile >= total:
            break
        mile = min(total, mile + STATION_MILES)
    return points


def _near_existing(candidate: LatLon, kept: list[LatLon]) -> bool:
    return any(haversine_miles(candidate, point) < DEDUP_MILES for point in kept)
