import type { Place, Plan, PlanRequest } from "./types";

export async function geocode(query: string): Promise<Place[]> {
  const response = await fetch(`/api/geocode?q=${encodeURIComponent(query)}`);
  const body = await readJson(response);
  if (!response.ok) {
    throw new Error(errorMessage(body, "Place search failed."));
  }
  if (!isRecord(body) || !Array.isArray(body.results)) return [];
  return body.results as Place[];
}

export async function planTrip(request: PlanRequest): Promise<Plan> {
  const response = await fetch("/api/plan", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  const body = await readJson(response);
  if (!response.ok) {
    throw new Error(errorMessage(body, "Could not plan that trip."));
  }
  return body as Plan;
}

async function readJson(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch {
    throw new Error("The server returned an unexpected response.");
  }
}

function errorMessage(body: unknown, fallback: string): string {
  if (isRecord(body) && typeof body.error === "string" && body.error) return body.error;
  return fallback;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}
