import math

import pytest

from planner.errors import PlanError
from planner.geo import EARTH_RADIUS_MILES, LatLon, bearing_degrees, decode_polyline, destination
from planner.sampling import slice_route


def north_line(miles: float, step: float) -> list[LatLon]:
    start = LatLon(40, -100)
    points = [start]
    walked = 0.0
    while walked < miles:
        walked = min(miles, walked + step)
        points.append(destination(start, 0, walked))
    return points


def test_one_degree_north_matches_the_sphere():
    start = LatLon(40, -100)
    miles = EARTH_RADIUS_MILES * math.pi / 180
    end = destination(start, 0, miles)
    assert end.lat == pytest.approx(41, abs=0.01)
    assert end.lon == pytest.approx(-100, abs=0.01)
    assert bearing_degrees(start, end) == pytest.approx(0, abs=0.2)


def test_polyline_decoder_matches_the_known_vector():
    points = decode_polyline("_p~iF~ps|U_ulLnnqC_mqNvxq`@", precision=5)
    assert points[0] == LatLon(38.5, -120.2)
    assert points[1].lat == pytest.approx(40.7)
    assert points[1].lon == pytest.approx(-120.95)
    assert points[2].lat == pytest.approx(43.252)
    assert points[2].lon == pytest.approx(-126.453)


def test_samples_land_on_the_requested_interval():
    samples, legs = slice_route(north_line(100, 10), 25)
    miles = [sample.mile for sample in samples]
    assert miles[0] == 0
    assert miles[-1] == pytest.approx(100, abs=0.02)
    assert miles[1:-1] == pytest.approx([25, 50, 75], abs=0.02)
    assert sum(leg.miles for leg in legs) == pytest.approx(miles[-1])
    vertex = north_line(100, 10)[1]
    assert any(
        abs(point.lat - vertex.lat) < 1e-6 and abs(point.lon - vertex.lon) < 1e-6
        for point in legs[0].positions
    )


def test_short_route_still_has_a_start_and_end():
    samples, legs = slice_route(north_line(12, 12), 50)
    assert len(samples) == 2
    assert samples[0].mile == 0
    assert samples[1].mile == pytest.approx(12, abs=0.05)
    assert len(legs) == 1
    assert legs[0].miles == pytest.approx(12, abs=0.05)


def test_unknown_interval_is_rejected():
    with pytest.raises(PlanError, match="10, 25, or 50"):
        slice_route(north_line(12, 12), 15)
