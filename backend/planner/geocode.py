import threading
import time

from planner.errors import PlanError
from planner.http import request_json

# Photon is built for search-as-you-type. Open-Meteo geocoding often takes 15–30s.
GEOCODE_URL = "https://photon.komoot.io/api/"
PLACE_RANKS = {
    "city": 0,
    "town": 1,
    "municipality": 2,
    "borough": 3,
    "suburb": 4,
    "village": 5,
    "hamlet": 6,
}
CACHE_LIMIT = 128
CACHE_TTL_SECONDS = 600

_cache: dict[str, tuple[float, list[dict]]] = {}
_cache_lock = threading.Lock()


def search_places(query: str) -> list[dict]:
    text = " ".join(query.split())
    if len(text) < 2:
        return []
    if len(text) > 80:
        raise PlanError("Search text is too long.")

    key = text.casefold()
    cached = _cache_get(key)
    if cached is not None:
        return cached

    payload = request_json(
        "GET",
        GEOCODE_URL,
        service="place search",
        timeout=5,
        params={"q": text, "limit": 12, "lang": "en"},
    )
    if not isinstance(payload, dict):
        raise PlanError("The place search returned an unreadable response.", 502)
    places = parse_places(payload, text)
    _cache_put(key, places)
    return places


def parse_places(payload: dict, query: str = "") -> list[dict]:
    places = []
    seen: set[tuple[str, float, float]] = set()
    for feature in payload.get("features") or []:
        if not isinstance(feature, dict):
            continue
        props = feature.get("properties")
        geometry = feature.get("geometry")
        if not isinstance(props, dict) or not isinstance(geometry, dict):
            continue
        kind = str(props.get("osm_value") or props.get("type") or "").lower()
        if kind and kind not in PLACE_RANKS:
            continue
        coords = geometry.get("coordinates")
        if not isinstance(coords, (list, tuple)) or len(coords) < 2:
            continue
        try:
            lon = float(coords[0])
            lat = float(coords[1])
        except (TypeError, ValueError):
            continue
        label = _label(props)
        if not label:
            continue
        fingerprint = (label.casefold(), round(lat, 3), round(lon, 3))
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        places.append({"label": label, "lat": lat, "lon": lon, "_rank": PLACE_RANKS.get(kind, 9)})

    needle = query.casefold()
    places.sort(
        key=lambda place: (
            0 if place["label"].casefold().startswith(needle) else 1,
            0 if place["label"].casefold().endswith("united states") else 1,
            place["_rank"],
            place["label"],
        )
    )
    return [{"label": place["label"], "lat": place["lat"], "lon": place["lon"]} for place in places[:6]]


def _label(props: dict) -> str:
    parts = []
    for key in ("name", "state", "country"):
        value = props.get(key)
        if isinstance(value, str) and value and value not in parts:
            parts.append(value)
    return ", ".join(parts)


def _cache_get(key: str) -> list[dict] | None:
    now = time.monotonic()
    with _cache_lock:
        item = _cache.get(key)
        if item is None:
            return None
        stamped, places = item
        if now - stamped > CACHE_TTL_SECONDS:
            _cache.pop(key, None)
            return None
        return [dict(place) for place in places]


def _cache_put(key: str, places: list[dict]) -> None:
    with _cache_lock:
        if len(_cache) >= CACHE_LIMIT and key not in _cache:
            oldest = min(_cache, key=lambda name: _cache[name][0])
            _cache.pop(oldest, None)
        _cache[key] = (time.monotonic(), [dict(place) for place in places])
