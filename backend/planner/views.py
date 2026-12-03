import json
import logging

from django.conf import settings
from django.http import FileResponse, HttpRequest, HttpResponse, JsonResponse
from django.views.decorators.http import require_GET, require_POST

from planner.errors import PlanError
from planner.geocode import search_places
from planner.plan import plan_trip

logger = logging.getLogger(__name__)


def health(_request: HttpRequest) -> JsonResponse:
    return JsonResponse({"ok": True})


@require_GET
def geocode(request: HttpRequest) -> JsonResponse:
    try:
        results = search_places(request.GET.get("q", ""))
    except PlanError as exc:
        return _error(exc)
    return JsonResponse({"results": results})


@require_POST
def plan_view(request: HttpRequest) -> JsonResponse:
    try:
        payload = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Request body must be JSON."}, status=400)
    try:
        return JsonResponse(plan_trip(payload))
    except PlanError as exc:
        if exc.status >= 500:
            logger.warning("plan failed: %s", exc)
        return _error(exc)


def spa(_request: HttpRequest) -> HttpResponse:
    index = settings.SPA_DIR / "index.html"
    if not index.is_file():
        return JsonResponse({"error": "The web app has not been built."}, status=503)
    return FileResponse(index.open("rb"), content_type="text/html")


def _error(exc: PlanError) -> JsonResponse:
    return JsonResponse({"error": str(exc)}, status=exc.status)
