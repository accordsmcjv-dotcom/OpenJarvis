import { describe, expect, it } from "vitest";
import {
  buildGoogleMapsDirectionsUrl, buildTravelSearchQuery, getForecastForDate,
  isSafeTravelSourceUrl, parseTravelStops,
} from "./travel-planner";

describe("travel planner helpers", () => {
  it("parses and bounds intermediate stops", () => {
    expect(parseTravelStops(" Pune \n\n Nashik \nMumbai ")).toEqual(["Pune", "Nashik", "Mumbai"]);
    expect(parseTravelStops(Array.from({ length: 10 }, (_, i) => `Stop ${i}`).join("\n"))).toHaveLength(8);
  });

  it("keeps travel search within the deep-research API limit", () => {
    const query = buildTravelSearchQuery({
      origin: "A".repeat(300), destination: "B".repeat(300),
      date: "2027-01-01", returnDate: "2027-01-02", budget: "50000",
    });
    expect(query.length).toBeLessThanOrEqual(500);
    expect(query).toContain("official bus train flight schedules");
  });

  it("creates directions with the saved origin and stops", () => {
    const url = new URL(buildGoogleMapsDirectionsUrl({
      origin: "Pune", destination: "Mumbai", mode: "car", stops: ["Lonavala", "Khopoli"],
    }));
    expect(url.searchParams.get("origin")).toBe("Pune");
    expect(url.searchParams.get("destination")).toBe("Mumbai");
    expect(url.searchParams.get("waypoints")).toBe("Lonavala|Khopoli");
    expect(url.searchParams.get("travelmode")).toBe("driving");
  });

  it("does not pretend to forecast dates outside the returned forecast window", () => {
    const daily = { time: ["2027-01-01"], temperature_2m_min: [10], temperature_2m_max: [20], weather_code: [1] };
    expect(getForecastForDate(daily, "2027-01-02")).toBeNull();
    expect(getForecastForDate(daily, "2027-01-01")).toEqual({
      date: "2027-01-01", min: 10, max: 20, rain: 0, code: 1,
    });
  });

  it("only displays HTTPS source links", () => {
    expect(isSafeTravelSourceUrl("https://irctc.co.in/")).toBe(true);
    expect(isSafeTravelSourceUrl("http://example.com")).toBe(false);
    expect(isSafeTravelSourceUrl("javascript:alert(1)")).toBe(false);
  });
});
