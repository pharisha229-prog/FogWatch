# API
Errors: `{"error": "..."}` with 400 invalid, 401 sign-in needed, 404 not found, 429 limited, 503 provider down, 500 internal.
## Public
- `POST /routes/search` and `POST /routes/analyze`: `{origin, destination, mode, country?, departure?, alternatives?}`. Places are names or `[lon, lat]`. `mode`: car, bus, motorbike, bicycle, other. `departure`: ISO time with zone, within 5 days. `analyze` adds `analysis` per route plus `recommendation`.
## Private (bearer token)
- `POST /routes/save` (201), `GET /routes/saved`, `DELETE /routes/{routeId}`, `POST /routes/history` (201), `GET /routes/history`. Lists return `items` and `nextToken`.
## Local only
- `POST /auth/register`, `POST /auth/login` (returns `token`). In AWS, Cognito replaces these.
Not implemented: `/weather/*`, `/alerts*`, `/users/*`, `/ai/explain-route`, `GET /routes/{routeId}`.
