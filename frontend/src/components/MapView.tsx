import { memo, useEffect, type MutableRefObject } from "react";
import { CircleMarker, MapContainer, Polyline, Popup, TileLayer, ZoomControl, useMap } from "react-leaflet";
import L from "leaflet";
import { formatRate, formatWhen } from "../format";
import { RISK_COLOR, RISK_LABEL } from "../riskStyle";
import type { Checkpoint, CorridorPoint, RouteResult } from "../types";
import { HeatmapLayer } from "./HeatmapLayer";

type MapViewProps = {
  routes: RouteResult[];
  selected: number;
  onSelect: (index: number) => void;
  points: CorridorPoint[];
  hourRef: MutableRefObject<number>;
  visibleRef: MutableRefObject<boolean>;
  redrawRef: MutableRefObject<() => void>;
};

export const MapView = memo(function MapView({
  routes,
  selected,
  onSelect,
  points,
  hourRef,
  visibleRef,
  redrawRef,
}: MapViewProps) {
  const paintOrder = routes.map((_, index) => index).filter((index) => index !== selected);
  if (routes[selected]) paintOrder.push(selected);

  return (
    <MapContainer
      center={[39.5, -96.5]}
      zoom={4}
      minZoom={3}
      maxZoom={16}
      zoomControl={false}
      attributionControl={false}
      style={{ height: "100%", width: "100%" }}
    >
      <TileLayer
        // OSM's public tile servers block many hosted apps (403). Esri's street
        // basemap stays free for light interactive use without an API key.
        url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}"
        maxZoom={19}
        attribution="Tiles © Esri"
      />
      <ZoomControl position="topright" />
      <HeatmapLayer points={points} hourRef={hourRef} visibleRef={visibleRef} redrawRef={redrawRef} />
      <FitBounds routes={routes} />
      {paintOrder.map((index) => (
        <RouteShape
          key={routes[index].label}
          route={routes[index]}
          selected={index === selected}
          onSelect={() => onSelect(index)}
        />
      ))}
    </MapContainer>
  );
});

function FitBounds({ routes }: { routes: RouteResult[] }) {
  const map = useMap();
  useEffect(() => {
    const positions = routes.flatMap((route) => route.legs.flatMap((leg) => leg.positions));
    if (positions.length === 0) return;
    map.fitBounds(L.latLngBounds(positions), {
      paddingTopLeft: [24, 56],
      paddingBottomRight: [24, 168],
    });
  }, [map, routes]);
  return null;
}

function RouteShape({
  route,
  selected,
  onSelect,
}: {
  route: RouteResult;
  selected: boolean;
  onSelect: () => void;
}) {
  return (
    <>
      {route.legs.map((leg, index) => (
        <Polyline
          key={`case-${index}`}
          positions={leg.positions}
          pathOptions={{ color: "#1d1a16", weight: selected ? 9 : 5, opacity: selected ? 0.28 : 0.14 }}
          eventHandlers={{ click: onSelect }}
        />
      ))}
      {route.legs.map((leg, index) => (
        <Polyline
          key={`risk-${index}`}
          positions={leg.positions}
          pathOptions={{
            color: RISK_COLOR[leg.risk],
            weight: selected ? 5 : 3,
            opacity: selected ? 0.95 : 0.5,
          }}
          eventHandlers={{ click: onSelect }}
        />
      ))}
      {route.checkpoints.map((checkpoint) => (
        <CircleMarker
          key={checkpoint.mile}
          center={[checkpoint.lat, checkpoint.lon]}
          radius={selected ? 6 : 4}
          pathOptions={{
            color: "#fff",
            weight: 1.5,
            fillColor: RISK_COLOR[checkpoint.risk],
            fillOpacity: selected ? 1 : 0.75,
          }}
          eventHandlers={{ click: onSelect }}
        >
          <Popup>
            <CheckpointPopup checkpoint={checkpoint} />
          </Popup>
        </CircleMarker>
      ))}
    </>
  );
}

function CheckpointPopup({ checkpoint }: { checkpoint: Checkpoint }) {
  return (
    <div className="popup">
      <h3 style={{ color: RISK_COLOR[checkpoint.risk] }}>{RISK_LABEL[checkpoint.risk]}</h3>
      <p>
        Mile {Math.round(checkpoint.mile)} · {formatWhen(checkpoint.eta)}
      </p>
      <ul>
        <li>
          Wind {formatRate(checkpoint.wind_mph, 1)} mph · {RISK_LABEL[checkpoint.wind_risk]}
        </li>
        <li>
          Rain {formatRate(checkpoint.rain_in_hr, 2)} in/hr · {RISK_LABEL[checkpoint.rain_risk]}
        </li>
        <li>
          Snow {formatRate(checkpoint.snow_in_hr, 2)} in/hr · {RISK_LABEL[checkpoint.snow_risk]}
        </li>
      </ul>
      {checkpoint.load_note && <p className="note">{checkpoint.load_note}</p>}
    </div>
  );
}
