import { formatDuration, formatMiles, formatPounds, formatSpeed } from "../format";
import { RISK_COLOR, RISK_LABEL, RISK_LEVELS } from "../riskStyle";
import type { Plan, RouteResult } from "../types";

type RouteListProps = {
  plan: Plan;
  selected: number;
  onSelect: (index: number) => void;
};

export function RouteList({ plan, selected, onSelect }: RouteListProps) {
  return (
    <section className="results" aria-label="Route options">
      <div className="results-head">
        <h2>
          {plan.routes.length} route{plan.routes.length === 1 ? "" : "s"}
        </h2>
        <p>
          Every {plan.sample_miles} mi · {formatPounds(plan.load_lbs)}
        </p>
      </div>
      <p className="rank-note">
        Best route: fewest no-travel miles, then severe, then high, then lowest average risk, then shortest time.
      </p>
      <ol className="route-list">
        {plan.routes.map((route, index) => (
          <li key={route.label}>
            <RouteCard route={route} selected={index === selected} onSelect={() => onSelect(index)} />
          </li>
        ))}
      </ol>
      <p className="source">Routes: {plan.router}. Weather: Open-Meteo.</p>
    </section>
  );
}

function RouteCard({
  route,
  selected,
  onSelect,
}: {
  route: RouteResult;
  selected: boolean;
  onSelect: () => void;
}) {
  const total = RISK_LEVELS.reduce((sum, level) => sum + route.miles_by_risk[level], 0) || 1;
  return (
    <button type="button" className={selected ? "route-card selected" : "route-card"} onClick={onSelect} aria-pressed={selected}>
      <span className="route-title">
        <strong>{route.label}</strong>
        <span className="badges">
          {route.recommended && <span className="badge recommended">Recommended</span>}
          {route.fastest && <span className="badge fastest">Fastest</span>}
        </span>
      </span>
      <span className="route-meta">
        {formatMiles(route.distance_miles)} · {formatDuration(route.duration_seconds)} ·{" "}
        {formatSpeed(route.distance_miles, route.duration_seconds)}
      </span>
      <span className="bar" aria-hidden="true">
        {RISK_LEVELS.map((level) =>
          route.miles_by_risk[level] > 0 ? (
            <span
              key={level}
              style={{
                width: `${(route.miles_by_risk[level] / total) * 100}%`,
                background: RISK_COLOR[level],
              }}
            />
          ) : null,
        )}
      </span>
      <span className="risk-stats">
        {RISK_LEVELS.filter((level) => route.miles_by_risk[level] > 0).map((level) => (
          <span key={level}>
            <i style={{ background: RISK_COLOR[level] }} />
            {RISK_LABEL[level]} {formatMiles(route.miles_by_risk[level])}
          </span>
        ))}
      </span>
      <span className="average">Average risk {route.average_risk.toFixed(2)} / 5</span>
    </button>
  );
}
