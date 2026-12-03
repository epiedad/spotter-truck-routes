from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import date, datetime, timezone

from planner.errors import PlanError
from planner.geo import LatLon
from planner.http import request_json
from planner.risk import split_precip

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
BATCH_SIZE = 50


@dataclass(frozen=True)
class Observation:
    wind_mph: float
    rain_in_hr: float
    snow_in_hr: float


@dataclass(frozen=True)
class HourlySeries:
    times: tuple[datetime, ...]
    wind_mph: tuple[float, ...]
    precip_mm: tuple[float, ...]
    snowfall_cm: tuple[float, ...]


def fetch_hourly(points: list[LatLon], start: date, end: date) -> list[HourlySeries]:
    if not points:
        return []
    unique: list[LatLon] = []
    index_of: dict[tuple[float, float], int] = {}
    mapped: list[int] = []
    for point in points:
        key = (round(point.lat, 3), round(point.lon, 3))
        if key not in index_of:
            index_of[key] = len(unique)
            unique.append(point)
        mapped.append(index_of[key])

    chunks = [unique[index : index + BATCH_SIZE] for index in range(0, len(unique), BATCH_SIZE)]
    fetched: list[list[HourlySeries] | None] = [None] * len(chunks)
    if len(chunks) == 1:
        fetched[0] = _fetch_chunk(chunks[0], start, end)
    else:
        workers = min(4, len(chunks))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(_fetch_chunk, chunk, start, end): index for index, chunk in enumerate(chunks)}
            for future in as_completed(futures):
                fetched[futures[future]] = future.result()

    flat = [series for chunk in fetched if chunk is not None for series in chunk]
    if len(flat) != len(unique):
        raise PlanError("The weather service returned an unexpected response.", 502)
    return [flat[index] for index in mapped]


def observation_at(series: HourlySeries, moment: datetime) -> Observation:
    """Use the forecast hour that contains this time.

    Hourly precipitation and snowfall are totals for that clock hour.
    """
    hour = moment.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
    try:
        index = series.times.index(hour)
    except ValueError as exc:
        raise PlanError(
            "The forecast does not cover one of the times on this trip. Choose an earlier departure.",
            400,
        ) from exc
    rain_in_hr, snow_in_hr = split_precip(series.precip_mm[index], series.snowfall_cm[index])
    return Observation(max(0.0, series.wind_mph[index]), rain_in_hr, snow_in_hr)


def _fetch_chunk(points: list[LatLon], start: date, end: date) -> list[HourlySeries]:
    params = {
        "latitude": ",".join(f"{point.lat:.4f}" for point in points),
        "longitude": ",".join(f"{point.lon:.4f}" for point in points),
        "hourly": "wind_speed_10m,precipitation,snowfall",
        "wind_speed_unit": "mph",
        "timezone": "UTC",
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
    }
    payload = request_json("GET", FORECAST_URL, service="weather service", timeout=30, params=params)
    rows = payload if isinstance(payload, list) else [payload]
    if len(rows) != len(points):
        raise PlanError("The weather service returned an unexpected response.", 502)
    return [parse_series(row) for row in rows]


def parse_series(row: dict) -> HourlySeries:
    hourly = row.get("hourly") if isinstance(row, dict) else None
    if not isinstance(hourly, dict):
        raise PlanError("The weather service returned an unreadable response.", 502)
    times = tuple(_parse_hour(value) for value in hourly.get("time") or [])
    wind = _filled(hourly.get("wind_speed_10m") or [], "wind")
    precip = _filled(hourly.get("precipitation") or [], "precipitation")
    snow = _filled(hourly.get("snowfall") or [], "snowfall")
    if not (len(times) == len(wind) == len(precip) == len(snow)) or not times:
        raise PlanError("The weather service returned an unreadable response.", 502)
    return HourlySeries(times, wind, precip, snow)


def _parse_hour(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _filled(values: list, label: str) -> tuple[float, ...]:
    if not values or all(value is None for value in values):
        raise PlanError(f"The weather service is missing {label} for part of this trip.", 502)
    first = next(float(value) for value in values if value is not None)
    filled = []
    last = first
    for value in values:
        if value is None:
            filled.append(last)
        else:
            last = float(value)
            filled.append(last)
    return tuple(filled)
