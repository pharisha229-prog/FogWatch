# Testing
Run: `python -m unittest discover -s tests -t .` (24 tests: classification, sampling, grouping, confidence, recommendation, cache, API validation, ownership, pagination, login).
Not covered: live weather and routing calls, deployed AWS endpoints, browser and responsive UI tests, translation rendering, rate limiting beyond local login. Test data is synthetic, never real weather.
