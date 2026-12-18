"""Sample a route, classify each sample, group segments, rate data quality."""
import math
from datetime import datetime, timedelta, timezone
from .recommend import explain
from .visibility import classify
from .weather import at_time, forecasts


def km(a, b):
    """Haversine distance between [lon, lat] points."""
    lon1, lat1, lon2, lat2 = map(math.radians, (*a[:2], *b[:2]))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 12742 * math.asin(math.sqrt(h))


def sample(geometry, interval_km=10, max_samples=60):
    """Points spaced along the route line, including both ends."""
    lengths = [km(a, b) for a, b in zip(geometry, geometry[1:])]
    total = sum(lengths)
    count = max(1, min(max_samples - 1, math.ceil(total / interval_km)))
    out, i, done = [], 0, 0.0
    for n in range(count + 1):
        target = total * n / count
        while i < len(lengths) - 1 and done + lengths[i] < target:
            done += lengths[i]
            i += 1
        f = min(1, (target - done) / lengths[i]) if lengths[i] else 0
        a, b = geometry[i], geometry[i + 1]
        out.append({"lon": a[0] + (b[0] - a[0]) * f, "lat": a[1] + (b[1] - a[1]) * f,
                    "km": target})
    return out


def group(samples):
    segments = []
    for s in samples:
        if not segments or segments[-1]["risk"] != s["risk"]:
            segments.append({"risk": s["risk"], "start_km": s["km"], "samples": []})
        segments[-1]["end_km"] = s["km"]
        segments[-1]["samples"].append(s)
    return segments


def confidence(samples, spacing_km, lead_hours):
    """Data quality only. HIGH is reserved for observations, which we lack."""
    coverage = sum(s["risk"] != "UNKNOWN" for s in samples) / len(samples)
    if coverage < 0.5:
        return "INSUFFICIENT DATA", coverage
    far = any((s.get("grid_km") or 0) > 10 for s in samples)
    low = coverage < 0.9 or far or spacing_km > 25 or lead_hours > 48
    return ("LOW" if low else "MEDIUM"), coverage


def analyze(route, departure: datetime, fetch_forecasts=forecasts, now=None):
    """departure must be timezone-aware."""
    now = now or datetime.now(timezone.utc)
    samples = sample(route["geometry"])
    data = fetch_forecasts([(s["lat"], s["lon"]) for s in samples])
    total = samples[-1]["km"]
    for s, f in zip(samples, data):
        fraction = s["km"] / total if total else 0
        eta = departure + timedelta(seconds=route["duration_s"] * fraction)
        values = at_time(f, eta.timestamp())
        a = classify(values.get("visibility"), now, now)
        grid = ([f["longitude"], f["latitude"]] if "latitude" in f else None)
        s.update(risk=a.risk, explanation=a.explanation, weather=values,
                 forecast_for=eta.isoformat(), grid=grid,
                 grid_km=km([s["lon"], s["lat"]], grid) if grid else None)
    segments = group(samples)
    spacing = total / max(1, len(samples) - 1)
    lead = (departure - now).total_seconds() / 3600
    label, coverage = confidence(samples, spacing, lead)
    result = {"kind": "forecast", "source": "Open-Meteo", "retrieved_at": now.isoformat(),
            "distance_m": route["distance_m"], "duration_s": route["duration_s"],
            "sample_spacing_km": round(spacing, 1), "confidence": label,
            "coverage_percent": round(coverage * 100), "segments": segments,
            "counts": {r: sum(g["risk"] == r for g in segments)
                       for r in ("LOW", "MEDIUM", "HIGH", "UNKNOWN")}}
    result["explanation"] = explain(result)
    return result
