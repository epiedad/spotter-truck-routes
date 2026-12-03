export function formatDuration(seconds: number): string {
  const minutes = Math.max(0, Math.round(seconds / 60));
  const hours = Math.floor(minutes / 60);
  const remain = minutes % 60;
  if (hours === 0) return `${remain}m`;
  return `${hours}h ${remain}m`;
}

export function formatMiles(miles: number): string {
  const digits = miles >= 100 ? 0 : 1;
  return `${miles.toLocaleString(undefined, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  })} mi`;
}

export function formatSpeed(miles: number, seconds: number): string {
  if (seconds <= 0) return "—";
  return `${Math.round(miles / (seconds / 3600))} mph`;
}

export function formatPounds(pounds: number): string {
  return `${Math.round(pounds).toLocaleString()} lb`;
}

const MAX_LOAD_LBS = 200_000;

export function formatLoadInput(raw: string): string {
  const digits = raw.replace(/\D/g, "").slice(0, 6);
  if (!digits) return "";
  return Math.min(Number(digits), MAX_LOAD_LBS).toLocaleString("en-US");
}

export function parseLoadInput(value: string): number {
  return Number(value.replace(/,/g, ""));
}

export function formatWhen(iso: string): string {
  return new Intl.DateTimeFormat(undefined, {
    weekday: "short",
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(new Date(iso));
}

export function formatRate(value: number, digits: number): string {
  return value.toFixed(digits);
}

export function defaultDepartureValue(): string {
  const date = new Date();
  date.setHours(date.getHours() + 2, 0, 0, 0);
  const pad = (value: number) => String(value).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:00`;
}

export function localTimeZone(): string {
  return Intl.DateTimeFormat().resolvedOptions().timeZone;
}
