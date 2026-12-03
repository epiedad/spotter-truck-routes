import type { RiskLevel } from "./types";

// Index order matches the API risk_scale: low, moderate, high, severe, no_travel.
export const RISK_LEVELS: RiskLevel[] = ["low", "moderate", "high", "severe", "no_travel"];

export const RISK_COLOR: Record<RiskLevel, string> = {
  low: "#1b7f4e",
  moderate: "#b5810a",
  high: "#d35a12",
  severe: "#c52b2b",
  no_travel: "#6b2d8b",
};

export const RISK_LABEL: Record<RiskLevel, string> = {
  low: "Low",
  moderate: "Moderate",
  high: "High",
  severe: "Severe",
  no_travel: "No travel",
};

export const RISK_FILL: Record<RiskLevel, string> = {
  low: "rgba(27, 127, 78, 0.38)",
  moderate: "rgba(181, 129, 10, 0.42)",
  high: "rgba(211, 90, 18, 0.45)",
  severe: "rgba(197, 43, 43, 0.5)",
  no_travel: "rgba(107, 45, 139, 0.55)",
};
