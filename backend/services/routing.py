"""openrouteservice geocoding and directions."""
import os
from .http import ProviderError, request_json

HOST = os.getenv("HEIGIT_BASE_URL", "https://api.heigit.org")
PROFILES = {"car": "driving-car", "bus": "driving-car",
            "motorbike": "driving-car", "bicycle": "cycling-regular", "other": "driving-car"}


def _auth():
    key = os.getenv("ORS_API_KEY")
    if not key:
        raise ProviderError("Routing is not configured: set ORS_API_KEY.")
    return {"Authorization": key}


def geocode(text, country=None, fetch=request_json):
    if not text or not text.strip() or len(text) > 200:
        raise ValueError("Enter a location (up to 200 characters).")
    data = fetch(f"{HOST}/pelias/v1/search", params={"text": text.strip(), "size": 5,
                         **({"boundary.country": country} if country else {})},
                 headers=_auth())
    return [{"label": f["properties"]["label"], "coords": f["geometry"]["coordinates"]}
            for f in data.get("features", [])]


def directions(start, end, mode, alternatives=False, fetch=request_json):
    """start/end are [lon, lat]. Returns (routes, notices)."""
    if mode not in PROFILES:
        raise ValueError("Unsupported travel mode.")
    url = f"{HOST}/openrouteservice/v2/directions/{PROFILES[mode]}/geojson"
    body = {"coordinates": [start, end]}
    notices = []
    if mode in ("bus", "motorbike"):
        notices.append(f"No {mode} profile: car routing used.")
    if alternatives:
        body["alternative_routes"] = {"target_count": 3}
    try:
        data = fetch(url, body=body, headers=_auth())
    except ProviderError as e:
        if not (alternatives and e.status == 400):
            raise
        del body["alternative_routes"]
        data = fetch(url, body=body, headers=_auth())
        notices.append("Alternatives unavailable for this trip (provider limit is 100 km).")
    routes = [{"geometry": f["geometry"]["coordinates"],
               "distance_m": f["properties"]["summary"]["distance"],
               "duration_s": f["properties"]["summary"]["duration"]}
              for f in data.get("features", [])]
    if not routes:
        raise ProviderError("No route found.", 404)
    return routes, notices
