from datetime import datetime, timedelta, timezone

import pytest

from planner.errors import PlanError
from planner.geocode import parse_places, search_places
from planner.weather import HourlySeries, observation_at, parse_series


def test_observation_uses_the_hour_that_contains_the_eta():
    times = tuple(datetime(2026, 12, 2, hour, tzinfo=timezone.utc) for hour in range(24))
    series = HourlySeries(
        times,
        tuple(float(hour) for hour in range(24)),
        tuple(0.0 for _ in range(24)),
        tuple(0.0 for _ in range(24)),
    )
    observed = observation_at(series, datetime(2026, 12, 2, 14, 59, tzinfo=timezone.utc))
    assert observed.wind_mph == 14


def test_snowfall_is_not_also_scored_as_rain():
    hour = datetime(2026, 12, 2, tzinfo=timezone.utc)
    series = HourlySeries((hour,), (5,), (25.4,), (2.54,))
    observed = observation_at(series, hour + timedelta(minutes=20))
    assert observed.wind_mph == 5
    assert observed.rain_in_hr == 0
    assert observed.snow_in_hr == pytest.approx(1)


def test_rain_converts_millimetres_to_inches():
    hour = datetime(2026, 12, 2, tzinfo=timezone.utc)
    series = HourlySeries((hour,), (0,), (2.54,), (0,))
    assert observation_at(series, hour).rain_in_hr == pytest.approx(0.1)


def test_missing_forecast_hour_is_an_error():
    series = HourlySeries((datetime(2026, 12, 2, tzinfo=timezone.utc),), (1,), (0,), (0,))
    with pytest.raises(PlanError, match="does not cover"):
        observation_at(series, datetime(2026, 12, 2, 3, tzinfo=timezone.utc))


def test_parse_series_fills_missing_samples_from_neighbors():
    series = parse_series(
        {
            "hourly": {
                "time": ["2026-12-02T00:00", "2026-12-02T01:00", "2026-12-02T02:00"],
                "wind_speed_10m": [None, 10, None],
                "precipitation": [1, None, 3],
                "snowfall": [0, 0, 0],
            }
        }
    )
    assert series.wind_mph == (10, 10, 10)
    assert series.precip_mm == (1, 1, 3)


def test_place_labels_skip_incomplete_rows():
    places = parse_places(
        {
            "features": [
                {
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [-96.8, 32.7]},
                    "properties": {
                        "name": "Dallas",
                        "state": "Texas",
                        "country": "United States",
                        "osm_value": "city",
                    },
                },
                {
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [-87.6, 41.8]},
                    "properties": {
                        "name": "Chicago Avenue",
                        "state": "Illinois",
                        "country": "United States",
                        "osm_value": "residential",
                    },
                },
                {"type": "Feature", "properties": {"name": "Broken"}},
            ]
        },
        "dal",
    )
    assert places == [{"label": "Dallas, Texas, United States", "lat": 32.7, "lon": -96.8}]


def test_short_place_query_does_not_call_the_network(monkeypatch):
    def fail(*_args, **_kwargs):
        raise AssertionError("place search should not run")

    monkeypatch.setattr("planner.geocode.request_json", fail)
    assert search_places("  ") == []
