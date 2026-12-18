"""Visibility risk classification. Thresholds are indicative, not a safety standard."""
import math
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Thresholds:
    high_below_m: float = 1000
    low_above_m: float = 5000
    max_age: timedelta = timedelta(hours=3)


@dataclass(frozen=True)
class Assessment:
    risk: str          # LOW, MEDIUM, HIGH, UNKNOWN
    kind: str          # "forecast" or "observed"
    stale: bool
    explanation: str


def classify(visibility_m, retrieved_at: datetime | None, now: datetime,
             kind: str = "forecast", limits: Thresholds = Thresholds()) -> Assessment:
    """retrieved_at is the fetch time (forecast) or observation time (observed).
    Both datetimes must be timezone-aware."""
    if kind not in ("forecast", "observed"):
        raise ValueError("kind must be 'forecast' or 'observed'")

    def unknown(reason, stale=False):
        return Assessment("UNKNOWN", kind, stale, reason)

    if visibility_m is None:
        return unknown("Visibility data unavailable.")
    if (isinstance(visibility_m, bool) or not isinstance(visibility_m, (int, float))
            or not math.isfinite(visibility_m) or visibility_m < 0):
        return unknown("Invalid visibility value rejected.")
    if retrieved_at is None or retrieved_at > now:
        return unknown("Data timestamp missing or invalid.")

    if visibility_m < limits.high_below_m:
        risk = "HIGH"
    elif visibility_m <= limits.low_above_m:
        risk = "MEDIUM"
    else:
        risk = "LOW"

    stale = now - retrieved_at > limits.max_age
    if stale and risk == "LOW":
        return unknown("Data is out of date; refresh before relying on it.", True)
    note = " Data is out of date." if stale else ""
    return Assessment(risk, kind, stale,
                      f"{kind.capitalize()} visibility {visibility_m:,.0f} m.{note}")
