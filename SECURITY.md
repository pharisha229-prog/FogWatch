# Security
**Done (unit tested):** input validation on every endpoint, request size limits, the user id taken only from the verified token, ownership checks on delete, hashed passwords (PBKDF2) and login throttling in local mode, no raw error details in responses, page text written with `textContent` (no HTML injection), keys read from environment variables.
**Written, not deployed:** Cognito JWT authorizer, per-table IAM policies, encrypted DynamoDB tables, API throttling, CORS limited to one origin.
**Not done:** security audit, dependency scanning, penetration or cross-user tests against real AWS, WAF.
No security certification is claimed. Local accounts must never be used in production.
