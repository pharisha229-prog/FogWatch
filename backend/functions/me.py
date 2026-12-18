"""Private endpoints. The user id comes only from the verified Cognito token."""
import json, os
from services.routing import PROFILES
from database.store import Store

_store = None


def store():
    global _store
    if _store is None:
        import boto3
        db = boto3.resource("dynamodb")
        _store = Store(db.Table(os.environ["SAVED_TABLE"]), db.Table(os.environ["HISTORY_TABLE"]))
    return _store


def reply(status, body):
    return {"statusCode": status, "headers": {"Content-Type": "application/json"},
            "body": json.dumps(body)}


def text(value, field, limit=200):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{field} is required (up to {limit} characters).")
    return value.strip()


def coords(value, field):
    if (isinstance(value, list) and len(value) == 2 and all(type(v) in (int, float) for v in value)
            and -180 <= value[0] <= 180 and -90 <= value[1] <= 90):
        return value
    raise ValueError(f"{field}: invalid coordinates.")


def route_body(body):
    if body.get("travelMode") not in PROFILES:
        raise ValueError("travelMode is invalid.")
    return {"origin": {"label": text(body.get("originLabel"), "originLabel"), "coords": coords(body.get("originCoords"), "originCoords")},
            "destination": {"label": text(body.get("destinationLabel"), "destinationLabel"), "coords": coords(body.get("destinationCoords"), "destinationCoords")},
            "travelMode": body["travelMode"]}


def handler(event, context=None, db=None):
    try:
        claims = event.get("requestContext", {}).get("authorizer", {}).get("jwt", {}).get("claims", {})
        user = claims.get("sub")
        if not user:
            return reply(401, {"error": "Sign in required."})
        db = db or store()
        key = event.get("routeKey", "")
        token = (event.get("queryStringParameters") or {}).get("nextToken")
        if key == "GET /routes/saved":
            return reply(200, db.list_saved(user, token))
        if key == "GET /routes/history":
            return reply(200, db.list_history(user, token))
        if key == "DELETE /routes/{routeId}":
            found = db.delete_route(user, (event.get("pathParameters") or {}).get("routeId", ""))
            return reply(200, {"deleted": True}) if found else reply(404, {"error": "Not found."})
        if key in ("POST /routes/save", "POST /routes/history"):
            raw = event.get("body") or ""
            if len(raw) > 20000:
                raise ValueError("Request is too large.")
            body = json.loads(raw)
            if not isinstance(body, dict):
                raise ValueError("Body must be a JSON object.")
            if key == "POST /routes/save":
                return reply(201, db.save_route(user, route_body(body)))
            entry = {**route_body(body), "riskSummary": body.get("riskSummary", {})}
            return reply(201, db.add_history(user, entry))
        return reply(404, {"error": "Not found."})
    except json.JSONDecodeError:
        return reply(400, {"error": "Body must be valid JSON."})
    except ValueError as e:
        return reply(400, {"error": str(e)})
    except Exception:
        import logging
        logging.getLogger().exception("Unhandled error")
        return reply(500, {"error": "Internal server error."})
