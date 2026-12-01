# CampusPulse AI — API Privacy Governance

Responsible AI and privacy governance for the aggregate-only analytics API.

## Governing principle

CampusPulse AI provides **aggregate, research-grade insights only**. It does **not**:

- expose individual student predictions, mental health scores, or stress classifications;
- rank, screen, or diagnose individual students;
- return row-level or per-student records;
- emit per-record lists of individual predictions.

See `docs/governance/RESPONSIBLE_AI.md` for the authoritative governance rules.

## Aggregate-only contract

Every response is aggregated across a cohort. The API exposes only:

- `/aggregate/stats` — aggregated distributions and means for caller-supplied cohort counts.
- `/health`, `/model-info` — service metadata (no student data).

Prohibued prediction routes (`/predict/regression`, `/predict/classification`, `/predict/batch`) return `404` and are absent from OpenAPI. `AggregateFeatures` uses `extra="forbid"`, so identifiers such as `student_id` or `name` are rejected at the schema level and never echoed.

## Layer 1 — Complementary suppression

Low-count subgroups are withheld to prevent single-response reconstruction:

- `cohort_size < MIN_COHORT_SIZE` (5) → full suppression of all subgroup distributions.
- Any category count `< 5` → complementary suppression: that dimension's `counts` and `percentages` are `null`, `suppressed: true`. This prevents recovering a suppressed subgroup as `cohort_size - sum(exposed_counts)`.
- Suppressed groups return `{"counts": null, "percentages": null, "suppressed": true}`.

## Layer 2 — Query validation hardening

`AggregateFeatures` validation rejects:
- Non-integer / bool / float `cohort_size` (`StrictInt`).
- Negative counts and bool counts.
- Non-finite totals (NaN / Infinity) via raw-JSON rejection.
- Unexpected fields (`extra="forbid"`).

## Layer 3 — Repeated-query governance

Complementary suppression does not protect against an adversary issuing many overlapping queries to infer suppressed subgroups via differencing. The governance layer (`docs/API_SECURITY_ARCHITECTURE.md`, §4) adds:

- An allowlist of approved aggregation dimensions only.
- Canonical query normalization (sorted dimensions/categories, cohort-size banding) to defeat reordering and band-hopping evasion.
- Per-query and per-client budgets over a rolling time window.
- Atomic, fail-closed enforcement: state unavailable → `503`; budget exhausted → `429`.
- Production mandates Redis-backed, cross-process state; no in-memory fallback in production.

## Data handling

- **Synthetic fixtures only:** all tests use synthetic, generated cohort data. No real student-level records are used or emitted.
- **No credentials:** no API keys, secrets, or PII appear in logs, tests, or reports.
- **No individual screening/diagnosis/ranking:** the service is explicitly prohibited from these uses.

## Testing

Run the full suite (synthetic fixtures; Redis integration tests run against the CI redis service):

```bash
pytest tests/
```

Cross-process Redis integration tests (`tests/test_redis_governance.py`, `tests/test_redis_rate_limit.py`) verify atomic budget enforcement, rolling-window expiration, fingerprint limits, and fail-closed behavior against real Redis.

## Related documents

- `docs/API_SECURITY_ARCHITECTURE.md` — security controls including governance and rate limiting.
- `docs/API_DEPLOYMENT_SECURITY.md` — production deployment checklist.
- `reports/API_SECURITY_REMEDIATION_REPORT.md` — Phase D remediation evidence and acceptance decision.
- `docs/governance/RESPONSIBLE_AI.md` — authoritative governance rules.
