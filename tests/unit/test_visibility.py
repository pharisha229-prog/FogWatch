import unittest
from datetime import datetime, timedelta, timezone

from backend.services.visibility import classify

NOW = datetime(2026, 12, 17, 6, tzinfo=timezone.utc)


class ClassifyTests(unittest.TestCase):
    def test_boundaries(self):
        for metres, risk in [(0, "HIGH"), (999, "HIGH"), (1000, "MEDIUM"),
                             (5000, "MEDIUM"), (5001, "LOW")]:
            self.assertEqual(classify(metres, NOW, NOW).risk, risk, metres)

    def test_missing_or_invalid_is_unknown(self):
        for value in (None, -1, float("nan"), float("inf"), "800", True):
            self.assertEqual(classify(value, NOW, NOW).risk, "UNKNOWN", value)
        self.assertEqual(classify(9000, None, NOW).risk, "UNKNOWN")

    def test_stale(self):
        old = NOW - timedelta(hours=4)
        self.assertEqual(classify(9000, old, NOW).risk, "UNKNOWN")
        fog = classify(200, old, NOW)
        self.assertEqual((fog.risk, fog.stale), ("HIGH", True))


if __name__ == "__main__":
    unittest.main()
