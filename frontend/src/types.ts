export type RiskLevel = "low" | "moderate" | "high" | "severe" | "no_travel";

export type Place = {
  label: string;
  lat: number;
  lon: number;
};

export type PlanRequest = {
  origin: Place;
  destination: Place;
  departure: string;
  timezone: string;
  load_lbs: number;
  sample_miles: 10 | 25 | 50;
};

export type Checkpoint = {
  lat: number;
  lon: number;
  mile: number;
  eta: string;
  risk: RiskLevel;
  wind_mph: number;
  wind_risk: RiskLevel;
  rain_in_hr: number;
  rain_risk: RiskLevel;
  snow_in_hr: number;
  snow_risk: RiskLevel;
  load_note: string;
};

export type Leg = {
  risk: RiskLevel;
  miles: number;
  positions: [number, number][];
};

export type RouteResult = {
  label: string;
  recommended: boolean;
  fastest: boolean;
  distance_miles: number;
  duration_seconds: number;
  average_risk: number;
  miles_by_risk: Record<RiskLevel, number>;
  legs: Leg[];
  checkpoints: Checkpoint[];
};

export type CorridorPoint = {
  lat: number;
  lon: number;
  risks: number[];
};

export type Plan = {
  router: string;
  sample_miles: number;
  load_lbs: number;
  departure: string;
  risk_scale: RiskLevel[];
  routes: RouteResult[];
  corridor: {
    hours: string[];
    points: CorridorPoint[];
  };
};
