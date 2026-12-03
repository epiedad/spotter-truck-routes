from __future__ import annotations

from dataclasses import dataclass

# Heatmap cells store these indexes. The browser color list uses the same order.
RISK_SCALE = ("low", "moderate", "high", "severe", "no_travel")
RISK_SCORE = {level: index + 1 for index, level in enumerate(RISK_SCALE)}

MM_PER_INCH = 25.4
CM_PER_INCH = 2.54


@dataclass(frozen=True)
class Band:
    level: str
    lower: float
    upper: float | None
    upper_inclusive: bool


@dataclass(frozen=True)
class WeatherScore:
    level: str
    wind_mph: float
    wind_risk: str
    rain_in_hr: float
    rain_risk: str
    snow_in_hr: float
    snow_risk: str
    load_note: str


def _bands(*rows: tuple[str, float, float | None, bool]) -> tuple[Band, ...]:
    return tuple(Band(*row) for row in rows)


# A shared boundary belongs to the more severe band. Rain at 1.00 in/hr and snow
# at 3.0 in/hr stay severe: no-travel for those is defined as strictly greater.
WIND_BANDS = _bands(
    ("low", 0, 25, False),
    ("moderate", 25, 35, False),
    ("high", 35, 45, False),
    ("severe", 45, 55, False),
    ("no_travel", 55, None, False),
)
RAIN_BANDS = _bands(
    ("low", 0, 0.10, False),
    ("moderate", 0.10, 0.25, False),
    ("high", 0.25, 0.50, False),
    ("severe", 0.50, 1.00, True),
    ("no_travel", 1.00, None, False),
)
SNOW_BANDS = _bands(
    ("low", 0, 0.5, False),
    ("moderate", 0.5, 1.0, False),
    ("high", 1.0, 2.0, False),
    ("severe", 2.0, 3.0, True),
    ("no_travel", 3.0, None, False),
)


def classify(value: float, bands: tuple[Band, ...]) -> str:
    reading = max(0.0, value)
    for band in bands:
        if reading < band.lower:
            continue
        if band.upper is None:
            return band.level
        if band.upper_inclusive and reading <= band.upper:
            return band.level
        if not band.upper_inclusive and reading < band.upper:
            return band.level
    raise ValueError(f"No risk band covers {value}")


def adjust_wind_for_load(wind_mph: float, level: str, load_lbs: float) -> str:
    """Load rules only raise wind risk. They never lower it."""
    wind = max(0.0, wind_mph)
    if wind >= 55:
        return "no_travel"
    if wind >= 45 and load_lbs > 30_000:
        return "no_travel"
    if wind >= 35 and load_lbs > 40_000:
        return "severe"
    return level


def worst(levels) -> str:
    return max(levels, key=lambda level: RISK_SCALE.index(level))


def split_precip(precip_mm: float, snowfall_cm: float) -> tuple[float, float]:
    """Return (rain in/hr, snow in/hr). Snowfall replaces rain for that hour.

    Open-Meteo reports liquid-equivalent precipitation and snowfall depth
    separately. Scoring both would count one storm twice.
    """
    snow_in = max(0.0, snowfall_cm) / CM_PER_INCH
    if snow_in > 0:
        return 0.0, snow_in
    return max(0.0, precip_mm) / MM_PER_INCH, 0.0


def load_note(wind_mph: float, base_level: str, adjusted_level: str, load_lbs: float) -> str:
    if adjusted_level == base_level:
        return ""
    wind = max(0.0, wind_mph)
    if adjusted_level == "no_travel" and 45 <= wind < 55 and load_lbs > 30_000:
        return f"Wind {wind:.0f} mph with a load over 30,000 lb is no travel."
    if adjusted_level == "severe" and 35 <= wind < 45 and load_lbs > 40_000:
        return f"Wind {wind:.0f} mph with a load over 40,000 lb is severe."
    return ""


def score_weather(wind_mph: float, rain_in_hr: float, snow_in_hr: float, load_lbs: float) -> WeatherScore:
    base_wind = classify(wind_mph, WIND_BANDS)
    wind_risk = adjust_wind_for_load(wind_mph, base_wind, load_lbs)
    rain_risk = classify(rain_in_hr, RAIN_BANDS)
    snow_risk = classify(snow_in_hr, SNOW_BANDS)
    return WeatherScore(
        level=worst((wind_risk, rain_risk, snow_risk)),
        wind_mph=max(0.0, wind_mph),
        wind_risk=wind_risk,
        rain_in_hr=max(0.0, rain_in_hr),
        rain_risk=rain_risk,
        snow_in_hr=max(0.0, snow_in_hr),
        snow_risk=snow_risk,
        load_note=load_note(wind_mph, base_wind, wind_risk, load_lbs),
    )
