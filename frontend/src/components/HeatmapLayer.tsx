import { useEffect, type MutableRefObject } from "react";
import { useMap } from "react-leaflet";
import L from "leaflet";
import { RISK_FILL, RISK_LEVELS } from "../riskStyle";
import type { CorridorPoint } from "../types";

type HeatmapLayerProps = {
  points: CorridorPoint[];
  hourRef: MutableRefObject<number>;
  visibleRef: MutableRefObject<boolean>;
  redrawRef: MutableRefObject<() => void>;
};

const RADIUS_MILES = 14;

export function HeatmapLayer({ points, hourRef, visibleRef, redrawRef }: HeatmapLayerProps) {
  const map = useMap();

  useEffect(() => {
    if (points.length === 0) {
      redrawRef.current = () => {};
      return;
    }

    const paneName = "corridor";
    if (!map.getPane(paneName)) {
      const pane = map.createPane(paneName);
      pane.style.zIndex = "350";
      pane.style.pointerEvents = "none";
    }

    const canvas = document.createElement("canvas");
    canvas.className = "corridor-canvas";

    const draw = () => {
      const context = canvas.getContext("2d");
      if (!context) return;
      const size = map.getSize();
      const ratio = window.devicePixelRatio || 1;
      context.setTransform(ratio, 0, 0, ratio, 0, 0);
      context.clearRect(0, 0, size.x, size.y);
      if (!visibleRef.current) return;

      const hour = Math.min(Math.max(hourRef.current, 0), 48);
      const ordered = [...points].sort((left, right) => (left.risks[hour] ?? 0) - (right.risks[hour] ?? 0));
      for (const point of ordered) {
        const level = RISK_LEVELS[point.risks[hour] ?? 0] ?? "low";
        const center = map.latLngToContainerPoint([point.lat, point.lon]);
        const edge = map.latLngToContainerPoint([point.lat + RADIUS_MILES / 69.093, point.lon]);
        const radius = Math.max(14, Math.hypot(edge.x - center.x, edge.y - center.y));
        context.fillStyle = RISK_FILL[level];
        context.beginPath();
        context.arc(center.x, center.y, radius, 0, Math.PI * 2);
        context.fill();
      }
    };

    const reset = () => {
      const size = map.getSize();
      const ratio = window.devicePixelRatio || 1;
      canvas.width = Math.max(1, Math.round(size.x * ratio));
      canvas.height = Math.max(1, Math.round(size.y * ratio));
      canvas.style.width = `${size.x}px`;
      canvas.style.height = `${size.y}px`;
      L.DomUtil.setPosition(canvas, map.containerPointToLayerPoint([0, 0]));
      draw();
    };

    const HeatCanvas = L.Layer.extend({
      onAdd() {
        map.getPane(paneName)?.appendChild(canvas);
        map.on("move zoom resize", reset);
        reset();
      },
      onRemove() {
        map.off("move zoom resize", reset);
        canvas.remove();
      },
    });

    const layer = new (HeatCanvas as new () => L.Layer)();
    layer.addTo(map);
    redrawRef.current = draw;

    return () => {
      redrawRef.current = () => {};
      map.removeLayer(layer);
    };
  }, [map, points, hourRef, visibleRef, redrawRef]);

  return null;
}
