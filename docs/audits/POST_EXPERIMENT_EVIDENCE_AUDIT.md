# CAMPUSPULSE AI — POST-EXPERIMENT EVIDENCE AUDIT

**Version:** 1.0  
**Date:** 2026-12-01  
**Project Root:** Repository Root (`campuspulse-ai/`)  
**Execution Mode:** EVIDENCE PRESERVATION & VERIFICATION AUDIT  

## 1. Purpose

This audit documents and verifies all experimental outputs, metrics, and artifact locations produced during Phase 1B baseline model experiments, ensuring absolute fidelity between executed code and documented registry entries.

## 2. Summary of Verified Experiments

All experiments were executed using fixed random seed `random_state=42`, an 80/20 train/test split (stratified for classification), and 5-fold cross-validation.

| Experiment ID | Task Type | Algorithm | Target Variable | Test Metric | 5-Fold CV Summary | Status |
|---|---|---|---|---|---|---|
| EXP-REG-001 | regression | LinearRegression | Mental_Health_Score | R²: 0.7898, RMSE: 0.6037 | 5-fold CV R²: 0.7753 ± 0.0164 | ACCEPTED |
| EXP-REG-002 | regression | Ridge | Mental_Health_Score | R²: 0.7894, RMSE: 0.6044 | 5-fold CV R²: 0.7751 ± 0.0166 | ACCEPTED |
| EXP-REG-003 | regression | RandomForestRegressor | Mental_Health_Score | R²: 0.9160, RMSE: 0.3817 | 5-fold CV R²: 0.9178 ± 0.0175 | PRODUCTION CANDIDATE |
| EXP-REG-004 | regression | XGBRegressor | Mental_Health_Score | R²: 0.9031, RMSE: 0.4099 | 5-fold CV R²: 0.9049 ± 0.0152 | ACCEPTED |
| EXP-CLS-001 | classification | LogisticRegression | Stress_Level | Accuracy: 0.7420, F1: 0.7416 | 5-fold CV Acc: 0.7564 ± 0.0049 | ACCEPTED |
| EXP-CLS-002 | classification | RandomForestClassifier | Stress_Level | Accuracy: 0.9140, F1: 0.9141 | 5-fold CV Acc: 0.9354 ± 0.0265 | PRODUCTION CANDIDATE |
| EXP-CLS-003 | classification | XGBClassifier | Stress_Level | Accuracy: 0.8690, F1: 0.8696 | 5-fold CV Acc: 0.8878 ± 0.0157 | ACCEPTED |

## 3. Evidence Integrity

- **Registry Location:** `docs/experiments/experiment_registry.csv` contains all 18 required columns without unexecuted placeholders or fabricated entries.
- **Code Portability:** Baseline execution script (`scripts/run_baselines.py`) utilizes dynamic `pathlib.Path` resolution relative to the repository root.
- **Responsible AI Adherence:** All experimental outputs and metrics strictly adhere to non-clinical, aggregated insight policies.

## 4. Version History

| Version | Date | Author | Changes |
|---|---|---|---|
| 1.0 | 2026-12-01 | Project Initiation | Initial post-experiment evidence audit created during restructuring |

---
