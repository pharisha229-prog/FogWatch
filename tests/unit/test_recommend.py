import unittest
from backend.services.recommend import explain, recommend
from backend.services import weather


def route(risks, conf="MEDIUM", cov=100):
    segs = [{"risk": r, "start_km": i * 10, "end_km": i * 10,
             "samples": [{"km": i * 10, "weather": {"visibility": None if r == "UNKNOWN" else 3000}}]}
            for i, r in enumerate(risks)]
    return {"analysis": {"segments": segs, "confidence": conf, "coverage_percent": cov}}


class RecommendTests(unittest.TestCase):
    def test_recommends_fewer_risk_points(self):
        out = recommend([route(["HIGH", "LOW"]), route(["LOW", "LOW"])])
        self.assertEqual(out["recommended"], 1)

    def test_no_recommendation_with_poor_data(self):
        self.assertIsNone(recommend([route(["LOW"]), route(["LOW"], "LOW", 60)])["recommended"])
        self.assertIsNone(recommend([route(["LOW"])])["recommended"])

    def test_equal_routes_get_no_recommendation(self):
        self.assertIsNone(recommend([route(["LOW"]), route(["LOW"])])["recommended"])

    def test_explain_mentions_missing_data(self):
        text = " ".join(explain(route(["UNKNOWN", "LOW"])["analysis"]))
        self.assertIn("not assumed clear", text)


class CacheTests(unittest.TestCase):
    def test_second_call_uses_cache(self):
        weather._cache.clear()
        calls = []
        fetch = lambda url, params: calls.append(1) or [{"hourly": {}}]
        weather.forecasts([(11.0, 77.0)], fetch)
        weather.forecasts([(11.0, 77.0)], fetch)
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
