import pytest

from planner.risk import (
    RAIN_BANDS,
    SNOW_BANDS,
    WIND_BANDS,
    classify,
    score_weather,
)


@pytest.mark.parametrize(
    ("wind", "level"),
    [
        (0, "low"),
        (24.99, "low"),
        (25, "moderate"),
        (34.99, "moderate"),
        (35, "high"),
        (44.99, "high"),
        (45, "severe"),
        (54.99, "severe"),
        (55, "no_travel"),
        (80, "no_travel"),
        (-3, "low"),
    ],
)
def test_wind_bands(wind, level):
    assert classify(wind, WIND_BANDS) == level


@pytest.mark.parametrize(
    ("rain", "level"),
    [
        (0, "low"),
        (0.099, "low"),
        (0.10, "moderate"),
        (0.249, "moderate"),
        (0.25, "high"),
        (0.499, "high"),
        (0.50, "severe"),
        (1.00, "severe"),
        (1.001, "no_travel"),
    ],
)
def test_rain_bands(rain, level):
    assert classify(rain, RAIN_BANDS) == level


@pytest.mark.parametrize(
    ("snow", "level"),
    [
        (0, "low"),
        (0.49, "low"),
        (0.5, "moderate"),
        (0.99, "moderate"),
        (1.0, "high"),
        (1.99, "high"),
        (2.0, "severe"),
        (3.0, "severe"),
        (3.01, "no_travel"),
    ],
)
def test_snow_bands(snow, level):
    assert classify(snow, SNOW_BANDS) == level


@pytest.mark.parametrize(
    ("wind", "load", "wind_risk", "note"),
    [
        (54.9, 30_000, "severe", ""),
        (45, 30_000.01, "no_travel", "30,000"),
        (44.99, 40_000, "high", ""),
        (35, 40_000.01, "severe", "40,000"),
        (34.99, 80_000, "moderate", ""),
        (55, 1, "no_travel", ""),
        (10, 80_000, "low", ""),
    ],
)
def test_load_only_raises_wind_risk(wind, load, wind_risk, note):
    scored = score_weather(wind, 0, 0, load)
    assert scored.wind_risk == wind_risk
    assert scored.level == wind_risk
    if note:
        assert note in scored.load_note
    else:
        assert scored.load_note == ""


def test_checkpoint_risk_is_the_worst_condition():
    scored = score_weather(wind_mph=10, rain_in_hr=0.3, snow_in_hr=0.6, load_lbs=10_000)
    assert scored.wind_risk == "low"
    assert scored.rain_risk == "high"
    assert scored.snow_risk == "moderate"
    assert scored.level == "high"


def test_load_upgrade_can_become_the_checkpoint_risk():
    scored = score_weather(wind_mph=36, rain_in_hr=0, snow_in_hr=0, load_lbs=45_000)
    assert scored.wind_risk == "severe"
    assert scored.level == "severe"
    assert "40,000" in scored.load_note
