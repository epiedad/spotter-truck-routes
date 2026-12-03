from __future__ import annotations

from dataclasses import dataclass

from planner.risk import RISK_SCALE, RISK_SCORE


@dataclass(frozen=True)
class RouteSummary:
    distance_miles: float
    duration_seconds: float
    miles_by_risk: dict[str, float]
    average_risk: float


def summarize(legs: list[tuple[str, float]], duration_seconds: float) -> RouteSummary:
    miles = {level: 0.0 for level in RISK_SCALE}
    total = 0.0
    weighted = 0.0
    for level, leg_miles in legs:
        miles[level] += leg_miles
        total += leg_miles
        weighted += RISK_SCORE[level] * leg_miles
    average = weighted / total if total else float(RISK_SCORE["low"])
    return RouteSummary(total, duration_seconds, miles, average)


def rank_key(summary: RouteSummary, engine_index: int) -> tuple:
    """No-travel miles come first because that level is worse than severe.

    The written preference list starts at severe. Ranking severe first would
    recommend a route that cannot be driven over a route that is merely severe.
    """
    miles = summary.miles_by_risk
    return (
        miles["no_travel"],
        miles["severe"],
        miles["high"],
        summary.average_risk,
        summary.duration_seconds,
        engine_index,
    )


def rank_routes(summaries: list[RouteSummary]) -> list[int]:
    return sorted(range(len(summaries)), key=lambda index: rank_key(summaries[index], index))
