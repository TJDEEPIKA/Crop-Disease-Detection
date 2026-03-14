from __future__ import annotations

from dataclasses import dataclass

import requests


@dataclass(frozen=True)
class WeatherNow:
    temperature_c: float
    humidity_pct: float
    rainfall_mm_1h: float


def fetch_openweather_now(api_key: str, lat: float, lon: float, timeout_s: float = 6.0) -> WeatherNow:
    """
    Optional integration. Requires an OpenWeatherMap API key.
    """
    url = "https://api.openweathermap.org/data/2.5/weather"
    resp = requests.get(
        url,
        params={"lat": lat, "lon": lon, "appid": api_key, "units": "metric"},
        timeout=timeout_s,
    )
    resp.raise_for_status()
    data = resp.json()
    temp = float(data["main"]["temp"])
    hum = float(data["main"]["humidity"])
    rain = 0.0
    if "rain" in data and isinstance(data["rain"], dict):
        rain = float(data["rain"].get("1h", 0.0) or 0.0)
    return WeatherNow(temperature_c=temp, humidity_pct=hum, rainfall_mm_1h=rain)

