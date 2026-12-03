from planner.recommend import RouteSummary, rank_routes


def summary(no_travel, severe, high, average, duration, moderate=0, low=10):
    return RouteSummary(
        distance_miles=no_travel + severe + high + moderate + low,
        duration_seconds=duration,
        miles_by_risk={
            "low": low,
            "moderate": moderate,
            "high": high,
            "severe": severe,
            "no_travel": no_travel,
        },
        average_risk=average,
    )


def test_no_travel_miles_outrank_severe_miles():
    ranked = rank_routes(
        [
            summary(no_travel=8, severe=0, high=0, average=2, duration=100),
            summary(no_travel=0, severe=80, high=0, average=4, duration=500),
        ]
    )
    assert ranked == [1, 0]


def test_severe_miles_outrank_high_miles():
    ranked = rank_routes(
        [
            summary(no_travel=0, severe=6, high=0, average=1, duration=100),
            summary(no_travel=0, severe=2, high=40, average=3, duration=400),
        ]
    )
    assert ranked == [1, 0]


def test_high_miles_outrank_average_risk():
    ranked = rank_routes(
        [
            summary(no_travel=0, severe=0, high=9, average=1.1, duration=100),
            summary(no_travel=0, severe=0, high=4, average=2.8, duration=900),
        ]
    )
    assert ranked == [1, 0]


def test_average_risk_outranks_travel_time():
    ranked = rank_routes(
        [
            summary(no_travel=0, severe=0, high=5, average=2.4, duration=100),
            summary(no_travel=0, severe=0, high=5, average=1.4, duration=900),
        ]
    )
    assert ranked == [1, 0]


def test_travel_time_breaks_a_risk_tie():
    ranked = rank_routes(
        [
            summary(no_travel=0, severe=0, high=0, average=1, duration=300),
            summary(no_travel=0, severe=0, high=0, average=1, duration=200),
        ]
    )
    assert ranked == [1, 0]


def test_exact_tie_keeps_the_router_order():
    same = summary(no_travel=0, severe=0, high=0, average=1, duration=100)
    assert rank_routes([same, same]) == [0, 1]
