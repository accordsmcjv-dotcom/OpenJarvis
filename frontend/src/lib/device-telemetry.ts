export interface DeviceTelemetry {
  batteryPercent?: number;
  charging?: boolean;
  batteryTemperatureC?: number;
  storageFreeGb?: number;
  storageTotalGb?: number;
  memoryAvailableGb?: number;
  memoryTotalGb?: number;
}

export interface WeatherResponse {
  current?: {
    temperature_2m?: number;
    relative_humidity_2m?: number;
    weather_code?: number;
  };
  daily?: {
    time?: string[];
    temperature_2m_max?: number[];
    temperature_2m_min?: number[];
    precipitation_probability_max?: number[];
  };
}

export interface WeatherForecastDay {
  date: string;
  max: number;
  min: number;
  rain: number;
}

export interface WeatherSnapshot {
  summary: string;
  humidity: number | null;
  forecast: WeatherForecastDay[];
  alert: string;
}

export function getDeviceTelemetryWarnings(info: DeviceTelemetry) {
  const validStorage = typeof info.storageFreeGb === 'number'
    && typeof info.storageTotalGb === 'number'
    && info.storageTotalGb > 0;
  const validMemory = typeof info.memoryAvailableGb === 'number'
    && typeof info.memoryTotalGb === 'number'
    && info.memoryTotalGb > 0;

  return {
    lowBattery: typeof info.batteryPercent === 'number'
      && info.batteryPercent <= 20 && info.charging === false,
    batteryFull: typeof info.batteryPercent === 'number' && info.batteryPercent >= 100 && info.charging === true,
    batteryHot: typeof info.batteryTemperatureC === 'number'
      && info.batteryTemperatureC >= 45,
    lowStorage: validStorage
      && info.storageFreeGb! <= Math.max(5, info.storageTotalGb! * 0.1),
    lowMemory: validMemory
      && info.memoryAvailableGb! <= Math.max(0.8, info.memoryTotalGb! * 0.1),
  };
}

export function weatherConditionFromCode(code: number): string {
  if (code === 0) return 'CLEAR';
  if ([1, 2, 3].includes(code)) return 'CLOUDY';
  if ([45, 48].includes(code)) return 'FOG';
  if ([51, 53, 55, 56, 57].includes(code)) return 'DRIZZLE';
  if ([61, 63, 65, 66, 67, 80, 81, 82].includes(code)) return 'RAIN';
  if ([71, 73, 75, 77, 85, 86].includes(code)) return 'SNOW';
  if ([95, 96, 99].includes(code)) return 'STORM';
  return 'WEATHER';
}

function weatherAlertFor(forecast: WeatherForecastDay[]): string {
  const today = forecast[0];
  const rainyDay = forecast.find((day) => day.rain >= 70);
  const hotDay = forecast.find((day) => day.max >= 38);
  const coldDay = forecast.find((day) => day.min <= 12);

  if (today && today.rain >= 60) return 'आज पावसाची शक्यता जास्त आहे. बाहेर पडताना छत्री ठेवा.';
  if (today && today.max >= 38) return 'आज उष्णता जास्त असू शकते. पाणी पित राहा.';
  if (today && today.min <= 12) return 'आज थंडी जाणवेल. उबदार कपडे वापरा.';
  if (rainyDay) return `${new Date(rainyDay.date + 'T12:00:00').toLocaleDateString('mr-IN', { weekday: 'long' })} पावसाची शक्यता जास्त आहे.`;
  if (hotDay) return 'पुढील आठवड्यात उष्ण दिवस अपेक्षित आहेत.';
  if (coldDay) return 'पुढील आठवड्यात थंडी वाढू शकते.';
  return '';
}

export function buildWeatherSnapshot(data: WeatherResponse): WeatherSnapshot {
  const current = data.current;
  if (!current || typeof current.temperature_2m !== 'number' || !Number.isFinite(current.temperature_2m)) {
    throw new Error('Weather data missing');
  }

  const forecast: WeatherForecastDay[] = [];
  const daily = data.daily;
  if (daily?.time && daily.temperature_2m_max && daily.temperature_2m_min) {
    const length = Math.min(
      daily.time.length,
      daily.temperature_2m_max.length,
      daily.temperature_2m_min.length,
    );
    for (let index = 0; index < length; index += 1) {
      forecast.push({
        date: daily.time[index],
        max: Math.round(daily.temperature_2m_max[index]),
        min: Math.round(daily.temperature_2m_min[index]),
        rain: Math.round(daily.precipitation_probability_max?.[index] ?? 0),
      });
    }
  }

  return {
    summary: `${Math.round(current.temperature_2m)}°C · ${weatherConditionFromCode(current.weather_code ?? -1)}`,
    humidity: typeof current.relative_humidity_2m === 'number'
      && Number.isFinite(current.relative_humidity_2m)
      ? Math.round(current.relative_humidity_2m)
      : null,
    forecast,
    alert: weatherAlertFor(forecast),
  };
}
