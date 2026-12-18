"""DynamoDB access for saved routes and history. Every call needs the verified user id."""
import base64, json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

HISTORY_DAYS = 90


def to_db(value):
    """DynamoDB rejects Python floats, so convert them to Decimal."""
    return json.loads(json.dumps(value), parse_float=Decimal)


def from_db(value):
    return json.loads(json.dumps(value, default=lambda d: float(d) if d % 1 else int(d)))


def _key_eq(user_id):
    from boto3.dynamodb.conditions import Key  # imported lazily so tests need no boto3
    return Key("userId").eq(user_id)


class Store:
    def __init__(self, saved, history, key_eq=_key_eq):
        self.saved, self.history, self.key_eq = saved, history, key_eq

    def _page(self, table, user_id, token, newest_first):
        args = {"KeyConditionExpression": self.key_eq(user_id), "Limit": 20,
                "ScanIndexForward": not newest_first}
        if token:
            args["ExclusiveStartKey"] = json.loads(base64.urlsafe_b64decode(token))
            if args["ExclusiveStartKey"].get("userId") != user_id:
                raise ValueError("Invalid page token.")
        result = table.query(**args)
        last = result.get("LastEvaluatedKey")
        return {"items": from_db(result["Items"]),
                "nextToken": base64.urlsafe_b64encode(json.dumps(from_db(last)).encode()).decode() if last else None}

    def save_route(self, user_id, route):
        item = to_db({"userId": user_id, "routeId": str(uuid4()), **route,
                      "createdAt": datetime.now(timezone.utc).isoformat()})
        self.saved.put_item(Item=item)
        return from_db(item)

    def list_saved(self, user_id, token=None):
        return self._page(self.saved, user_id, token, False)

    def delete_route(self, user_id, route_id):
        """Returns False if the route does not exist for this user."""
        try:
            self.saved.delete_item(Key={"userId": user_id, "routeId": route_id},
                                   ConditionExpression="attribute_exists(routeId)")
            return True
        except Exception as e:
            if type(e).__name__ == "ConditionalCheckFailedException" or "ConditionalCheck" in str(e):
                return False
            raise

    def add_history(self, user_id, entry):
        now = datetime.now(timezone.utc)
        item = to_db({"userId": user_id, "historyId": f"{now.isoformat()}#{uuid4()}", **entry,
                      "searchedAt": now.isoformat(),
                      "expiresAt": int((now + timedelta(days=HISTORY_DAYS)).timestamp())})
        self.history.put_item(Item=item)
        return from_db(item)

    def list_history(self, user_id, token=None):
        return self._page(self.history, user_id, token, True)
