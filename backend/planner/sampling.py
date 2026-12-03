from __future__ import annotations

from dataclasses import dataclass

from planner.errors import PlanError
from planner.geo import LatLon, haversine_miles

SAMPLE_MILES = (10, 25, 50)


@dataclass(frozen=True)
class Sample:
    point: LatLon
    mile: float


@dataclass(frozen=True)
class PathLeg:
    miles: float
    positions: tuple[LatLon, ...]


def measure_track(coords: list[LatLon]) -> list[tuple[LatLon, float]]:
    if len(coords) < 2:
        raise PlanError("That route could not be drawn.")
    vertices = [(coords[0], 0.0)]
    total = 0.0
    for left, right in zip(coords, coords[1:]):
        step = haversine_miles(left, right)
        if step == 0:
            continue
        total += step
        vertices.append((right, total))
    if len(vertices) < 2 or total <= 0:
        raise PlanError("That route has no travel distance.")
    return vertices


def point_at(vertices: list[tuple[LatLon, float]], mile: float) -> LatLon:
    if mile <= vertices[0][1]:
        return vertices[0][0]
    if mile >= vertices[-1][1]:
        return vertices[-1][0]
    for (left, left_mile), (right, right_mile) in zip(vertices, vertices[1:]):
        if left_mile <= mile <= right_mile:
            span = right_mile - left_mile
            if span == 0:
                return right
            fraction = (mile - left_mile) / span
            return LatLon(
                left.lat + (right.lat - left.lat) * fraction,
                left.lon + (right.lon - left.lon) * fraction,
            )
    return vertices[-1][0]


def slice_route(coords: list[LatLon], interval_miles: float) -> tuple[list[Sample], list[PathLeg]]:
    if interval_miles not in SAMPLE_MILES:
        raise PlanError("Sample weather every 10, 25, or 50 miles.")
    vertices = measure_track(coords)
    total = vertices[-1][1]
    marks = [0.0]
    mile = float(interval_miles)
    while mile < total - 1e-6:
        marks.append(mile)
        mile += interval_miles
    if total - marks[-1] > 1e-6:
        marks.append(total)

    samples = [Sample(point_at(vertices, mark), mark) for mark in marks]
    legs = [
        PathLeg(end - start, _path_between(vertices, start, end))
        for start, end in zip(marks, marks[1:])
    ]
    return samples, legs


def _path_between(vertices: list[tuple[LatLon, float]], start: float, end: float) -> tuple[LatLon, ...]:
    points = [point_at(vertices, start)]
    for point, mile in vertices:
        if start + 1e-6 < mile < end - 1e-6:
            points.append(point)
    points.append(point_at(vertices, end))
    cleaned = [points[0]]
    for point in points[1:]:
        previous = cleaned[-1]
        if abs(point.lat - previous.lat) > 1e-7 or abs(point.lon - previous.lon) > 1e-7:
            cleaned.append(point)
    return tuple(cleaned)
