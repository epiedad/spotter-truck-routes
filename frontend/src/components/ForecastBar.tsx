import { formatWhen } from "../format";

type ForecastBarProps = {
  hour: number;
  hours: string[];
  showHeat: boolean;
  onHour: (hour: number) => void;
  onToggleHeat: (show: boolean) => void;
};

export function ForecastBar({ hour, hours, showHeat, onHour, onToggleHeat }: ForecastBarProps) {
  const stamp = hours[hour];
  const max = Math.max(0, hours.length - 1);
  return (
    <div className="forecast">
      <div className="forecast-top">
        <label htmlFor="forecast-hour">Corridor forecast</label>
        <output htmlFor="forecast-hour">
          {stamp ? formatWhen(stamp) : "Departure"} · +{hour}h
        </output>
        <label className="check">
          <input type="checkbox" checked={showHeat} onChange={(event) => onToggleHeat(event.target.checked)} />
          Heatmap
        </label>
      </div>
      <input
        id="forecast-hour"
        type="range"
        min={0}
        max={max}
        step={1}
        value={Math.min(hour, max)}
        onChange={(event) => onHour(Number(event.target.value))}
      />
      <div className="forecast-scale" aria-hidden="true">
        <span>Departure</span>
        <span>+24h</span>
        <span>+48h</span>
      </div>
      <p className="hint">
        Colors use this load at the selected clock hour. Route scores use the forecast hour when the truck arrives
        at each checkpoint.
      </p>
    </div>
  );
}
