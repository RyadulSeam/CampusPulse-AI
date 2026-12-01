# CampusPulse AI — API Deployment Security

Production deployment checklist and operational readiness for the aggregate analytics API.

## Production environment requirements

Set `CAMPUSPULSE_ENV=production` and provide the following:

| Variable | Purpose | Required in production |
|---|---|---|
| `CAMPUSPULSE_API_KEY` / `CAMPUSPULSE_API_KEYS` | Bearer auth keys (at least one required) | **Yes** — startup fails closed without |
| `CAMPUSPULSE_REDIS_URL` | Redis connection URL (e.g. `redis://host:6379/0`) | **Yes** — governance + rate limiting |
| `CAMPUSPULSE_ARTIFACT_MANIFEST_PUBLIC_KEY` | Public key for manifest signature verification | Required for signature enforcement |
| `CAMPUSPULSE_TRUSTED_PROXIES` | Comma-separated trusted proxy IPs for `X-Forwarded-For`/`X-Real-IP` | Optional (peer address used if unset) |
| `CAMPUSPULSE_CORS_ORIGINS` | Allowed CORS origins | Required if frontend calls the API |
| `CAMPUSPULSE_RATE_LIMIT_MAX` / `CAMPUSPULSE_RATE_LIMIT_WINDOW` | Rate limit budget | Optional (defaults: 60 / 60s) |
| `CAMPUSPULSE_GOVERNANCE_BUDGET` / `CAMPUSPULSE_GOVERNANCE_WINDOW` | Query governance budget | Optional (defaults: 3 / 3600s) |
| `CAMPUSPULSE_GOVERNANCE_BACKEND` / `CAMPUSPULSE_RATE_LIMIT_BACKEND` | Backend selector | Leave `auto` in production |

Never commit real `.env` files (see `.gitignore`; `.env.example` is the trackable template).

## Fail-closed production guarantees

At import/startup, the application refuses to start if any production mandate is unmet:

1. **Authentication:** `CAMPUSPULSE_ENV=production` with no keys → `RuntimeError` (startup refused).
2. **Governance state:** production requires Redis; missing URL or unreachable Redis → `RuntimeError`.
3. **Rate limiting:** production requires Redis; missing URL or unreachable Redis → `RuntimeError`.

No in-memory fallback exists for governance or rate limiting in production under any circumstance.

At runtime, backend failures fail closed:
- Governance state unavailable → `503` "Query governance temporarily unavailable."
- Rate limiter unavailable → `503` "Rate limiting temporarily unavailable."

## Redis requirements

Provision a Redis instance with persistence enabled (AOF and/or RDB). Governance and rate-limit state carry TTLs equal to their windows, but persistence survives restarts.

- Use a dedicated database index (e.g. `/0`).
- Monitor Redis availability and memory usage.
- Implement Redis backup procedures for governance state.
- In CI, the `redis:7-alpine` service is used with `CAMPUSPULSE_REDIS_URL=redis://localhost:6379/0`; integration tests must run against real Redis (zero skips) — see `.github/workflows/ci.yml`.

## Network & transport

- Terminate TLS at the ingress/load balancer; serve the API over HTTPS only.
- Configure trusted proxies so `X-Forwarded-For`/`X-Real-IP` are honored only from known infrastructure.
- Restrict CORS to configured origins; never use wildcard origins with credentials.

## Security headers

Every response carries:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: no-referrer`

## Request limits

- Body size: `POST /aggregate/stats` limited to 256 KiB (`413` if exceeded).
- `cohort_size`: `[1, 10000]`; `MAX_COHORT_RECORDS = 10_000` records per request.
- Rate limit: `CAMPUSPULSE_RATE_LIMIT_MAX` requests per window.

## Artifact integrity

`/model-info` reports each model artifact's SHA-256, expected hash (trusted manifest), and status (`verified`/`mismatch`/`unavailable`). In production, signature enforcement is required; if the public key is unset or `cryptography` is missing, verification reports "unavailable" (fail-closed — the manifest is not trusted).

Verify artifacts are present and the manifest is correctly signed before deploying.

## Operational checklist

- [ ] `CAMPUSPULSE_ENV=production`
- [ ] At least one of `CAMPUSPULSE_API_KEY` / `CAMPUSPULSE_API_KEYS` configured
- [ ] Redis provisioned with persistence; `CAMPUSPULSE_REDIS_URL` set
- [ ] Artifact manifest + signature verification configured (`CAMPUSPULSE_ARTIFACT_MANIFEST_PUBLIC_KEY`)
- [ ] Trusted proxies configured (`CAMPUSPULSE_TRUSTED_PROXIES`)
- [ ] CORS origins configured (`CAMPUSPULSE_CORS_ORIGINS`)
- [ ] TLS termination; HTTPS only
- [ ] `.env` not committed; `.env.example` used as template
- [ ] Redis monitoring + backups in place
- [ ] Full test suite green (`pytest tests/`), CI green against latest commit
- [ ] No real credentials in logs, tests, or reports

## Related documents

- `docs/API_SECURITY_ARCHITECTURE.md` — security controls.
- `docs/API_PRIVACY_GOVERNANCE.md` — Responsible AI / privacy governance.
- `reports/API_SECURITY_REMEDIATION_REPORT.md` — Phase D remediation evidence and acceptance decision.
- `docs/governance/RESPONSIBLE_AI.md` — authoritative governance rules.
