"""Lambda handler for POST /routes/search and POST /routes/analyze."""
import json, logging, os
from datetime import datetime, timedelta, timezone
from services import analysis, recommend, routing
from services.http import ProviderError

log = logging.getLogger()


def load_key():
    """In Lambda, read the routing key from SSM once per container."""
    name = os.getenv("ORS_KEY_PARAM")
    if name and not os.getenv("ORS_API_KEY"):
        import boto3
        value = boto3.client("ssm").get_parameter(Name=name, WithDecryption=True)
        os.environ["ORS_API_KEY"] = value["Parameter"]["Value"]


def place(value, field, country=None):
    """Accept [lon, lat] or a place name."""
    if isinstance(value, list):
        if (len(value) == 2 and all(type(v) in (int, float) for v in value)
                and -180 <= value[0] <= 180 and -90 <= value[1] <= 90):
            return {"label": None, "coords": value}
        raise ValueError(f"{field}: invalid coordinates.")
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} is required.")
    found = routing.geocode(value, country)
    if not found:
        raise ValueError(f"{field}: location not found.")
    return found[0]


def departure_time(text, now):
    if text is None:
        return now
    try:
        when = datetime.fromisoformat(text)
    except (TypeError, ValueError):
        raise ValueError("departure must be an ISO 8601 date and time.") from None
    if when.tzinfo is None:
        raise ValueError("departure must include a time zone.")
    if not now - timedelta(hours=1) <= when <= now + timedelta(days=5):
        raise ValueError("departure must be between now and 5 days ahead.")
    return when


def reply(status, body):
    return {"statusCode": status, "headers": {"Content-Type": "application/json"},
            "body": json.dumps(body)}


def handler(event, context=None):
    try:
        path = event.get("rawPath", "")
        if path not in ("/routes/search", "/routes/analyze"):
            return reply(404, {"error": "Not found."})
        raw = event.get("body") or ""
        if len(raw) > 4000:
            raise ValueError("Request is too large.")
        body = json.loads(raw)
        if not isinstance(body, dict):
            raise ValueError("Body must be a JSON object.")
        mode = body.get("mode")
        if not isinstance(mode, str) or mode not in routing.PROFILES:
            raise ValueError("mode must be one of: " + ", ".join(routing.PROFILES))
        now = datetime.now(timezone.utc)
        departure = departure_time(body.get("departure"), now)
        country = body.get("country") or None
        if country and not (isinstance(country, str) and len(country) == 2 and country.isalpha()):
            raise ValueError("country must be a two-letter code.")
        load_key()
        start = place(body.get("origin"), "origin", country)
        end = place(body.get("destination"), "destination", country)
        routes, notices = routing.directions(
            start["coords"], end["coords"], mode, body.get("alternatives") is True)
        if path == "/routes/analyze":
            for route in routes:
                route["analysis"] = analysis.analyze(route, departure, now=now)
        advice = recommend.recommend(routes) if path == "/routes/analyze" else None
        return reply(200, {"origin": start, "destination": end, "routes": routes,
                           "notices": notices, "recommendation": advice})
    except ValueError as e:
        message = "Body must be valid JSON." if isinstance(e, json.JSONDecodeError) else str(e)
        return reply(400, {"error": message})
    except ProviderError as e:
        status = e.status if e.status in (404, 429) else 503
        return reply(status, {"error": str(e)})
    except Exception:
        log.exception("Unhandled error")
        return reply(500, {"error": "Internal server error."})
