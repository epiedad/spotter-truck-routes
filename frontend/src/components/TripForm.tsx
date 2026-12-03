import { ChangeEvent, FormEvent, useState } from "react";
import { defaultDepartureValue, formatLoadInput, localTimeZone, parseLoadInput } from "../format";
import type { Place, PlanRequest } from "../types";
import { PlaceField } from "./PlaceField";

const SPACING = [10, 25, 50] as const;

type TripFormProps = {
  onPlan: (request: PlanRequest) => void;
  loading: boolean;
  error: string | null;
};

export function TripForm({ onPlan, loading, error }: TripFormProps) {
  const [origin, setOrigin] = useState<Place | null>(null);
  const [destination, setDestination] = useState<Place | null>(null);
  const [departure, setDeparture] = useState(defaultDepartureValue);
  const [load, setLoad] = useState("40,000");
  const [sampleMiles, setSampleMiles] = useState<(typeof SPACING)[number]>(25);
  const [localError, setLocalError] = useState<string | null>(null);
  const message = localError || error;

  function onLoadChange(event: ChangeEvent<HTMLInputElement>) {
    const input = event.target;
    const caret = input.selectionStart ?? input.value.length;
    const digitsBeforeCaret = input.value.slice(0, caret).replace(/\D/g, "").length;
    const formatted = formatLoadInput(input.value);
    setLoad(formatted);
    requestAnimationFrame(() => {
      const field = document.getElementById("load");
      if (!(field instanceof HTMLInputElement)) return;
      if (digitsBeforeCaret === 0) {
        field.setSelectionRange(0, 0);
        return;
      }
      let seen = 0;
      let next = formatted.length;
      for (let index = 0; index < formatted.length; index += 1) {
        if (/\d/.test(formatted[index] ?? "")) seen += 1;
        if (seen === digitsBeforeCaret) {
          next = index + 1;
          break;
        }
      }
      field.setSelectionRange(next, next);
    });
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!origin || !destination) {
      setLocalError("Choose an origin and a destination from the suggestions.");
      return;
    }
    const loadLbs = parseLoadInput(load);
    if (!Number.isFinite(loadLbs) || loadLbs <= 0) {
      setLocalError("Enter a load weight in pounds.");
      return;
    }
    setLocalError(null);
    onPlan({
      origin,
      destination,
      departure,
      timezone: localTimeZone(),
      load_lbs: loadLbs,
      sample_miles: sampleMiles,
    });
  }

  return (
    <form onSubmit={submit}>
      <PlaceField
        id="origin"
        label="Origin"
        placeholder="Dallas, Texas"
        place={origin}
        onSelect={setOrigin}
      />
      <PlaceField
        id="destination"
        label="Destination"
        placeholder="Chicago, Illinois"
        place={destination}
        onSelect={setDestination}
      />
      <div className="field">
        <label htmlFor="departure">Departure</label>
        <input
          id="departure"
          type="datetime-local"
          value={departure}
          onChange={(event) => setDeparture(event.target.value)}
          required
        />
      </div>
      <div className="field">
        <label htmlFor="load">Load weight</label>
        <input
          id="load"
          type="text"
          inputMode="numeric"
          autoComplete="off"
          value={load}
          onChange={onLoadChange}
          required
        />
        <p className="hint">
          Over 40,000 lb, 35–44 mph wind becomes severe. Over 30,000 lb, 45–54 mph wind becomes no-travel.
        </p>
      </div>
      <div className="field">
        <span id="spacing-label">Weather sample</span>
        <div className="segmented" role="radiogroup" aria-labelledby="spacing-label">
          {SPACING.map((miles) => (
            <button
              key={miles}
              type="button"
              role="radio"
              aria-checked={sampleMiles === miles}
              onClick={() => setSampleMiles(miles)}
            >
              {miles} mi
            </button>
          ))}
        </div>
        <p className="hint">Includes the departure point and the destination.</p>
      </div>
      {message && (
        <p className="error" role="alert">
          {message}
        </p>
      )}
      <button className="primary" type="submit" disabled={loading}>
        {loading ? "Planning routes…" : "Plan routes"}
      </button>
    </form>
  );
}
