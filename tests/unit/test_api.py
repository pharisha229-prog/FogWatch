import json, sys, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).parents[2] / "backend"))
from functions import api
from services.http import ProviderError


def call(body, path="/routes/search"):
    res = api.handler({"rawPath": path, "body": body})
    return res["statusCode"], json.loads(res["body"])


GOOD = json.dumps({"origin": [77.0, 11.0], "destination": [76.7, 11.4], "mode": "car"})


class ApiTests(unittest.TestCase):
    def test_bad_requests(self):
        for body in ("", "[]", "{", json.dumps({"mode": "boat"}),
                     json.dumps({"mode": "car", "origin": [999, 0]})):
            self.assertEqual(call(body)[0], 400, body)

    def test_provider_failure_is_503(self):
        with patch.object(api.routing, "directions", side_effect=ProviderError("down", 500)):
            self.assertEqual(call(GOOD)[0], 503)

    def test_unexpected_error_is_hidden(self):
        with patch.object(api.routing, "directions", side_effect=RuntimeError("secret")):
            status, body = call(GOOD)
        self.assertEqual(status, 500)
        self.assertNotIn("secret", body["error"])


if __name__ == "__main__":
    unittest.main()
