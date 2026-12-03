from __future__ import annotations

import os
from dataclasses import dataclass

from planner.errors import PlanError
from planner.geo import LatLon, decode_polyline
from planner.http import request_json

DEFAULT_VALHALLA_URL = "https://valhalla1.openstreetmap.de"
POUNDS_PER_METRIC_TON = 2204.6226218
ROUTER_LABEL = "Valhalla truck"


@dataclass(frozen=True)
class RouteOption:
    coordinates: list[LatLon]
    duration_seconds: float
    distance_miles: float


def fetch_routes(origin: LatLon, destination: LatLon, load_lbs: float) -> list[RouteOption]:
    base = os.environ.get("VALHALLA_URL", DEFAULT_VALHALLA_URL).rstrip("/")
    payload = {
        "locations": [
            {"lat": origin.lat, "lon": origin.lon},
            {"lat": destination.lat, "lon": destination.lon},
        ],
        "costing": "truck",
        "costing_options": {
            "truck": {"weight": round(load_lbs / POUNDS_PER_METRIC_TON, 2)},
        },
        "alternates": 2,
        "units": "miles",
        "directions_type": "none",
    }
    data = request_json("POST", f"{base}/route", service="routing service", timeout=45, json=payload)
    return parse_routes(data)[:3]


def parse_routes(payload: dict) -> list[RouteOption]:
    if not isinstance(payload, dict):
        raise PlanError("The routing service returned an unreadable response.", 502)
    if "trip" not in payload:
        raise PlanError(_route_error(payload), _route_status(payload))

    trips = [payload["trip"]]
    for alternate in payload.get("alternates") or []:
        trip = alternate.get("trip") if isinstance(alternate, dict) else None
        if trip:
            trips.append(trip)

    routes = []
    for trip in trips:
        coordinates = _coordinates(trip)
        if len(coordinates) < 2:
            continue
        summary = trip.get("summary") or {}
        try:
            duration = float(summary["time"])
            distance = float(summary["length"])
        except (KeyError, TypeError, ValueError) as exc:
            raise PlanError("The routing service returned an unreadable response.", 502) from exc
        if duration <= 0 or distance <= 0:
            continue
        routes.append(RouteOption(coordinates, duration, distance))
    if not routes:
        raise PlanError("No truck route was found between those places.")
    return routes


def _coordinates(trip: dict) -> list[LatLon]:
    coordinates: list[LatLon] = []
    for leg in trip.get("legs") or []:
        decoded = decode_polyline(leg.get("shape") or "", precision=6)
        if coordinates and decoded and coordinates[-1] == decoded[0]:
            decoded = decoded[1:]
        coordinates.extend(decoded)
    return coordinates


def _route_error(payload: dict) -> str:
    message = str(payload.get("error") or "").strip()
    if "No path" in message or "no path" in message.lower():
        return (
            "No truck route was found. The load may not fit a legal truck path, "
            "or the places are not connected by road."
        )
    return message or "No truck route was found between those places."


def _route_status(payload: dict) -> int:
    try:
        status = int(payload.get("status_code", 400))
    except (TypeError, ValueError):
        return 400
    if status >= 500:
        return 502
    return 400
