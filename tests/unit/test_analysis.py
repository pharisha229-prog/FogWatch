"""Uses synthetic fixtures to test logic; they are not weather data."""
import unittest
from datetime import datetime, timezone
from backend.services.analysis import analyze, sample

NOW = datetime(2026, 12, 17, 6, tzinfo=timezone.utc)
ROUTE = {"geometry": [[0, 0], [0.5, 0]], "distance_m": 55600, "duration_s": 3600}


def fake(values):
    def fetch(points):
        return [{"hourly": {"time": [NOW.timestamp(), NOW.timestamp() + 3600],
                            "visibility": [values(i)] * 2}} for i in range(len(points))]
    return fetch


class AnalysisTests(unittest.TestCase):
    def test_sample_keeps_ends(self):
        points = sample(ROUTE["geometry"])
        self.assertEqual(points[0]["lon"], 0)
        self.assertAlmostEqual(points[-1]["lon"], 0.5)

    def test_segments_and_confidence(self):
        result = analyze(ROUTE, NOW, fake(lambda i: 500 if i < 2 else 9000), NOW)
        self.assertEqual([s["risk"] for s in result["segments"]], ["HIGH", "LOW"])
        self.assertEqual(result["confidence"], "MEDIUM")

    def test_missing_data_is_never_low(self):
        result = analyze(ROUTE, NOW, fake(lambda i: None), NOW)
        self.assertEqual(result["counts"]["LOW"], 0)
        self.assertEqual(result["confidence"], "INSUFFICIENT DATA")


if __name__ == "__main__":
    unittest.main()
