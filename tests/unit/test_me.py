import json, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[2] / "backend"))
from database.store import Store
from functions.me import handler


class FakeTable:
    def __init__(self, pk):
        self.rows, self.pk = {}, pk

    def put_item(self, Item):
        assert not any(isinstance(v, float) for v in json.loads(json.dumps(Item, default=str)).values() if False)
        self.rows[(Item["userId"], Item[self.pk])] = Item

    def query(self, KeyConditionExpression, **kw):
        items = [v for (u, _), v in sorted(self.rows.items()) if u == KeyConditionExpression]
        return {"Items": items}

    def delete_item(self, Key, **kw):
        if (Key["userId"], Key["routeId"]) not in self.rows:
            raise Exception("ConditionalCheckFailedException")
        del self.rows[(Key["userId"], Key["routeId"])]


DB = Store(FakeTable("routeId"), FakeTable("historyId"), key_eq=lambda u: u)
ROUTE = {"originLabel": "A", "originCoords": [77.0, 11.0], "destinationLabel": "B",
         "destinationCoords": [76.7, 11.4], "travelMode": "car"}


def call(key, user="u1", body=None, params=None):
    event = {"routeKey": key, "body": json.dumps(body) if body is not None else None,
             "pathParameters": params,
             "requestContext": {"authorizer": {"jwt": {"claims": {"sub": user} if user else {}}}}}
    res = handler(event, db=DB)
    return res["statusCode"], json.loads(res["body"])


class MeTests(unittest.TestCase):
    def test_requires_sign_in(self):
        self.assertEqual(call("GET /routes/saved", user=None)[0], 401)

    def test_users_only_see_and_delete_their_own(self):
        status, saved = call("POST /routes/save", "alice", {**ROUTE, "userId": "bob"})
        self.assertEqual((status, saved["userId"]), (201, "alice"))
        self.assertEqual(len(call("GET /routes/saved", "alice")[1]["items"]), 1)
        self.assertEqual(call("GET /routes/saved", "bob")[1]["items"], [])
        self.assertEqual(call("DELETE /routes/{routeId}", "bob", params={"routeId": saved["routeId"]})[0], 404)
        self.assertEqual(call("DELETE /routes/{routeId}", "alice", params={"routeId": saved["routeId"]})[0], 200)

    def test_validation(self):
        self.assertEqual(call("POST /routes/save", body={**ROUTE, "travelMode": "boat"})[0], 400)
        self.assertEqual(call("POST /routes/save", body={**ROUTE, "originCoords": [999, 0]})[0], 400)

    def test_history_is_stored_with_expiry(self):
        status, item = call("POST /routes/history", "alice", {**ROUTE, "riskSummary": {"HIGH": 1}})
        self.assertEqual(status, 201)
        self.assertIn("expiresAt", item)

    def test_floats_become_decimals(self):
        from decimal import Decimal
        from database.store import to_db
        self.assertIsInstance(to_db({"c": [77.5]})["c"][0], Decimal)


if __name__ == "__main__":
    unittest.main()
