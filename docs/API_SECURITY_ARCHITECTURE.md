# CampusPulse AI — API Security Architecture

Aggregate-only analytics API security architecture (Phase A/B/C + Phase D remediation).

## Scope

The CampusPulse AI Aggregate Analytics API (`api/main.py`) is intentionally **aggregate-only**. It does not expose individual student predictions, mental health scores, stress classifications, or any row-level data. All responses are aggregated across cohorts. This document describes the security controls that enforce that boundary.

## Security Controls

### 1. Authentication (fail-closed in production)

Bearer token authentication via `require_auth()` (FastAPI `HTTPBearer`, `auto_error=False`).

- Keys are read from `CAMPUSPULSE_API_KEY` (single) and/or `CAMPUSPULSE_API_KEYS` (comma-separated list).
- Comparison uses `hmac.compare_digest` (constant-time) to prevent timing attacks.
- Unauthorized requests return `401` with `WWW-Authenticate: Bearer`.
- Secret values are never echoed in responses or logs.
- When no keys are configured, authentication is **disabled** (backward compatible for development/testing).
- **Production fail-closed:** `_validate_production_auth()` runs at import time. When `CAMPUSPULSE_ENV=production` and no keys are configured, the application raises `RuntimeError` and refuses to start. Auth failure is surfaced independently of Redis availability.

### 2. Trusted-proxy client identity

`_client_ip()` derives the client identity from `X-Forwarded-For` / `X-Real-IP` **only** when `CAMPUSPULSE_TRUSTED_PROXIES` is non-empty. Otherwise the direct peer address (`request.client.host`) is used. This prevents proxy-spoofing of rate-limit and governance identity.

### 3. Distributed rate limiting (fail-closed)

`_check_rate_limit()` enforces a sliding-window rate limit per client (`CAMPUSPULSE_RATE_LIMIT_MAX`, `CAMPUSPULSE_RATE_LIMIT_WINDOW`).

- Production mandates Redis (`_build_rate_limiter()`); no in-memory fallback in production.
- Redis reservation uses an atomic Lua script so concurrent workers cannot interleave check-and-write.
- Budget exhaustion → `429` with `Retry-After` header.
- Backend failure at runtime → `503` (fail-closed, never allows through ungoverned).

### 4. Repeated-query privacy governance (Phase B)

`_enforce_query_governance()` enforces per-query and per-client budgets over a rolling window to block reconstruction/differencing attacks.

- Only `APPROVED_DIMENSIONS` (gender, academic_level, country, platform, purpose, stress_level) participate in query normalization.
- Queries are normalized canonically (sorted dimensions/categories, cohort-size banding) so reordering and band-hopping are detected as equivalent queries.
- Production mandates Redis (`_build_governance_state()`); no in-memory fallback in production.
- Atomic Lua-script reservation; bounded fingerprint count per client (`MAX_FINGERPRINTS_PER_CLIENT = 1000`).
- State unavailable → `503` (fail-closed).

### 5. Request body guard

`_body_size_guard` middleware rejects `POST /aggregate/stats` bodies larger than `MAX_BODY_BYTES` (256 KiB) with `413`.

### 6. Input validation

`AggregateFeatures` uses Pydantic v2 with `extra="forbid"` and `StrictInt`:
- `cohort_size`: `StrictInt`, range `[1, 10000]` (bools and floats rejected).
- Category counts: non-negative ints (bools rejected).
- Totals (`total_*_hours`): `ge=0.0`, finite (NaN/Infinity rejected).
- Unexpected fields → `422`; identifiers such as `student_id`/`name` are rejected and never echoed.

### 7. Security headers

Applied to every response via middleware:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: no-referrer`

### 8. CORS

Origins restricted to `CAMPUSPULSE_CORS_ORIGINS` (configured list only). No wildcard with credentials. `allow_methods=["GET", "POST"]`, `allow_headers=["Authorization", "Content-Type"]`.

### 9. Artifact integrity (L3)

`/model-info` reports each model artifact's presence, SHA-256, expected hash (from the trusted manifest), and verification status (`verified`/`mismatch`/`unavailable`). Production requires signature enforcement (`REQUIRE_SIGNATURE_ENFORCEMENT = CAMPUSPULSE_ENV == "production"`); missing public key or missing `cryptography` package results in fail-closed "unavailable".

### 10. Aggregate-only contract

Prohibited routes (`/predict/regression`, `/predict/classification`, `/predict/bastion`) return `404` and are excluded from OpenAPI. The root `/` endpoint lists only the aggregate endpoints (`/health`, `/model-info`, `/aggregate/stats`). No per-student rows or individual predictions are ever emitted.

## Production Mandates (fail-closed)

| Control | Production requirement | On failure |
|---|---|---|
| Authentication | `CAMPUSPULSE_API_KEY` or `CAMPUSPULSE_API_KEYS` set | Startup `RuntimeError` |
| Governance state | `CAMPUSPULSE_REDIS_URL` set, Redis reachable | Startup `RuntimeError` |
| Rate limiting | `CAMPUSPULSE_REDIS_URL` set, Redis reachable | Startup `RuntimeError` |
| Artifact signatures | Public key + `cryptography` present | Verification "unavailable" (fail-closed) |

No in-memory fallback is permitted for governance or rate limiting in production under any circumstance.

## Related documents

- `docs/API_PRIVACY_GOVERNANCE.md` — Responsible AI / privacy governance principles.
- `docs/API_DEPLOYMENT_SECURITY.md` — Production deployment checklist and operational readiness.
- `reports/API_SECURITY_REMEDIATION_REPORT.md` — Phase D remediation evidence and acceptance decision.
- `docs/governance/RESPONSIBLE_AI.md` — Authoritative governance rules.
