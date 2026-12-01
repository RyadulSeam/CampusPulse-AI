# API Privacy Governance

Repeated-query privacy governance for aggregate-only analytics.

## Overview

The aggregate-only API employs complementary suppression (L1) to withhold sensitive dimensions in cohorts with low record counts. However, L1 does not protect against repeated-query attacks (adversaries issuing overlapping queries to infer subgroups via differencing). This governance layer addresses this by:

1. **Approved Dimensions:** Only a fixed set of approved dimensions (e.g., `gender`, `academic_level`) are permitted in aggregation queries.
2. **Query Normalization:** Normalizes queries to a canonical form, preventing evasion via reordering or cohort-size band-hopping.
3. **Budget Enforcement:** Enforces per-query and per-client budgets over a rolling time window.
4. **Fail-Closed Design:** Returns 503 if the governance state cannot be verified.

## Architecture (Phase B Remediation)

### Backend Selection

The governance backend is selected at startup based on environment configuration:

**Production (`CAMPUSPULSE_ENV=production`):**
- Redis backend is **mandatory**. `CAMPUSPULSE_REDIS_URL` must be set.
- Application **fails to start** if Redis is unavailable or URL is missing.
- **No in-memory fallback** is permitted under any circumstance.

**Development / Testing (default):**
- In-memory backend by default (single-process only).
- Redis backend enabled by setting `CAMPUSPULSE_GOVERNANCE_BACKEND=redis` and `CAMPUSPULSE_REDIS_URL`.

### Redis Backend (Production)

`RedisGovernanceState` provides cross-process, persistent governance:

- **Atomic Reservation:** All budget checks and state updates are performed in a single Lua script execution, preventing race conditions across concurrent API workers.
- **Persistent State:** Governance state survives process restarts and is shared across all API workers.
- **Bounded Memory:** State is bounded by:
  - Rolling window TTL on all keys (automatic expiration).
  - Per-client fingerprint limit (`MAX_FINGERPRINTS_PER_CLIENT = 1000`) prevents unbounded key creation attacks.
- **Fail-Closed:** If Redis becomes unavailable at runtime, all governance checks fail with 503 (no silent fallback).

**Redis Key Model:**
- `gov:fp:{client_id}` — SET of unique query-key fingerprints for the client (bounded count, TTL = window).
- `gov:q:{client_id}:{query_key}` — ZSET of timestamps for each query key (TTL = window).
- `gov:fp_all` — Global SET of all seen query keys for equivalent-query detection.

### In-Memory Backend (Development Only)

`InMemoryGovernanceState` provides thread-safe, process-local governance:

- Suitable for single-process development and testing.
- **Not suitable for production** (no cross-process coordination, state lost on restart).
- Bounded by rolling window eviction.

## Implementation Details

- `GovernanceState`: Abstract interface for governance backends.
- `InMemoryGovernanceState`: Thread-safe, in-memory implementation (development only).
- `RedisGovernanceState`: Redis-backed implementation with atomic Lua scripts (production).
- `_build_governance_state()`: Environment-aware backend factory.
- `_normalize_query`: Canonicalizes queries.
- `_enforce_query_governance`: Intercepts queries, checking against budgets before allowing them.
- `CAMPUSPULSE_GOVERNANCE_BUDGET`: Configurable total budget per window (default: 3).
- `CAMPUSPULSE_GOVERNANCE_WINDOW`: Rolling window duration in seconds (default: 3600).

## Configuration

### Environment Variables

```bash
# Environment mode (default: development)
CAMPUSPULSE_ENV=production  # Enforces Redis-only governance

# Redis connection (required in production)
CAMPUSPULSE_REDIS_URL=redis://localhost:6379/0

# Backend selection (default: auto)
CAMPUSPULSE_GOVERNANCE_BACKEND=auto  # auto | redis

# Budget and window
CAMPUSPULSE_GOVERNANCE_BUDGET=3           # Max queries per window
CAMPUSPULSE_GOVERNANCE_WINDOW=3600        # Window in seconds
```

### Production Deployment Requirements

1. **Redis Instance:** Provision a Redis instance with persistence enabled (AOF or RDB).
2. **Environment Variable:** Set `CAMPUSPULSE_ENV=production` and `CAMPUSPULSE_REDIS_URL`.
3. **Persistence:** Configure Redis persistence to survive restarts:
   - AOF (Append-Only File) for maximum durability.
   - RDB (Redis Database) for point-in-time snapshots.
4. **Monitoring:** Monitor Redis availability and memory usage.
5. **Backup:** Implement Redis backup procedures for governance state.

## Governance Budget

If a client exceeds their query budget, they receive a 429 Too Many Requests response.

The budget is enforced atomically across all API workers via shared Redis state, preventing adversaries from exploiting race conditions or process restarts to bypass limits.

## Testing

### Unit Tests

Run the full test suite:
```bash
pytest tests/
```

### Redis Integration Tests

Cross-process integration tests verify atomicity and persistence:
```bash
# Requires Redis running at localhost:6379
pytest tests/test_redis_governance.py -v
```

Tests include:
- Budget enforcement across concurrent processes.
- Rolling window expiration.
- Fingerprint limits.
- Runtime failure handling (fail-closed behavior).

## Security Considerations

- **No Silent Fallback:** Production never falls back to in-memory state.
- **Atomic Operations:** Lua scripts prevent race conditions.
- **Bounded State:** Fingerprint limits prevent unbounded key growth attacks.
- **Fail-Closed:** All failures result in request rejection (503), never acceptance.
- **Persistence:** Redis persistence ensures budget state survives restarts.
