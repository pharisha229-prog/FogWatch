FogWatch
🌐 LIVE DEMO – Open FogWatch Website
See the Road. Know the Risk. Travel Safer.

FogWatch shows the **forecast** visibility along a road route, so travellers can see where fog may reduce visibility before they leave.

**Problem:** weather apps show conditions at a place, not along a whole route.
**Solution:** FogWatch gets a real route, samples it about every 10 km, fetches an hourly forecast for the time you would reach each point, classifies visibility risk and explains the data quality.

## Status
| Feature | Status |
|---|---|
| Visibility rules, route sampling, segments, confidence, recommendation, cache, saved routes and history logic | Implemented, unit tested (24 tests) |
| Route search, map, charts, country select, 5 draft languages, account panel, alerts, rule-based assistant | Implemented, tried in a browser only in part (route and map); the rest is not browser-tested |
| Local accounts (SQLite) | Implemented for development only |
| AWS (Lambda, API Gateway, Cognito, DynamoDB), `infrastructure/template.yaml` | Written, **never deployed or validated** |
| SNS notifications, Bedrock AI, Amazon Translate, 50+ languages | **Not implemented** (a translation script exists, not run) |

## Run locally (Python 3.11+, Node optional)
1. Get a free openrouteservice key.
2. Terminal 1: `$env:ORS_API_KEY="your_key"` then `python local_server.py`
3. Terminal 2: `python -m http.server 8000 -d frontend`
4. Open http://localhost:8000
5. Tests: `python -m unittest discover -s tests -t .`

Never commit your key. `.env` and `local_data.db` are ignored by git.

## Known limitations
- All risk is **forecast** from Open-Meteo model grids (not road observations). Thresholds (1,000 m and 5,000 m) are indicative, not a safety standard.
- Alternatives work only for trips under 100 km (provider limit). Free-tier limits apply.
- Translations are unreviewed drafts. Backend messages and the new panels are English only.
- Alerts appear on the page only. Nothing is sent.
- Bus and motorbike use car routing.

## Folders
`frontend/` web app, `backend/` Lambda code, `local/` dev-only accounts, `infrastructure/` AWS template, `tests/`, `docs/`, `tools/`.

## Credits and licences
Weather: Open-Meteo (CC BY 4.0, free tier non-commercial). Routing: openrouteservice. Map: Leaflet (BSD-2) with OpenStreetMap data (ODbL). Fonts: Overpass (OFL).
