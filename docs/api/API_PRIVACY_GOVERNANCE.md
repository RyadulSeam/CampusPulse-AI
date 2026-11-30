# API Privacy Governance

Repeated-query privacy governance for aggregate-only analytics.

## Overview

The aggregate-only API employs complementary suppression (L1) to withhold sensitive dimensions in cohorts with low record counts. However, L1 does not protect against repeated-query attacks (adversaries issuing overlapping queries to infer subgroups via differencing). This governance layer addresses this by:

1. **Approved Dimensions:** Only a fixed set of approved dimensions (e.g., `gender`, `academic_level`) are permitted in aggregation queries.
2. **Query Normalization:** Normalizes queries to a canonical form, preventing evasion via reordering or cohort-size band-hopping.
3. **Budget Enforcement:** Enforces per-query and per-client budgets over a rolling time window.
4. **Fail-Closed Design:** Returns 503 if the governance state cannot be verified.

## Implementation Details

- `InMemoryGovernanceState`: Thread-safe, in-memory implementation of the `GovernanceState` interface.
- `_normalize_query`: Canonicalizes queries.
- `_enforce_query_governance`: Intercepts queries, checking against budgets before allowing them.
- `CAMPUSPULSE_GOVERNANCE_QUERY_BUDGET`: Configurable total budget per window.
- `CAMPUSPULSE_GOVERNANCE_WINDOW_SECONDS`: Rolling window duration.

## Governance Budget

If a client exceeds their query budget, they receive a 429 Too Many Requests response.
