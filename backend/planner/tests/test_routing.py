import pytest

from planner.errors import PlanError
from planner.routing import parse_routes

SHAPE = "_p~iF~ps|U_ulLnnqC_mqNvxq`@"


def test_parse_routes_keeps_the_primary_and_alternates():
    routes = parse_routes(
        {
            "trip": {"summary": {"time": 1000, "length": 10}, "legs": [{"shape": SHAPE}]},
            "alternates": [
                {"trip": {"summary": {"time": 1400, "length": 14}, "legs": [{"shape": SHAPE}]}},
                {"trip": {"summary": {"time": 0, "length": 0}, "legs": [{"shape": SHAPE}]}},
            ],
        }
    )
    assert [route.duration_seconds for route in routes] == [1000, 1400]
    assert len(routes[0].coordinates) == 3


def test_no_path_is_a_client_error():
    with pytest.raises(PlanError, match="No truck route") as caught:
        parse_routes({"error": "No path could be found for input", "status_code": 442})
    assert caught.value.status == 400
