from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from planner.corridor import build_corridor
from planner.errors import PlanError
from planner.geo import LatLon, haversine_miles
from planner.recommend import RouteSummary, rank_routes, summarize
from planner.risk import RISK_SCALE, score_weather, worst
from planner.routing import ROUTER_LABEL, fetch_routes
from planner.sampling import SAMPLE_MILES, slice_route
from planner.weather import fetch_hourly, observation_at

MAX_LOAD_LBS = 200_000
FORECAST_HOURS = 49
MIN_TRIP_MILES = 1


@dataclass(frozen=True)
class PlanRequest:
    origin: LatLon
    destination: LatLon
    departure: datetime
    load_lbs: float
    sample_miles: int


@dataclass
class _BuiltRoute:
    summary: RouteSummary
    legs: list[dict]
    checkpoints: list[dict]


def plan_trip(payload: dict) -> dict:
    request = parse_request(payload)
    if haversine_miles(request.origin, request.destination) < MIN_TRIP_MILES:
        raise PlanError("Origin and destination need to be at least 1 mile apart.")

    options = fetch_routes(request.origin, request.destination, request.load_lbs)
    sliced = []
    for option in options:
        samples, legs = slice_route(option.coordinates, request.sample_miles)
        sliced.append((option, samples, legs))

    latest_eta = request.departure + timedelta(seconds=max(option.duration_seconds for option, _, _ in sliced))
    window_end = max(request.departure + timedelta(hours=FORECAST_HOURS - 1), latest_eta)
    start_date = request.departure.astimezone(timezone.utc).date()
    end_date = window_end.astimezone(timezone.utc).date()

    corridor_points = build_corridor([option.coordinates for option, _, _ in sliced])
    weather_points: list[LatLon] = []
    owners: list[tuple] = []
    for route_index, (_, samples, _) in enumerate(sliced):
        for sample_index, sample in enumerate(samples):
            weather_points.append(sample.point)
            owners.append(("checkpoint", route_index, sample_index))
    for point_index, point in enumerate(corridor_points):
        weather_points.append(point)
        owners.append(("corridor", point_index))

    series = fetch_hourly(weather_points, start_date, end_date)
    if len(series) != len(weather_points):
        raise PlanError("The weather service returned an unexpected response.", 502)
    checkpoint_series = {}
    corridor_series = [None] * len(corridor_points)
    for owner, item in zip(owners, series):
        if owner[0] == "checkpoint":
            checkpoint_series[(owner[1], owner[2])] = item
        else:
            corridor_series[owner[1]] = item

    built = [
        _score_route(route_index, option, samples, legs, request, checkpoint_series)
        for route_index, (option, samples, legs) in enumerate(sliced)
    ]
    order = rank_routes([route.summary for route in built])
    ranked = [built[index] for index in order]
    fastest = min(route.summary.duration_seconds for route in ranked)

    hours = _forecast_hours(request.departure)
    corridor = []
    for point, item in zip(corridor_points, corridor_series):
        risks = []
        for hour in hours:
            observed = observation_at(item, hour)
            scored = score_weather(observed.wind_mph, observed.rain_in_hr, observed.snow_in_hr, request.load_lbs)
            risks.append(RISK_SCALE.index(scored.level))
        corridor.append({"lat": _coord(point.lat), "lon": _coord(point.lon), "risks": risks})

    return {
        "router": ROUTER_LABEL,
        "sample_miles": request.sample_miles,
        "load_lbs": request.load_lbs,
        "departure": request.departure.isoformat(),
        "risk_scale": list(RISK_SCALE),
        "routes": [
            _serialize_route(position, route, fastest) for position, route in enumerate(ranked)
        ],
        "corridor": {
            "hours": [hour.isoformat() for hour in hours],
            "points": corridor,
        },
    }


def parse_request(payload: dict) -> PlanRequest:
    if not isinstance(payload, dict):
        raise PlanError("Request body must be a JSON object.")
    origin = _place(payload.get("origin"), "origin")
    destination = _place(payload.get("destination"), "destination")
    load_lbs = _load(payload.get("load_lbs"))
    sample_miles = payload.get("sample_miles", 25)
    if sample_miles not in SAMPLE_MILES:
        raise PlanError("Sample weather every 10, 25, or 50 miles.")
    departure = _departure(payload.get("departure"), payload.get("timezone"))
    _check_horizon(departure)
    return PlanRequest(origin, destination, departure, load_lbs, int(sample_miles))


def _score_route(route_index, option, samples, legs, request: PlanRequest, checkpoint_series) -> _BuiltRoute:
    total_miles = samples[-1].mile
    checkpoints = []
    for sample_index, sample in enumerate(samples):
        fraction = sample.mile / total_miles if total_miles else 0
        eta = request.departure + timedelta(seconds=option.duration_seconds * fraction)
        observed = observation_at(checkpoint_series[(route_index, sample_index)], eta)
        scored = score_weather(observed.wind_mph, observed.rain_in_hr, observed.snow_in_hr, request.load_lbs)
        checkpoints.append(
            {
                "lat": _coord(sample.point.lat),
                "lon": _coord(sample.point.lon),
                "mile": round(sample.mile, 2),
                "eta": eta.isoformat(),
                "risk": scored.level,
                "wind_mph": round(scored.wind_mph, 1),
                "wind_risk": scored.wind_risk,
                "rain_in_hr": round(scored.rain_in_hr, 3),
                "rain_risk": scored.rain_risk,
                "snow_in_hr": round(scored.snow_in_hr, 3),
                "snow_risk": scored.snow_risk,
                "load_note": scored.load_note,
            }
        )

    # A segment takes the worse of its two sampled ends, so a severe reading
    # counts for the miles that lead into it and the miles that leave it.
    scored_legs = []
    leg_pairs = []
    for index, leg in enumerate(legs):
        level = worst((checkpoints[index]["risk"], checkpoints[index + 1]["risk"]))
        leg_pairs.append((level, leg.miles))
        scored_legs.append(
            {
                "risk": level,
                "miles": round(leg.miles, 2),
                "positions": [[_coord(point.lat), _coord(point.lon)] for point in leg.positions],
            }
        )
    return _BuiltRoute(summarize(leg_pairs, option.duration_seconds), scored_legs, checkpoints)


def _serialize_route(position: int, route: _BuiltRoute, fastest: float) -> dict:
    summary = route.summary
    return {
        "label": f"Route {position + 1}",
        "recommended": position == 0,
        "fastest": summary.duration_seconds == fastest,
        "distance_miles": round(summary.distance_miles, 2),
        "duration_seconds": round(summary.duration_seconds),
        "average_risk": round(summary.average_risk, 3),
        "miles_by_risk": {level: round(summary.miles_by_risk[level], 2) for level in RISK_SCALE},
        "legs": route.legs,
        "checkpoints": route.checkpoints,
    }


def _forecast_hours(departure: datetime) -> list[datetime]:
    first = departure.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
    return [first + timedelta(hours=offset) for offset in range(FORECAST_HOURS)]


def _place(value, name: str) -> LatLon:
    if not isinstance(value, dict):
        raise PlanError(f"Choose an {name} from the search results.")
    try:
        lat = float(value["lat"])
        lon = float(value["lon"])
    except (KeyError, TypeError, ValueError) as exc:
        raise PlanError(f"Choose an {name} from the search results.") from exc
    if not math.isfinite(lat) or not math.isfinite(lon) or not -90 <= lat <= 90 or not -180 <= lon <= 180:
        raise PlanError(f"The {name} location is not a valid coordinate.")
    return LatLon(lat, lon)


def _load(value) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise PlanError("Enter a load weight in pounds.")
    load = float(value)
    if load <= 0 or load > MAX_LOAD_LBS:
        raise PlanError("Load weight must be between 1 and 200,000 pounds.")
    return load


def _departure(value, timezone_name) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise PlanError("Choose a departure date and time.")
    try:
        parsed = datetime.fromisoformat(value.strip())
    except ValueError as exc:
        raise PlanError("Departure time is not a valid date.") from exc
    if parsed.tzinfo is None:
        if not isinstance(timezone_name, str) or not timezone_name.strip():
            raise PlanError("Departure needs a timezone.")
        try:
            parsed = parsed.replace(tzinfo=ZoneInfo(timezone_name.strip()))
        except ZoneInfoNotFoundError as exc:
            raise PlanError("Departure timezone is not recognized.") from exc
    return parsed.astimezone(timezone.utc)


def _check_horizon(departure: datetime) -> None:
    now = _now()
    if departure < now - timedelta(hours=6):
        raise PlanError("Departure is too far in the past for the live forecast.")
    if departure > now + timedelta(days=7):
        raise PlanError("Departure must be within the next 7 days so the forecast covers the trip.")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _coord(value: float) -> float:
    return round(value, 5)
