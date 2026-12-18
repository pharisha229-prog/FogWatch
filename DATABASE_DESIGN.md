# Database (DynamoDB, on demand, encrypted)
- `fogwatch-saved-routes`: key `userId` + `routeId`. Items hold origin, destination, travelMode, createdAt.
- `fogwatch-history`: key `userId` + `historyId` (time then id, newest first). Holds route, riskSummary, searchedAt. `expiresAt` TTL deletes after 90 days.
Pages of 20 with `nextToken`. The user id always comes from the token. Local mode uses SQLite with the same code path. Users, alerts and preferences tables are not built.
