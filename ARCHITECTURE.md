# FogWatch architecture (Phase 1)
*See the Road. Know the Risk. Travel Safer.*

## Flow
```mermaid
flowchart LR
  U[Browser] --> A[Amplify static frontend]
  U --> C[Cognito]
  U --> G[API Gateway HTTP API<br/>throttling + JWT]
  G --> L[Lambda Python]
  L --> R[openrouteservice<br/>geocode + directions]
  L --> W[Open-Meteo forecast]
  L --> D[(DynamoDB)]
  L --> S[SNS]
  L --> B[Bedrock / Translate]
  L --> M[CloudWatch]
```
Route and weather calls are public but throttled. Private data routes require a Cognito JWT; the user ID comes only from the token `sub`.

## Provider decisions
| Need | Choice | Constraints |
|---|---|---|
| Weather | Open-Meteo | Free tier is non-commercial only, under 10,000 calls/day, CC BY 4.0 attribution. Model **forecasts**, not road observations. |
| Geocoding, routing | openrouteservice | Free key; Standard plan lists 2,000 directions/day, 40/min. Alternatives only up to 100 km, max 3; driving routes up to 6,000 km. |
| Map | Leaflet + OSM-based tiles | Pick a tile host whose policy permits your traffic; show attribution. |

Consequences:
- All risk is labelled **forecast risk**. "Observed risk" needs a station source (future work).
- Long routes get no alternative comparison; the UI must say why.
- There is no bus profile: bus and motorbike use `driving-car` with a notice. A motorbike must not use the bicycle profile.
- ORS is moving from api.openrouteservice.org to api.heigit.org, so the base URL is an environment variable.
- Forecasts are matched to each sample's estimated arrival time.

## Folder structure
```
fogwatch/
  frontend/{index.html,pages,components,css,js/{api,auth,maps,weather,routes,dashboard,i18n},locales,assets}
  backend/{functions/{route_search,route_analysis,weather,alerts,users,ai_assistant},services,models,database,utils,requirements.txt}
  infrastructure/{template.yaml,iam,dynamodb,amplify}
  tests/{unit,integration,security}
  docs/  .env.example  *.md
```

## DynamoDB (on-demand, encrypted)
| Table | Partition key | Sort key | TTL | Access pattern |
|---|---|---|---|---|
| fogwatch-users | userId | - | none | get/update profile |
| fogwatch-saved-routes | userId | routeId | none | list, get, delete own |
| fogwatch-history | userId | historyId (timestamp#uuid) | 90 days | newest first, paginated |
| fogwatch-alerts | userId | alertId (timestamp#hash) | 30 days | list, mark read |
| fogwatch-preferences | userId | - | none | get/update |

No secondary indexes are needed for these patterns. Duplicate alerts are blocked by a conditional write on a hash of user, route, segment, risk and forecast hour.

## AWS services
SAM deploys API Gateway, Lambda, DynamoDB, SNS and IAM (one least-privilege role per function). The ORS key is held in SSM Parameter Store (SecureString). S3 is used only for SAM artifacts. Set an AWS Budgets alert before deploying.

## Checklist
- [x] Architecture, providers, schema (design only)
- [x] Visibility classification with unit tests
- [x] Route sampling, segments, confidence (unit tested)
- [ ] Weather and routing clients (written, not tested against live APIs; no caching yet)
- [x] Route Lambda handler (unit tested) and SAM template (not validated or deployed)
- [x] Basic frontend and map (not yet tested in a browser or against live APIs)
- [x] Saved routes and history backend with Cognito authorizer and DynamoDB (unit tested with a fake table; not deployed; no login screen yet)
- [x] Draft UI translations: en, ta, hi, ko, ar with RTL (unreviewed, untested in a browser)
- [x] Weather cache (15 min, in memory), rule-based route comparison and summary (unit tested)
- [x] Local mode: accounts, saved routes, history, in-page alerts (SQLite; unit tested; not a Cognito login)
- [x] Rule-based assistant (not AI)
- [ ] Bedrock AI, SNS notifications, 50+ languages, Cognito login screen, deployment
- [ ] Security review, integration tests, deployment, remaining documents

No AWS resource or external API has been configured or connected.
