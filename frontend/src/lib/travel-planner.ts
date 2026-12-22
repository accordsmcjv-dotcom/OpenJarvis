export type TravelMode = "car" | "bike" | "bus" | "train" | "flight" | "walk";

export function parseTravelStops(value: string, limit = 8): string[] {
  return value.split(/\r?\n/).map(item => item.trim()).filter(Boolean).slice(0, limit);
}

export function buildTravelSearchQuery(input: {
  origin: string; destination: string; date: string; returnDate?: string; budget?: string;
}): string {
  const origin = input.origin.trim().slice(0, 100);
  const destination = input.destination.trim().slice(0, 100);
  const date = input.date.trim().slice(0, 10);
  const returnDate = input.returnDate?.trim().slice(0, 10) || "one way";
  const budget = input.budget?.trim().slice(0, 20) || "unspecified";
  return `India travel ${origin} to ${destination}, date ${date}, return ${returnDate}: official bus train flight schedules and booking pages; hotels near destination with published prices; budget INR ${budget}. State source date and do not claim live seat or room availability unless verified by the provider.`.slice(0, 500);
}

export function buildGoogleMapsDirectionsUrl(input: {
  origin?: string; destination: string; mode: TravelMode; stops?: string[];
}): string {
  const params = new URLSearchParams({ api: "1", destination: input.destination.trim() });
  if (input.origin?.trim()) params.set("origin", input.origin.trim());
  if (input.stops?.length) params.set("waypoints", input.stops.join("|"));
  const modes: Partial<Record<TravelMode, string>> = {
    car: "driving", bike: "bicycling", bus: "transit", train: "transit", walk: "walking",
  };
  if (modes[input.mode]) params.set("travelmode", modes[input.mode]!);
  return `https://www.google.com/maps/dir/?${params.toString()}`;
}

export function getForecastForDate(daily: {
  time?: string[]; temperature_2m_min?: number[]; temperature_2m_max?: number[];
  precipitation_probability_max?: number[]; weather_code?: number[];
} | undefined, date: string) {
  if (!daily || !Array.isArray(daily.time)) return null;
  const index = daily.time.indexOf(date);
  if (index < 0) return null;
  const min = daily.temperature_2m_min?.[index];
  const max = daily.temperature_2m_max?.[index];
  const code = daily.weather_code?.[index];
  if (typeof min !== "number" || typeof max !== "number" || typeof code !== "number") return null;
  return {
    date,
    min,
    max,
    rain: daily.precipitation_probability_max?.[index] ?? 0,
    code,
  };
}

export function isSafeTravelSourceUrl(value: unknown): value is string {
  if (typeof value !== "string") return false;
  try {
    return new URL(value).protocol === "https:";
  } catch {
    return false;
  }
}
