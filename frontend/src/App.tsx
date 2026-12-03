import { useCallback, useRef, useState } from "react";
import { ForecastBar } from "./components/ForecastBar";
import { MapView } from "./components/MapView";
import { RouteList } from "./components/RouteList";
import { TripForm } from "./components/TripForm";
import { planTrip } from "./api";
import { RISK_COLOR, RISK_LABEL, RISK_LEVELS } from "./riskStyle";
import type { CorridorPoint, Plan, PlanRequest, RouteResult } from "./types";

const EMPTY_ROUTES: RouteResult[] = [];
const EMPTY_POINTS: CorridorPoint[] = [];

export function App() {
  const [plan, setPlan] = useState<Plan | null>(null);
  const [selected, setSelected] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hour, setHour] = useState(0);
  const [showHeat, setShowHeat] = useState(true);
  const hourRef = useRef(0);
  const visibleRef = useRef(true);
  const redrawRef = useRef<() => void>(() => {});

  const onSelect = useCallback((index: number) => setSelected(index), []);

  const onHour = useCallback((next: number) => {
    hourRef.current = next;
    setHour(next);
    redrawRef.current();
  }, []);

  const onToggleHeat = useCallback((show: boolean) => {
    visibleRef.current = show;
    setShowHeat(show);
    redrawRef.current();
  }, []);

  async function onPlan(request: PlanRequest) {
    setLoading(true);
    setError(null);
    try {
      const next = await planTrip(request);
      hourRef.current = 0;
      setHour(0);
      setSelected(0);
      setPlan(next);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not plan that trip.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="shell">
      <header className="topbar">
        <div>
          <p className="brand">Spotter</p>
          <p className="tag">Weather-aware truck routing</p>
        </div>
        <p className="credit">Map © OpenStreetMap · Weather © Open-Meteo</p>
      </header>
      <aside className="sidebar">
        <TripForm onPlan={onPlan} loading={loading} error={error} />
        {plan ? (
          <RouteList plan={plan} selected={selected} onSelect={onSelect} />
        ) : (
          <p className="intro">
            Compare three truck routes. Weather is sampled along each one at the truck’s estimated arrival, then
            adjusted for the load.
          </p>
        )}
        <details className="rules">
          <summary>How a route is scored</summary>
          <ol>
            <li>Fewest no-travel miles. That level outranks severe, because the truck should not drive it.</li>
            <li>Fewest severe miles.</li>
            <li>Fewest high miles.</li>
            <li>Lowest mile-weighted average risk. Low is 1 and no-travel is 5.</li>
            <li>Shortest travel time.</li>
          </ol>
          <p>
            Arrival time assumes a steady speed along the drawn path. Each segment uses the worse risk of its two
            ends. Wind of 55 mph or more is no-travel for every load.
          </p>
        </details>
      </aside>
      <main className="stage">
        <div className="map-fill">
          <MapView
            routes={plan?.routes ?? EMPTY_ROUTES}
            selected={selected}
            onSelect={onSelect}
            points={plan?.corridor.points ?? EMPTY_POINTS}
            hourRef={hourRef}
            visibleRef={visibleRef}
            redrawRef={redrawRef}
          />
        </div>
        <ul className="legend">
          {RISK_LEVELS.map((level) => (
            <li key={level}>
              <i style={{ background: RISK_COLOR[level] }} />
              {RISK_LABEL[level]}
            </li>
          ))}
        </ul>
        {!plan && !loading && <p className="map-hint">Routes and checkpoint risk will appear on the map.</p>}
        {loading && (
          <p className="status" role="status">
            Sampling weather along the routes…
          </p>
        )}
        {plan && (
          <ForecastBar
            hour={hour}
            hours={plan.corridor.hours}
            showHeat={showHeat}
            onHour={onHour}
            onToggleHeat={onToggleHeat}
          />
        )}
      </main>
    </div>
  );
}
