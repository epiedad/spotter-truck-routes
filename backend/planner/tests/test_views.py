import json

from planner.errors import PlanError


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"ok": True}


def test_plan_rejects_invalid_json(client):
    response = client.post("/api/plan", data="{", content_type="application/json")
    assert response.status_code == 400
    assert "JSON" in response.json()["error"]


def test_plan_returns_service_errors(client, monkeypatch):
    def fail(_payload):
        raise PlanError("No truck route was found between those places.")

    monkeypatch.setattr("planner.views.plan_trip", fail)
    response = client.post("/api/plan", data=json.dumps({}), content_type="application/json")
    assert response.status_code == 400
    assert response.json()["error"].startswith("No truck route")


def test_plan_returns_the_planner_payload(client, monkeypatch):
    monkeypatch.setattr("planner.views.plan_trip", lambda payload: {"load_lbs": payload["load_lbs"], "routes": []})
    response = client.post(
        "/api/plan",
        data=json.dumps({"load_lbs": 12000}),
        content_type="application/json",
    )
    assert response.status_code == 200
    assert response.json()["load_lbs"] == 12000


def test_geocode_endpoint(client, monkeypatch):
    monkeypatch.setattr(
        "planner.views.search_places",
        lambda _query: [{"label": "Dallas, Texas, United States", "lat": 32.7, "lon": -96.8}],
    )
    response = client.get("/api/geocode", {"q": "Dallas"})
    assert response.status_code == 200
    assert response.json()["results"][0]["label"].startswith("Dallas")
