# CampusPulse AI v1.0.0 — Release Checklist

**Date:** 2026-12-06\
**Repository:** `https://github.com/RyadulSeam/CampusPulse-AI`\
**Branch / Verified HEAD:** `main` @ `a9f2f46779932cc70a1f7d1c09ed64f7559f5a2d` (pushed; CI verified)\
**Final Status:** **G15 PASS; G16 PASS; Overall Release Readiness: PASS WITH LIMITATIONS.** GitHub Release `v1.0.0` is published and both model artifacts have been provisioned and checksum-verified. **Render and Streamlit cloud deployment: NOT YET COMPLETED** (planned post-release activity).\

---

## 1. Final Acceptance Gate Matrix (G1–G19)

| Gate | Acceptance Condition | Status | Evidence / Reference |
|---|---|---|---|
| **G1** | Repository baseline and Git state verified | **PASS** | `main` @ `71eeede9...`, `origin/main` match, `git diff --check` exit `0`, staged deliverables verified. (`reports/STAGE_8_VERIFIED_BASELINE_AUDIT_REPORT.md`) |
| **G2** | Documentation neutrality independently verified | **PASS** | `0` AI-tool/provider matches across all published/workspace files including `DOCUMENTATION_NEUTRALIZATION_REPORT.md`. |
| **G3** | Classifier target leakage eliminated and tested | **PASS** | `Stress_Level` excluded from classifier (`11` features); `test_pipeline_leakage_prevention` strengthened. (`reports/CLASSIFICATION_RETRAINING_REPORT.md`) |
| **G4** | Model evaluation methodology independently verified | **PASS WITH LIMITATIONS** | Stratified (`Acc=0.9830`, `AUC=0.9986`) & 5-fold `StratifiedGroupKFold` (`Acc=0.9784 ± 0.0030`, `0` label conflicts); raw `1–10` scale verified (`RMSE=0.3124`); conflicting provenance documented. |
| **G5** | Model artifact integrity verified | **PASS** | `.venv` synced (`cryptography 51.0.0`); checksums match `models/artifact_manifest.json`; persistent RSA-3072 keypair established (private key stored outside repo at `~/.campuspulse/keys/`, `models/artifact_manifest_public.pem` + `models/artifact_manifest.json.sig` generated & verified); `/model-info` & Page 4 `"verified"`. (`reports/MODEL_ARTIFACT_VERIFICATION_REPORT.md`) |
| **G6** | Fresh-clone artifact provisioning works | **PASS WITH LIMITATIONS** | `scripts/provision_artifacts.py` (`4/4` tests) & fresh-clone E2E loopback HTTP verified; cross-version `joblib` SHA-256 differs (`99fe5f06` vs `31f6a9be`). (`reports/MODEL_ARTIFACT_DELIVERY_AUDIT_REPORT.md`) |
| **G7** | API authentication and security checks pass | **PASS** | Permitted routes only (`/`, `/health`, `/model-info`, `/aggregate/stats`; `/predict/*` `404`), `_auth_enabled` fix, fail-closed prod guards verified. (`reports/SECURITY_ACCEPTANCE_REPORT.md`) |
| **G8** | Privacy and cohort suppression tests pass | **PASS** | `MIN_COHORT_SIZE=5`, complementary suppression, and RAI prohibitions enforced across API, `explainability.py`, and dashboard. |
| **G9** | Dashboard validation passes | **PASS WITH LIMITATIONS** | Page 4 loads verified artifacts only (fails closed without silent training; canonical `0.983` accuracy); `66/66` pass `tests/test_dashboard.py`; screenshots predate Stage 8 (`12/2/2026`). |
| **G10** | SHAP pipeline integrity verified | **PASS WITH LIMITATIONS** | `TreeExplainer` (`interventional`, 20 training background samples, `random_state=42`) fixed; `compute_feature_interactions()` explicitly disabled (`{}`). |
| **G11** | Complete notebook execution passes | **PASS** | `CampusPulse_Complete_ML_Walkthrough.ipynb` == `_executed.ipynb` (`37` cells, `18` code cells, `0` errors, SHA-256 `2a2977fa...`). (`reports/NOTEBOOK_ACCEPTANCE_REPORT.md`) |
| **G12** | Full test suite passes, with skips explained (local pre-CI run) | **PASS WITH LIMITATIONS** | Post-all-edits `.venv` pytest: `205 passed, 12 skipped, 0 failures` (`334.05s`); all `12` skips are real Redis tests (`localhost:6379` unavailable locally). **This is the earlier local test run before G15 CI verification.** (`reports/FINAL_TEST_AND_BUILD_VERIFICATION_REPORT.md`) |
| **G13** | Dependency and security audits completed | **PASS WITH LIMITATIONS** | `bandit` (`0` High/Medium; `2` Low `B404`/`B603` on static `run_model_validation.py`); `pip-audit` on synced `.venv` found `0` CVEs (`pip 26.3`, `cryptography 51.0.0`). |
| **G14** | Packaging and clean installation pass | **PASS** | Wheel (`d599537f...`, `11,979` B) & sdist (`8dfb8c0c...`, `42,048` B) verified; `clean_venv` `pip check` clean & live `uvicorn` `/health` + `/model-info` OK. |
| **G15** | CI configuration verified against current code | **PASS** | GitHub Actions run `47557440610` on commit `a9f2f46`: Python `3.13.18`, real Redis, `221 passed, 3 deselected, 0 skipped` in `100.97s`; 2 deprecation warnings. [CI run](https://github.com/RyadulSeam/CampusPulse-AI/actions/runs/47557440610). |
| **G16** | Deployment artifact provisioning is documented and viable | **PASS** | Published GitHub Release `v1.0.0`; both `.joblib` assets downloaded using `scripts/provision_artifacts.py --require-signature --public-key models/artifact_manifest_public.pem --force`; SHA-256 verified: regressor `35f047b9...c3ca7e56`, classifier `31f6a9be...ab500ec4`. [Release](https://github.com/RyadulSeam/CampusPulse-AI/releases/tag/v1.0.0). |
| **G17** | Deployment instructions match actual infrastructure | **PASS WITH LIMITATIONS** | `render.yaml`, `RENDER_DEPLOYMENT.md`, `STREAMLIT_DEPLOYMENT.md`, `ROLLBACK_RECOVERY_PROCEDURE.md`, `POST_RELEASE_MONITORING_PLAN.md` aligned; observability stack marked `PLANNED`. (`reports/DEPLOYMENT_READINESS_REPORT.md`) |
| **G18** | Release documentation and rollback procedure verified | **PASS** | `RELEASE_NOTES_v1.0.0.md`, safe `git revert` rollback (no force-push), `PLANNED` monitoring plan, known issues, maintenance schedule, and `git_manifest.json` verified. |
| **G19** | Final Git diff and workspace integrity verified | **PASS** | `git diff --check` exit `0`, no secrets tracked, unrelated/temp files preserved, no unauthorized Git/deployment actions performed. **Note: `RELEASE_CHECKLIST.md` was reconciled after GitHub Release `v1.0.0` publication to reflect G15/G16 evidence.** |

---

## 2. Verified Artifact Checksums (SHA-256)

| Artifact | Path | Size (bytes) | SHA-256 |
|---|---|---|---|
| Wheel | `dist/campuspulse_ai-1.0.0-py3-none-any.whl` | 11,979 | `d599537f973f97e91fe1f8a48cfdca904062f2c13c11d89d7c7fd1ba594bd21b` |
| SDIST | `dist/campuspulse_ai-1.0.0.tar.gz` | 42,048 | `8dfb8c0ce2d39fce709b9cbc29e7f9c20b7123007527bca00408c2ff5fff7b11` |
| Regression Model | `models/extra_trees_regressor.joblib` | 97,421,866 | `35f047b9e1f131409f365de0447ef4a169732da34e9cae6fe8a343c8c3ca7e56` |
| Classification Model | `models/extra_trees_classifier.joblib` | 28,173,010 | `31f6a9beda68885bc3e3c8966465c5eafe9015a873631737b27f4d49ab500ec4` |
| Artifact Manifest | `models/artifact_manifest.json` | 240 | `c2fe439b69e1108acc627be7111e244edc1e862279f8829e536b9811ff63475b` |
| Manifest Signature | `models/artifact_manifest.json.sig` | 384 | Generated & verified (RSA-PSS SHA-256) |
| Manifest Public Key | `models/artifact_manifest_public.pem` | 625 | RSA-3072 SPKI PEM public key (non-secret) |
| Dataset CSV | `data/raw/Student Social Media And Mental Health Impact.csv` | 398,996 | `32b542a497c39389735710fb4e2f43bdf444af5d9bacde6289801d201b6bebd3` |
| Source Notebook | `notebooks/CampusPulse_Complete_ML_Walkthrough.ipynb` | — | `2a2977fa158a2e491bc78e92cecd465af55cde20a5895e5874607d7e716bcc96` |
| Executed Notebook | `notebooks/CampusPulse_Complete_ML_Walkthrough_executed.ipynb` | — | `2a2977fa158a2e491bc78e92cecd465af55cde20a5895e5874607d7e716bcc96` |

---

## 3. Remaining Deployment and Post-Release Actions
1. Configure and deploy the API/service using `docs/deployment/RENDER_DEPLOYMENT.md`.
2. Deploy the Streamlit dashboard using `docs/deployment/STREAMLIT_DEPLOYMENT.md`.
3. Complete the documented post-release health checks and monitoring setup. Observability infrastructure remains planned until actually configured.
4. Keep the published release artifacts and their signed manifest intact; do not regenerate signing keys as part of routine deployment.
