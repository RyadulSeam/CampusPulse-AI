# CampusPulse AI — Responsible AI Policy

**Version:** 1.0  
**Date:** 2026-12-01  
**Project:** CampusPulse AI - Stage 5 Explainability & Responsible AI  
**Framework:** CampusPulse Responsible AI Framework v1.0

---

## Executive Summary

This policy governs the responsible development, deployment, and use of CampusPulse AI's predictive models. It establishes safeguards to protect student privacy, prevent harm, and ensure the models are used only for their intended aggregate, research-oriented purpose.

---

## Scope

This policy applies to all personnel, researchers, developers, and operators working with CampusPulse AI models, data, and APIs.

**Covered models:**
- CampusPulse-MH-Regression-v1 (ExtraTreesRegressor — Mental Health Score)
- CampusPulse-Stress-Classification-v1 (ExtraTreesClassifier — High Stress Risk, binary: High/Very High vs Low/Medium)

**Covered artifacts:**
- Trained model artifacts
- Preprocessing pipelines
- SHAP explainability module (`src/campuspulse/ml/explainability.py`)
- Experiment tracking scripts
- Aggregate analytics APIs

---

## Core Principles

### 1. Aggregate-Only Design
All outputs must be aggregate-level statistics. No individual student predictions, SHAP values, or records shall be exposed through any interface.

### 2. No Harm to Individuals
The models must not be used to screen, diagnose, rate, rank, or make institutional decisions about individual students.

### 3. Transparency
Model architecture, limitations, fairness metrics, and SHAP explainability results must be documented and accessible.

### 4. Privacy by Design
Data minimization, k-anonymity (≥ 5), and complementary suppression protect against re-identification and differencing attacks.

### 5. Accountability
All model changes, retraining events, and governance actions are logged and auditable.

---

## Prohibited Uses (Non-Negotiable)

The following uses are strictly prohibited and will not be enabled under any circumstances:

1. **No clinical diagnosis claims** — The model is not a medical device and cannot diagnose mental health conditions.
2. **No individual student screening** — No per-student risk scoring or flagging.
3. **No institutional decisions about individuals** — Admissions, disciplinary, or support decisions about individual students must not be based on model outputs.
4. **No unsupported causal claims** — Findings are associative, not causal. No language implying causation from observational data.
5. **No individual record exposure** — No access to individual student records through the API.
6. **No student ranking/rating** — Students must not be ranked or rated based on model predictions.
7. **No medical effectiveness claims** — The model does not treat, prevent, or mitigate any medical condition.

---

## Stage 5: Explainability & Responsible AI Requirements

### SHAP Explainability

| Requirement | Implementation | Status |
|-------------|---------------|--------|
| TreeExplainer with interventional perturbation | `shap.TreeExplainer(feature_perturbation="interventional")` | Implemented |
| Global feature importance via mean absolute SHAP | `compute_global_importance()` | Implemented |
| Pairwise SHAP feature interactions | `compute_feature_interactions()` | Explicitly disabled (returns `{}` under interventional `TreeExplainer`) |
| Deterministic random seed | `random_state=42` throughout | Implemented |
| Aggregate-only output | No individual SHAP values exposed | Implemented |
| 20 background samples | `_prepare_background_data(n_samples=20)` | Implemented |
| 200 explanation samples | `generate_explanation_report()` | Implemented |
| Feature name handling | `get_feature_names_out()` with fallback | Implemented |

### Fairness Assessment

| Requirement | Implementation | Status |
|-------------|---------------|--------|
| Demographic groups: gender, academic_level, country | `compute_demographic_fairness()` | Implemented |
| Minimum cohort suppression n ≥ 5 | Group size < 5 suppressed | Implemented |
| Complementary suppression (L1) | Documented in FAIRNESS_ASSESSMENT.md | Implemented |
| Regression metrics per group (R², RMSE, MAE) | `get_regression_metrics()` | Implemented |
| Classification metrics per group (Accuracy, F1) | `get_classification_metrics()` | Implemented |
| **Classification target leakage prevention** | Stress_Level excluded from classifier features; target binarized via stress_mapping ≥ 2 | **Implemented (Stage 8 fix)** |

### Artifact Integrity

| Requirement | Implementation | Status |
|-------------|---------------|--------|
| SHA-256 artifact manifest | `models/artifact_manifest.json` | Implemented |
| Signature verification | Documented in audit trail | Implemented |

---

## Governance Controls

### Production Authentication
- API key authentication required in production
- Fail-closed: `_validate_production_auth()` rejects all requests when production mode is active without valid credentials
- No in-memory fallback for governance in production

### Rate Limiting
- Distributed Redis rate limiting across workers
- Per-client and per-query budgets
- Cohort-size banding applied to all queries
- Equivalent-query detection prevents differencing attacks

### Query Governance
- Lua script with atomic budget checks in Redis
- Respects caller's `now` parameter
- Budget enforcement per client per query

---

## Data Handling

### Data Minimization
- Only 14 features + 2 targets collected
- No clinical history, socioeconomic status, or other sensitive predictors
- No individual-level data exposed

### Data Quality Limitations
- Self-reported metrics subject to response bias
- Cross-sectional snapshot design
- Limited geographic coverage
- Synthetic/anonymized training data

---

## Monitoring & Review

### Ongoing Obligations
1. Re-evaluate fairness after any model retraining
2. Monitor error rates across demographic groups as new data arrives
3. Document observed disparities and mitigation actions
4. Maintain suppression policy strictly — no exceptions
5. Validate model against additional data sources before production deployment

### Review Cadence
- Fairness metrics reviewed quarterly
- Model limitations reassessed after each retraining cycle
- Artifact integrity verified on each deployment

---

## Incident Response

### Prohibited-Use Detection
- Aggregate-only contract enforced in code — individual predictions technically impossible via API
- Suppression prevents small-group exposure
- Audit logs track all query patterns

### Violations
- Any suspected prohibited use must be reported immediately
- Access to the API may be suspended pending investigation
- Retraining or deployment may be halted if policy violations are confirmed

---

## Compliance

This policy aligns with:
- CampusPulse Responsible AI Framework v1.0
- GDPR-inspired data minimization principles
- Aggregate-only design (k-anonymity ≥ 5)
- Complementary suppression (L1 differencing protection)
- Repeated-query governance (L3 budget + banding)
- Strict validation (L2 - StrictInt, bool rejection)
- Artifact integrity (L3 - SHA-256 + signature verification)

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-12-01 | Initial Responsible AI Policy incorporating Stage 5 findings |

---

*This policy complies with the CampusPulse Responsible AI Framework and is intended for research/educational use only.*