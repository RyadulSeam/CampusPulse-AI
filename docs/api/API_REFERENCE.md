# CampusPulse AI — Aggregate Analytics API Reference

**Version:** 0.5.0
**Service:** Aggregate-only analytics API (Responsible AI compliant)
**Base URL (development):** `http://127.0.0.1:8000`

> **Responsible AI scope.** This API provides aggregate, research-grade
> insights only. It does not constitute a clinical diagnosis, must not be used
> to screen or rank individual students, and must not inform institutional
> decisions about individuals. See `docs/governance/RESPONSIBLE_AI.md`.

---

## 1. Architecture Decision — Why Aggregate-Only

The previous API exposed individual student prediction endpoints
(`/predict/regression`, `/predict/classification`, `/predict/batch`) that
returned a single student's predicted `Mental_Health_Score` or `Stress_Level`.
These directly violated Responsible AI Prohibitions #2 (individual student
screening), #5 (individual record exposure), and #6 (student ranking/rating).

Two remediation options were evaluated:

- **Option A — Aggregate descriptive analytics (chosen).** Accept pre-aggregated
  cohort counts/sums and return cohort-level statistics with subgroup
  suppression. No model inference is performed.
- **Option B — Aggregate model inference (rejected).** Running the ExtraTrees
  models on "average features" does **not** produce the mean of individual
  predictions (the model is non-linear), and Prohibition #5 explicitly forbids
  calculating individual predictions and then aggregating them as a workaround.
  No mathematically valid aggregate inference method exists for these
  artifacts.

**Conclusion:** The API does not perform model inference. It serves only
service/health/metadata endpoints and aggregate descriptive statistics computed
directly from supplied aggregate counts.

---

## 2. Endpoints

### `GET /` — Service metadata
Returns service name, version, auth status, and endpoint list. Public.

### `GET /health` — Liveness / readiness
Returns service status, auth status, and artifact presence flags. Public.
Does not expose filesystem paths.

### `GET /model-info` — Model metadata
Returns experiment registry IDs (`EXP-REG-008`, `EXP-CLS-007`), artifact presence,
SHA-256 checksums for out-of-band integrity verification, and verification
status (`verified` / `mismatch` / `unavailable`). The `classification.classes`
field reports the 4 raw `Stress_Level` categories (`["Low", "Medium", "High", "Very High"]`)
tracked by `/aggregate/stats`, while the Stage 8 classification artifact predicts
binary High Stress Risk (`Stress_Level` ordinal `>= 2`). Public.
Note: `models/*.joblib` binaries are `.gitignore`d; in a fresh clone without
provisioned artifacts, `/model-info` reports `artifact_present: false` and
`artifact_status: "unavailable"`.

### `POST /aggregate/stats` — Aggregate descriptive statistics
**Auth required** (when configured). **Rate limited.**
Accepts one or more pre-aggregated cohort feature sets and returns cohort-level
counts, percentages (with subgroup suppression for n < 5), and means of
supplied aggregate totals.

**Request body:**
```json
{
  "records": [
    {
      "cohort_size": 10,
      "gender_counts": {"Male": 5, "Female": 5},
      "academic_level_counts": {"Undergraduate": 10},
      "country_counts": {"USA": 6, "Canada": 4},
      "platform_counts": {"Instagram": 10},
      "purpose_counts": {"Education": 10},
      "stress_level_counts": {"Low": 2, "Medium": 3, "High": 3, "Very High": 2},
      "total_usage_hours": 40.0,
      "total_study_hours": 30.0,
      "total_sleep_hours": 70.0,
      "total_physical_activity_hours": 10.0
    }
  ]
}
```

**Response (single cohort):**
```json
{
  "cohort_size": 10,
  "gender": {"total": 10, "suppressed": false, "counts": {"Male": 5, "Female": 5}, "percentages": {"Male": 50.0, "Female": 50.0}},
  "mean_usage_hours": 4.0,
  "responsible_ai_note": "..."
}
```

**Response (multiple cohorts):** `{"cohorts": [...], "cohort_count": N}`.

**Suppression rules:**
- If `cohort_size < 5`, all subgroup distributions return
  `{"suppressed": true, "reason": "cohort size below minimum threshold (n < 5)"}`,
  with `counts` and `percentages` set to `null`.
- If `cohort_size >= 5` but an individual category count `< 5`, complementary
  suppression applies: `counts` and `percentages` for that dimension are
  `null` (`suppressed: true`). This prevents recovering a suppressed count as
  `cohort_size - sum(exposed_counts)`, which is a differencing/reconstruction
  attack.

### Removed endpoints
`/predict/regression`, `/predict/classification`, and `/predict/batch` are
**not registered** on the app and return HTTP 404. They are absent from the
OpenAPI schema — not merely hidden from documentation.

---

## 3. Authentication

Bearer-token authentication, configurable via environment variables:

| Variable | Description |
|---|---|
| `CAMPUSPULSE_API_KEY` | Single API key |
| `CAMPUSPULSE_API_KEYS` | Comma-separated list of API keys |

- If neither is set, auth is **disabled** (local development only). The `/`
  endpoint reports `auth_enabled: false`.
- Protected endpoints return **HTTP 401** for missing or invalid credentials.
- Credentials are compared in constant time (`hmac.compare_digest`).
- Secrets are never returned in responses or written to logs.

Example:
```bash
curl -H "Authorization: Bearer $CAMPUSPULSE_API_KEY" \
     -H "Content-Type: application/json" \
     -d '{"records":[...]}' \
     http://127.0.0.1:8000/aggregate/stats
```

---

## 4. Rate Limiting & Resource Controls

- **Rate limiting:** Distributed, per-client sliding window, shared across all
  workers/instances via Redis. Configurable via `CAMPUSPULSE_RATE_LIMIT_MAX`
  (default 60) and `CAMPUSPULSE_RATE_LIMIT_WINDOW` (default 60 seconds).
  Returns **HTTP 429** with `Retry-After` header when exceeded.
  - *Backend selection:* `CAMPUSPULSE_RATE_LIMIT_BACKEND` (`auto` | `redis`).
    Default (`auto`) uses an in-memory backend for development/testing and
    requires Redis in production (`CAMPUSPULSE_ENV=production` mandates Redis
    with no in-memory fallback).
  - *Fail-closed:* If the rate limiter backend is unavailable, requests are
    rejected with **HTTP 503** rather than allowed through ungoverned.
  - *Client identity:* The client IP is derived from `X-Forwarded-For` /
    `X-Real-IP` only when `CAMPUSPULSE_TRUSTED_PROXIES` is non-empty; otherwise
    the direct peer address is used. This prevents untrusted proxies from
    spoofing rate-limit identity.
  - *All budget checks and reservations run in a single atomic Redis Lua script*
    so concurrent workers cannot both observe available capacity and exceed the
    limit. State keys carry a TTL equal to the rate window, so state expires
    automatically.
- **Request body size limit:** 256 KiB (`MAX_BODY_BYTES`). Returns
  **HTTP 413** for oversized bodies on mutating endpoints.
- **Input collection limit:** Max 10,000 cohort records per request
  (`MAX_COHORT_RECORDS`).

---

## 5. Input Validation

- **Unexpected fields rejected** (`extra="forbid"`). Student identifiers,
  names, or any field not in the schema cause HTTP 422.
- **Counts** must be strict non-negative integers (no booleans, no floats).
- **Aggregate totals** must be finite, non-negative numbers. NaN and ±Infinity
  are rejected.
- **`cohort_size`** must be a strict integer in `[1, 10000]`.
- Categorical count keys are not restricted to the documented domains (a caller
  may supply any category label in a count map); the API does not validate
  category *names* because counts are pre-aggregated and no inference is run.
  The documented domains are listed in `docs/data/DATA_DICTIONARY.md` §3.

> **Note on numeric domains:** The DATA_DICTIONARY reports *observed* sample
> ranges (e.g. Age 18–24). Those are observed extrema, not universal valid
> values. The API does not accept raw per-student numeric features at all
> (only aggregate totals), so per-field numeric bounds are not enforced here.

---

## 6. Error Handling

All errors return sanitized JSON; raw exception strings, stack traces, and
filesystem paths are never returned.

| Status | Meaning |
|---|---|
| 401 | Missing/invalid authentication |
| 413 | Request body too large |
| 422 | Validation failed (missing/invalid/extra fields, non-finite numbers) |
| 429 | Rate limit exceeded |
| 500 | Internal error (generic message; details logged server-side only) |

---

## 7. Model Artifact Integrity (L3)

The API does not load model artifacts (no inference). `/model-info` reports:
- artifact presence,
- SHA-256 checksum of each artifact (`artifact_sha256`),
- the expected hash from the trusted manifest (`artifact_expected_sha256`),
- verification status (`artifact_status`): `"verified"`, `"mismatch"`, or
  `"unavailable"`.

Verification relies on a trusted manifest provisioned at
`MODELS_DIR/artifact_manifest.json` (see `ARTIFACT_MANIFEST_PATH`). The manifest
is a deployment-controlled trust anchor: it must be provisioned and protected
independently of the model artifacts it describes. A manifest stored beside the
artifacts and freely replaceable together with them does NOT provide an
independent trust anchor. When the manifest is absent or does not cover an
artifact, verification is reported as `"unavailable"` (never as a pass).

> **Security note:** The training workflow loads `.joblib` artifacts via
> `joblib.load`, which uses pickle. Only load artifacts from trusted,
> integrity-verified sources. The API never loads artifacts from
> user-controlled paths.

Example manifest (`models/artifact_manifest.json`):
```json
{
  "regression": { "sha256": "<sha256 of extra_trees_regressor.joblib>" },
  "classification": { "sha256": "<sha256 of extra_trees_classifier.joblib>" }
}
```

Operators should generate this manifest from integrity-verified artifacts and
provision it separately from the model files.

---

## 8. CORS

CORS is disabled by default (no origins allowed). Configure allowed origins via
`CAMPUSPULSE_CORS_ORIGINS` (comma-separated). When origins are configured, the
`CORSMiddleware` is registered with `allow_credentials=True` and only the
listed origins are reflected; wildcard origins with credentials are never used.
Allowed methods are `GET` and `POST`; allowed headers are `Authorization` and
`Content-Type`.

Security headers are applied to all responses: `X-Content-Type-Options:
nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`.

---

## 9. Local Setup

```bash
# 1. Copy and configure environment
cp .env.example .env
# Edit .env: set CAMPUSPULSE_API_KEY, rate limits, CORS origins as needed.

# 2. Run the API (development)
python -m api.main
# or: uvicorn api.main:app --host 127.0.0.1 --port 8000

# 3. Interactive docs at http://127.0.0.1:8000/docs
```

**Production:** Run behind a production ASGI server (e.g. `uvicorn` with
multiple workers or `gunicorn` with uvicorn workers) with auth keys configured,
CORS origins set, and debug disabled. `reload` is always off.

---

## 10. Security Limitations

- Rate limiting is distributed via Redis (see §4); in development/testing an
  in-memory backend is used by default. Multi-worker deployments must run
  against a shared Redis instance for global limits.
- No formal privacy certification or guaranteed anonymity is claimed. Minimum
  cohort-size suppression (n < 5) is a baseline safeguard, not a guarantee.
- The API accepts pre-aggregated counts; it cannot detect whether a caller
  derived those counts in a way that enables differencing attacks across
  repeated queries. Operators should monitor for abuse.
- Model artifact integrity depends on an external trusted manifest (not yet
  established).

---

## 11. Testing

```bash
# Full suite (API + ML pipeline)
python -m pytest tests/ -v

# API tests only
python -m pytest tests/test_api.py -v
```

The API test suite uses synthetic fixtures only — no real student records.