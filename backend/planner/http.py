import time

import requests

from planner.errors import PlanError

HEADERS = {"User-Agent": "SpotterTruckRouting/1.0 (weather-aware truck routing)"}
RETRYABLE = {429, 502, 503}


def request_json(method: str, url: str, *, service: str, timeout: float, **kwargs):
    """Call a JSON API. One retry covers a brief outage from a public service."""
    last_error = None
    for attempt in range(2):
        try:
            response = requests.request(method, url, headers=HEADERS, timeout=timeout, **kwargs)
        except requests.RequestException as exc:
            last_error = exc
            if attempt == 0:
                time.sleep(0.4)
                continue
            raise PlanError(f"The {service} is unavailable. Try again in a moment.", 502) from exc
        if response.status_code in RETRYABLE or response.status_code >= 500:
            if attempt == 0 and response.status_code in RETRYABLE:
                time.sleep(0.4)
                continue
            raise PlanError(f"The {service} is unavailable. Try again in a moment.", 502)
        try:
            return response.json()
        except ValueError as exc:
            raise PlanError(f"The {service} returned an unreadable response.", 502) from exc
    raise PlanError(f"The {service} is unavailable. Try again in a moment.", 502) from last_error
