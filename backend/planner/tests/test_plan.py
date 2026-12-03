from datetime import datetime, timedelta, timezone

import pytest

from planner.errors import PlanError
from planner.geo import LatLon, destination
from planner.plan import parse_request, plan_trip
from planner.routing import RouteOption
from planner.weather import HourlySeries


def freeze_clock(monkeypatch):
    monkeypatch.setattr("planner.plan._now", lambda: datetime(2026, 12, 1, tzinfo=timezone.utc))


def payload(**overrides):
    body = {
        "origin": {"lat": 40, "lon": -100, "label": "Start"},
        "destination": {"lat": 41, "lon": -100, "label": "End"},
        "departure": "2026-12-02T15:00:00+00:00",
        "load_lbs": 45_000,
        "sample_miles": 50,
    }
    body.update(overrides)
    return body


def test_naive_departure_uses_the_named_timezone(monkeypatch):
    freeze_clock(monkeypatch)
    request = parse_request(
        payload(departure="2026-12-02T09:00", timezone="America/Chicago", load_lbs=1_000, sample_miles=25)
    )
    assert request.departure == datetime(2026, 12, 2, 15, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"sample_miles": 15}, "10, 25, or 50"),
        ({"load_lbs": 0}, "1 and 200,000"),
        ({"load_lbs": float("nan")}, "load weight"),
        ({"origin": {"lat": 40, "lon": -100}}, "at least 1 mile"),
        ({"departure": "2026-12-20T15:00:00+00:00"}, "next 7 days"),
    ],
)
def test_request_validation(monkeypatch, overrides, message):
    freeze_clock(monkeypatch)
    body = payload(**overrides)
    if overrides.get("origin", {}).get("lat") == 40:
        body["destination"] = {"lat": 40, "lon": -100}
        with pytest.raises(PlanError, match=message):
            plan_trip(body)
        return
    with pytest.raises(PlanError, match=message):
        parse_request(body)


def _hours():
    start = datetime(2026, 12, 2, tzinfo=timezone.utc)
    return tuple(start + timedelta(hours=offset) for offset in range(24 * 4))


def _series(wind_for) -> HourlySeries:
    times = _hours()
    return HourlySeries(
        times,
        tuple(wind_for(hour) for hour in times),
        tuple(0.0 for _ in times),
        tuple(0.0 for _ in times),
    )


def test_checkpoints_use_arrival_weather_and_load_rules(monkeypatch):
    freeze_clock(monkeypatch)
    start = LatLon(40, -100)
    end = destination(start, 0, 100)
    route = RouteOption([start, end], duration_seconds=12_600, distance_miles=100)
    monkeypatch.setattr("planner.plan.fetch_routes", lambda *_args: [route])

    def wind_for(hour):
        if hour == datetime(2026, 12, 2, 16, tzinfo=timezone.utc):
            return 36.0
        if hour == datetime(2026, 12, 2, 18, tzinfo=timezone.utc):
            return 50.0
        return 10.0

    monkeypatch.setattr(
        "planner.plan.fetch_hourly",
        lambda points, _start, _end: [_series(wind_for) for _point in points],
    )

    result = plan_trip(
        payload(
            destination={"lat": end.lat, "lon": end.lon, "label": "End"},
            load_lbs=45_000,
            sample_miles=50,
        )
    )
    route_body = result["routes"][0]
    checkpoints = route_body["checkpoints"]
    middle = min(checkpoints[1:-1], key=lambda item: abs(item["mile"] - 50))

    assert checkpoints[0]["risk"] == "low"
    assert checkpoints[0]["wind_mph"] == 10
    assert middle["wind_mph"] == 36
    assert middle["wind_risk"] == "severe"
    assert "40,000" in middle["load_note"]
    assert checkpoints[-1]["wind_mph"] == 50
    assert checkpoints[-1]["risk"] == "no_travel"
    assert "30,000" in checkpoints[-1]["load_note"]
    assert route_body["miles_by_risk"]["severe"] == pytest.approx(50, abs=1)
    assert route_body["miles_by_risk"]["no_travel"] == pytest.approx(50, abs=1)
    assert sum(route_body["miles_by_risk"].values()) == pytest.approx(route_body["distance_miles"], abs=0.1)

    cell = result["corridor"]["points"][0]["risks"]
    assert len(cell) == 49
    assert cell[0] == 0
    assert cell[1] == 3
    assert cell[2] == 0
    assert cell[3] == 4


def test_equal_risk_prefers_the_shorter_route(monkeypatch):
    freeze_clock(monkeypatch)
    start = LatLon(40, -100)
    end = destination(start, 0, 80)
    routes = [
        RouteOption([start, end], duration_seconds=10_000, distance_miles=80),
        RouteOption([start, end], duration_seconds=8_000, distance_miles=80),
    ]
    monkeypatch.setattr("planner.plan.fetch_routes", lambda *_args: routes)
    calm = _series(lambda _hour: 5.0)
    monkeypatch.setattr(
        "planner.plan.fetch_hourly",
        lambda points, _start, _end: [calm for _point in points],
    )

    result = plan_trip(payload(destination={"lat": end.lat, "lon": end.lon}, load_lbs=10_000, sample_miles=25))
    assert [route["duration_seconds"] for route in result["routes"]] == [8000, 10000]
    assert result["routes"][0]["recommended"] is True
    assert result["routes"][0]["fastest"] is True
    assert result["routes"][1]["fastest"] is False
    assert result["routes"][0]["miles_by_risk"]["low"] == pytest.approx(80, abs=0.5)
