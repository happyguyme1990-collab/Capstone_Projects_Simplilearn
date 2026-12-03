# NetPulse security assessment

## Scope

Reviewed the Hands-on 7 FastAPI, SQLAlchemy, SQLite, structured logging, React and Vite workspace before adding the Hands-on 9 controls. This assessment records controls that can be observed in this workspace and flags matters that need a wider deployment review. It does not claim an external penetration test.

| Area | Assessment | Evidence / follow-up |
| --- | --- | --- |
| Authentication | Confirmed gap in the starting Hands-on 7 application; implemented for Hands-on 9 | Bearer JWT login, active user lookup, fixed HS256 validation and a 30-minute expiry. |
| Authorization | Confirmed gap in the starting application; implemented for Hands-on 9 | All device, alert and analytics routes require an active user. Device creation and status updates require the current database role to be admin. |
| Validation | Already protected in several inputs; requires review for product-specific limits | Pydantic validates device type, status and IPv4 address. Review any additional business limits before production use. |
| SQL queries | Already protected | SQLAlchemy ORM statements use bound parameters; uniqueness is enforced by SQLite. |
| XSS | Already protected in the React rendering path | UI uses normal React text rendering and does not inject HTML. Review any future rich text or HTML rendering. |
| Error handling | Already protected in the API response path | Authentication failures are generic; role failures return 403; domain errors use safe messages. |
| Secrets | Requires local setup and deployment review | Signing secret is required from ignored `.env` or the environment; `.env.example` has placeholders. Production secret storage and rotation are not configured here. |
| Logging | Already protected for the reviewed authentication flow | Request IDs and structured events are retained. Passwords, token fields, authorization and secret fields are redacted; auth logs record only a generic failure type. |
| CORS | Restricted for the local frontend | Only the documented localhost origins on port 5173 are allowed. Update deliberately for another deployment origin. |
| Probe route | Reviewed as read-only | The route simulates a probe and does not update device or alert records. |

## Implemented boundaries and limitations

The browser keeps the access token in memory, so a refresh requires signing in again. Local development uses HTTP. This learning project does not provide refresh tokens, token revocation, MFA, password reset, production rate limiting, HTTPS termination or production secret management. These items require deployment-specific work before exposing the service beyond a local learning environment.

Passwords are supplied locally through ignored `.env` entries and are stored as Argon2 hashes. The seed command never overwrites an existing account. No passwords, hashes, access tokens or signing secrets belong in screenshots or source control.
