import { describe, expect, it } from 'vitest';

import {
  buildWeatherSnapshot,
  getDeviceTelemetryWarnings,
  weatherConditionFromCode,
} from './device-telemetry';

describe('device telemetry warning thresholds', () => {
  it('warns for low battery only when not charging at 20% or below', () => {
    expect(getDeviceTelemetryWarnings({ batteryPercent: 20, charging: false }).lowBattery).toBe(true);
    expect(getDeviceTelemetryWarnings({ batteryPercent: 21, charging: false }).lowBattery).toBe(false);
    expect(getDeviceTelemetryWarnings({ batteryPercent: 10, charging: true }).lowBattery).toBe(false);
  });

  it('warns when a charging battery reaches 100%', () => {
    expect(getDeviceTelemetryWarnings({ batteryPercent: 100, charging: true }).batteryFull).toBe(true);
    expect(getDeviceTelemetryWarnings({ batteryPercent: 99, charging: true }).batteryFull).toBe(false);
    expect(getDeviceTelemetryWarnings({ batteryPercent: 100, charging: false }).batteryFull).toBe(false);
  });

  it('warns for battery temperature at 45°C and above', () => {
    expect(getDeviceTelemetryWarnings({ batteryTemperatureC: 45 }).batteryHot).toBe(true);
    expect(getDeviceTelemetryWarnings({ batteryTemperatureC: 44.9 }).batteryHot).toBe(false);
  });

  it('uses the greater of 5 GB or 10% as the low-storage threshold', () => {
    expect(getDeviceTelemetryWarnings({ storageFreeGb: 5, storageTotalGb: 128 }).lowStorage).toBe(true);
    expect(getDeviceTelemetryWarnings({ storageFreeGb: 5.1, storageTotalGb: 32 }).lowStorage).toBe(false);
    expect(getDeviceTelemetryWarnings({ storageFreeGb: 6.4, storageTotalGb: 64 }).lowStorage).toBe(true);
  });

  it('uses the greater of 0.8 GB or 10% as the low-memory threshold', () => {
    expect(getDeviceTelemetryWarnings({ memoryAvailableGb: 0.8, memoryTotalGb: 8 }).lowMemory).toBe(true);
    expect(getDeviceTelemetryWarnings({ memoryAvailableGb: 0.81, memoryTotalGb: 8 }).lowMemory).toBe(false);
    expect(getDeviceTelemetryWarnings({ memoryAvailableGb: 1.2, memoryTotalGb: 16 }).lowMemory).toBe(true);
  });

  it('does not report resource warnings when totals are missing or invalid', () => {
    const warnings = getDeviceTelemetryWarnings({
      storageFreeGb: 1,
      storageTotalGb: 0,
      memoryAvailableGb: 0.1,
    });
    expect(warnings.lowStorage).toBe(false);
    expect(warnings.lowMemory).toBe(false);
  });
});

describe('weather code mapping', () => {
  it.each([
    [0, 'CLEAR'],
    [1, 'CLOUDY'], [2, 'CLOUDY'], [3, 'CLOUDY'],
    [45, 'FOG'], [48, 'FOG'],
    [51, 'DRIZZLE'], [53, 'DRIZZLE'], [55, 'DRIZZLE'], [56, 'DRIZZLE'], [57, 'DRIZZLE'],
    [61, 'RAIN'], [63, 'RAIN'], [65, 'RAIN'], [66, 'RAIN'], [67, 'RAIN'],
    [80, 'RAIN'], [81, 'RAIN'], [82, 'RAIN'],
    [71, 'SNOW'], [73, 'SNOW'], [75, 'SNOW'], [77, 'SNOW'], [85, 'SNOW'], [86, 'SNOW'],
    [95, 'STORM'], [96, 'STORM'], [99, 'STORM'],
    [-1, 'WEATHER'], [999, 'WEATHER'],
  ])('maps weather code %i to %s', (code, expected) => {
    expect(weatherConditionFromCode(code)).toBe(expected);
  });
});

describe('weather response normalization', () => {
  it('rounds current temperature and humidity and maps the condition', () => {
    expect(buildWeatherSnapshot({
      current: { temperature_2m: 31.6, relative_humidity_2m: 62.7, weather_code: 2 },
    })).toEqual({
      summary: '32°C · CLOUDY',
      humidity: 63,
      forecast: [],
      alert: '',
    });
  });

  it('normalizes seven-day forecast rows and defaults missing rain probability to zero', () => {
    const result = buildWeatherSnapshot({
      current: { temperature_2m: 25, weather_code: 0 },
      daily: {
        time: ['2026-12-16', '2026-12-17'],
        temperature_2m_max: [30.4, 31.8],
        temperature_2m_min: [18.2, 19.7],
      },
    });
    expect(result.forecast).toEqual([
      { date: '2026-12-16', max: 30, min: 18, rain: 0 },
      { date: '2026-12-17', max: 32, min: 20, rain: 0 },
    ]);
  });

  it('truncates mismatched daily arrays to the shortest safe length', () => {
    const result = buildWeatherSnapshot({
      current: { temperature_2m: 25 },
      daily: {
        time: ['2026-12-16', '2026-12-17'],
        temperature_2m_max: [30],
        temperature_2m_min: [18, 19],
      },
    });
    expect(result.forecast).toHaveLength(1);
  });

  it('creates a rain alert when today has at least 60% rain probability', () => {
    const result = buildWeatherSnapshot({
      current: { temperature_2m: 25 },
      daily: {
        time: ['2026-12-16'],
        temperature_2m_max: [30],
        temperature_2m_min: [18],
        precipitation_probability_max: [60],
      },
    });
    expect(result.alert).toContain('आज पावसाची शक्यता जास्त आहे');
  });

  it('prioritizes today rain over heat and cold alerts', () => {
    const result = buildWeatherSnapshot({
      current: { temperature_2m: 25 },
      daily: {
        time: ['2026-12-16'],
        temperature_2m_max: [40],
        temperature_2m_min: [5],
        precipitation_probability_max: [60],
      },
    });
    expect(result.alert).toContain('आज पावसाची शक्यता जास्त आहे');
  });

  it('creates heat and cold alerts for today', () => {
    const hot = buildWeatherSnapshot({
      current: { temperature_2m: 25 },
      daily: { time: ['2026-12-16'], temperature_2m_max: [38], temperature_2m_min: [20] },
    });
    const cold = buildWeatherSnapshot({
      current: { temperature_2m: 25 },
      daily: { time: ['2026-12-16'], temperature_2m_max: [20], temperature_2m_min: [12] },
    });
    expect(hot.alert).toContain('आज उष्णता जास्त असू शकते');
    expect(cold.alert).toContain('आज थंडी जाणवेल');
  });

  it('creates a future rain alert when no alert applies today', () => {
    const result = buildWeatherSnapshot({
      current: { temperature_2m: 25 },
      daily: {
        time: ['2026-12-16', '2026-12-17'],
        temperature_2m_max: [30, 30],
        temperature_2m_min: [18, 18],
        precipitation_probability_max: [10, 70],
      },
    });
    expect(result.alert).toContain('पावसाची शक्यता जास्त आहे');
  });

  it('rejects missing, non-numeric, or infinite current temperature', () => {
    expect(() => buildWeatherSnapshot({})).toThrow('Weather data missing');
    expect(() => buildWeatherSnapshot({ current: { temperature_2m: Number.NaN } })).toThrow('Weather data missing');
    expect(() => buildWeatherSnapshot({ current: { temperature_2m: Number.POSITIVE_INFINITY } })).toThrow('Weather data missing');
  });

  it('returns null humidity when humidity is unavailable', () => {
    expect(buildWeatherSnapshot({ current: { temperature_2m: 24 } }).humidity).toBeNull();
  });
});
