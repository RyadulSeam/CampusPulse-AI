# CampusPulse AI v1.0.0 — Release Notes (Draft)

> **Status:** Release Candidate — Pending CI Confirmation and Release Asset Provisioning

## Overview
CampusPulse AI v1.0.0 is an **unpublished release candidate** for an aggregate-only Student Digital Wellbeing Intelligence Platform. It combines:
- Exploratory and predictive machine learning pipelines
- SHAP global explainability
- Hardened FastAPI aggregate analytics service
- 4-page Streamlit dashboard

All components enforce **strict Responsible AI and cohort-privacy controls**. **Release is pending**:
- CI confirmation (G15)
- Release asset provisioning (G16)
- User authorization for commit, push, tag, and publication

## Highlights & Engineering Changes

### 1. Machine Learning & Leakage Remediation
- **Separated Task Pipelines:** Regression (`Mental_Health_Score` on raw `1–10` scale, `ExtraTreesRegressor`) and binary High Stress Risk classification (`Stress_Level` ordinal `>= 2 -> 1`, else `0`, `ExtraTreesClassifier`) use dedicated preprocessors (`StandardScaler` + `OneHotEncoder`), strictly fitted on training splits (`random_state=42`).
- **Target Leakage Elimination & Retraining:** `Stress_Level` and `Mental_Health_Score` are strictly excluded from classifier inputs (`11` features). Retrained classifier (`models/extra_trees_classifier.joblib`) achieved held-out test (`n = 1,000`) Accuracy `0.9830`, Precision (weighted) `0.9830`, Recall (weighted) `0.9830`, F1-weighted `0.9830`, F1-macro `0.9820`, ROC-AUC `0.9986` (`5`-fold stratified CV Accuracy `0.9668 ± 0.0088`; 5-fold duplicate-aware `StratifiedGroupKFold` Accuracy `0.9784 ± 0.0030`, ROC-AUC `0.9969 ± 0.0003`, `0` conflicting labels across `4,993` unique feature profiles).
- **Explainability & Fairness:** `SHAPExplainability` (`TreeExplainer`, `interventional`, 20 training background samples) resolves raw DataFrame column names for training background sampling, explicitly disables unsupported interventional `compute_feature_interactions()` (`{}` + methodology disclosure), and binarizes `y_true` consistently in `compute_demographic_fairness(data, pipeline=...)`.

### 2. Security, Privacy & API Governance
- **Aggregate-Only Enforcement:** Prohibited individual prediction endpoints (`/predict/regression`, `/predict/classification`, `/predict/batch`) remain permanently removed (HTTP 404).
- **Privacy Controls:** `MIN_COHORT_SIZE = 5` and complementary suppression enforced across `/aggregate/stats`, dashboard views, and demographic fairness reports.
- **Dashboard Page 4 Verified-Artifact Policy:** `dashboard/page4_explainability.py` verifies serialized `.joblib` models against `models/artifact_manifest.json` (plus RSA-PSS `.sig` verification against committed `models/artifact_manifest_public.pem`), lazily provisions missing binaries via `scripts/provision_artifacts.py` in Streamlit Cloud when enabled and signed manifest verification succeeds, and fails closed to an unavailable/mismatch state without silently retraining replacement models at runtime (leaving Pages 1–3 operational).
- **Fail-Closed Production Guards:** Fixed module-import ordering bug in `api/main.py` (`_get_api_keys` / `_auth_enabled` moved prior to `_validate_production_auth`) so `CAMPUSPULSE_ENV=production` cleanly fails closed without API keys or Redis (`RuntimeError`).
- **Hardened Controls:** Distributed Redis Lua rate limiting and repeated-query budget governance, trusted-proxy CIDR validation, 256 KiB request body guard, CORS disabled by default, security headers, SHA-256 verification, and mandatory production RSA-PSS manifest signature verification (`CAMPUSPULSE_ARTIFACT_MANIFEST_PUBLIC_KEY`).

### 3. Packaging, Artifact Delivery & Reproducibility
- Added `scripts/provision_artifacts.py`, `scripts/sign_artifact_manifest.py`, and `src/campuspulse/artifact_verification.py` for persistent out-of-repo RSA-3072 manifest signing (`models/artifact_manifest.json.sig` + `models/artifact_manifest_public.pem`), fresh-clone streaming artifact download (`--if-enabled` for Render API-only vs complete mode), SHA-256 + RSA-PSS signature verification, and atomic placement.
- Rebuilt `campuspulse_ai-1.0.0-py3-none-any.whl` and `campuspulse_ai-1.0.0.tar.gz` including `campuspulse.artifact_verification`, updated `explainability.py`, `cryptography>=42.0.0`, and `uvicorn>=0.24.0`.
- Verified clean isolated wheel installation, `pip check` clean, `pip-audit` `0` CVEs across `.venv`, and live FastAPI startup (`/health` and `/model-info` verified).
- Re-executed `notebooks/CampusPulse_Complete_ML_Walkthrough.ipynb` -> `notebooks/CampusPulse_Complete_ML_Walkthrough_executed.ipynb` (`18/18` chapters, `37` cells, `0` errors).

## Known Limitations
- **Local Redis Integration Tests:** 12 Redis integration tests (`test_redis_governance.py`, `test_redis_rate_limit.py`) were skipped in the local Windows sandbox where Redis is unavailable; CI (`.github/workflows/ci.yml`) provisions `redis:7-alpine` on Python `3.13` with `-c requirements.txt` and enforces zero skips (`223/223` current suite total).
- **Model Binaries Excluded from Git:** `models/*.joblib` are `.gitignore`d; fresh clones should run `python scripts/provision_artifacts.py` (once release assets are published) or retrain locally with matching pinned library versions and run `scripts/provision_artifact_manifest.py`.
- **Non-Clinical Research Scope:** Synthetic/anonymized cross-sectional survey dataset (`n = 5,000`); strictly for aggregate research insights, never clinical diagnosis or individual screening.
