"""Open-Meteo forecasts. These are model values, never road observations."""
import time
from .http import ProviderError, request_json

URL = "https://api.open-meteo.com/v1/forecast"
FIELDS = ("visibility,temperature_2m,relative_humidity_2m,wind_speed_10m,"
          "wind_direction_10m,precipitation,weather_code,cloud_cover")


CACHE_SECONDS = 900
_cache = {}  # per Lambda container only; lost on restart


def forecasts(points, fetch=request_json, clock=time.monotonic):
    """points are (lat, lon). Returns one forecast per point, in order.
    Points fetched within the last 15 minutes are reused to save API calls."""
    keys = [(round(p[0], 3), round(p[1], 3)) for p in points]
    missing = [k for k in dict.fromkeys(keys)
               if k not in _cache or clock() - _cache[k][0] > CACHE_SECONDS]
    if missing:
        data = fetch(URL, params={
            "latitude": ",".join(f"{k[0]:.4f}" for k in missing),
            "longitude": ",".join(f"{k[1]:.4f}" for k in missing),
            "hourly": FIELDS, "timeformat": "unixtime", "forecast_days": 7})
        data = data if isinstance(data, list) else [data]
        if len(data) != len(missing):
            raise ProviderError("Incomplete weather response.")
        for k, forecast in zip(missing, data):
            _cache[k] = (clock(), forecast)
    return [_cache[k][1] for k in keys]


def at_time(forecast, unix):
    """Nearest hourly values, or an empty dict if none is within 30 minutes."""
    hourly = forecast.get("hourly", {})
    times = hourly.get("time") or []
    if not times:
        return {}
    i = min(range(len(times)), key=lambda n: abs(times[n] - unix))
    if abs(times[i] - unix) > 1800:
        return {}
    return {k: v[i] for k, v in hourly.items()}
