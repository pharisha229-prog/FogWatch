# FogWatch

### *See the Road. Know the Risk. Travel Safer.*

## 🌐 Live Website

http://fogwatch-frontend-2026-unique.s3-website-ap-southeast-2.amazonaws.com

---

FogWatch shows the **forecast visibility along a road route**, so travellers can see where fog may reduce visibility before they leave.

**Problem:** Weather apps show conditions at a place, not along a whole route.

**Solution:** FogWatch gets a real route, samples it about every 10 km, fetches an hourly forecast for the time you would reach each point, classifies visibility risk and explains the data quality.

## Status

| Feature | Status |
|---|---|
| Visibility rules, route sampling, segments, confidence, recommendation, cache, saved routes and history logic | Implemented, unit tested (24 tests) |
| Route search, map, charts, country select, 5 draft languages, account panel, alerts, rule-based assistant | Implemented, partially browser-tested |
| Local accounts (SQLite) | Implemented for development only |
| AWS (Lambda, API Gateway, Cognito, DynamoDB), `infrastructure/template.yaml` | Written, not fully validated |
| SNS notifications, Bedrock AI, Amazon Translate, 50+ languages | Not implemented |

## Run Locally (Python 3.11+, Node optional)

1. Get a free OpenRouteService API key.

2. Open Terminal 1:

   ```powershell
   $env:ORS_API_KEY="your_key"
   python local_server.py
   ```

3. Open Terminal 2:

   ```bash
   python -m http.server 8000 -d frontend
   ```

4. Open [http://localhost:8000](http://localhost:8000).

5. Run tests:

   ```bash
   python -m unittest discover -s tests -t .
   ```

Never commit your API key. `.env` and `local_data.db` are ignored by Git.

## Known Limitations

- All risk is **forecast** from Open-Meteo model grids (not road observations). Thresholds (1,000 m and 5,000 m) are indicative, not a safety standard.
- Alternatives work only for trips under 100 km (provider limit). Free-tier limits apply.
- Translations are unreviewed drafts. Backend messages and the new panels are English only.
- Alerts appear on the page only. Nothing is sent.
- Bus and motorbike use car routing.

## Folders

- `frontend/` – Web app
- `backend/` – Lambda code
- `local/` – Development-only accounts
- `infrastructure/` – AWS template
- `tests/` – Unit tests
- `docs/` – Documentation
- `tools/` – Translation tools

## Credits and Licences

- Weather: Open-Meteo (CC BY 4.0, free tier non-commercial).
- Routing: OpenRouteService.
- Map: Leaflet (BSD-2) with OpenStreetMap data (ODbL).
- Fonts: Overpass (OFL).