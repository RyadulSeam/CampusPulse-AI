# CampusPulse AI — Model Card

**Version:** 1.0  
**Date:** 2026-12-01  
**Project:** CampusPulse AI - Stage 5 Explainability & Responsible AI  
**Authors:** CampusPulse AI Team

---

## Model Overview

### Model Name
- **Regression Model:** ExtraTreesRegressor (CampusPulse-MH-Regression-v1)
- **Classification Model:** ExtraTreesClassifier (CampusPulse-Stress-Classification-v1)

### Model Type
- **Regression:** Ensemble tree-based regressor for predicting Mental Health Score (continuous)
- **Classification:** Ensemble tree-based classifier for predicting High Stress Risk (binary: High/Very High vs Low/Medium)

### Training Date
- **Phase 4.5 Experiments:** 2026-11-15 to 2026-11-30
- **Stage 5 Explainability Integration:** 2026-12-01

### Intended Use
**Aggregate-only analytics for educational research:**
- Population-level correlation analysis between social media usage and mental health indicators
- Feature importance identification for digital wellbeing research
- Demographic subgroup fairness assessment at aggregate level
- Exploratory model behavior understanding through SHAP explainability

### Prohibited Uses
See [RESPONSIBLE_AI_POLICY.md](RESPONSIBLE_AI_POLICY.md) for complete prohibitions. Key restrictions:
- ❌ Individual student screening, diagnosis, or risk assessment
- ❌ Clinical decision support or medical diagnosis
- ❌ Institutional decisions about individual students
- ❌ Student ranking or rating based on predictions
- ❌ Causal claims from observational data
- ❌ Individual record exposure

---

## Model Details

### Architecture
- **Algorithm:** ExtraTrees (Extremely Randomized Trees)
- **Ensemble Size:** 200 estimators
- **Max Depth:** None (unlimited)
- **Min Samples Split:** 2
- **Min Samples Leaf:** 1 (regression), default (classification)
- **Class Weight:** Balanced (classification only)
- **Random State:** 42 (deterministic)

### Preprocessing Pipeline
```
ColumnTransformer:
  ├── Numeric Features: StandardScaler
  └── Categorical Features: OneHotEncoder(handle_unknown='ignore', sparse_output=False)

Pipeline:
  ├── Preprocessor (ColumnTransformer)
  └── Model (ExtraTreesRegressor/Classifier)
```

### Features Used

**Numeric Features (StandardScaler):**
- `Age`
- `Avg_Daily_Usage_Hours`
- `Daily_Unlocks`
- `Study_Hours`
- `Physical_Activity_Hours`
- `Sleep_Hours_Per_Night`

**Categorical Features (OneHotEncoder):**
- `Gender`
- `Country`
- `Academic_Level`
- `Most_Used_Platform`
- `Purpose_Of_Use`

**Note on `Stress_Level`:** `Stress_Level` may be included as a categorical predictor for regression (`Mental_Health_Score`), and is **strictly excluded** from classification features to prevent target leakage. The classification target is binary High Stress Risk (`High` / `Very High` = `1`, `Low` / `Medium` = `0`; ordinal `>= 2`).

### Target Variables
- **Regression:** `Mental_Health_Score` (continuous on a raw `1–10` scale — **not** `0–100`; observed dataset range `3.6–9.4`, mean `6.2310`, std `1.2787`)
- **Classification:** High Stress Risk (binary: `High`/`Very High` = `1`, `Low`/`Medium` = `0`; derived from `Stress_Level` ordinal mapping `>= 2`)

---

## Performance Metrics (Held-Out 80/20 Split, `random_state=42`)

*Scale note: Regression RMSE and MAE below are reported in raw `1–10` `Mental_Health_Score` units.*

### Regression Model (`Mental_Health_Score`)
| Metric | Value (Notebook w/ `Stress_Level`) | Value (Saved Artifact `EXP-REG-008`, 11 features) |
|--------|------------------------------------|--------------------------------------------------|
| R² | **0.9455** | **0.9437** (5-fold CV R² `0.9259`) |
| RMSE (`1–10` units) | **0.3074** | **0.3124** |
| MAE (`1–10` units) | **0.2182** | **0.2208** |

### Classification Model (Binary High Stress Risk — Post-Leakage Remediation)
| Metric | Held-Out Test (`n = 1,000`) | 5-Fold Stratified CV (Train Only) | 5-Fold Duplicate-Aware `StratifiedGroupKFold` |
|--------|-----------------------------|-----------------------------------|---------------------------------------------|
| Accuracy | **0.9830** | **0.9668 ± 0.0088** | **0.9784 ± 0.0030** |
| Precision (Weighted / Macro) | **0.9830 / 0.9837** | — | — |
| Recall (Weighted / Macro) | **0.9830 / 0.9805** | — | — |
| F1 (Weighted / Macro) | **0.9830 / 0.9820** | **0.9668 ± 0.0088** (weighted) | **0.9784 ± 0.0030 / 0.9772 ± 0.0032** |
| ROC-AUC | **0.9986** | — | **0.9969 ± 0.0003** |

*Note: Post-remediation metrics from `scripts/retrain_classifier.py` and `notebooks/CampusPulse_Complete_ML_Walkthrough_executed.ipynb` with `Stress_Level` strictly excluded from classifier inputs. Duplicate audit on the 5,000-row dataset found 2 extra full-row duplicates, 7 extra 11-feature duplicates (4,993 unique feature profiles), **0 conflicting ordinal or binary labels**, and `1/1000` held-out test feature overlap (`0.1%`). Per-fold `StratifiedGroupKFold` accuracies (`0` group overlap) are `[0.978, 0.984, 0.978, 0.977, 0.975]`.*

---

## SHAP Explainability Methodology

### Implementation Details
- **Explainer:** SHAP TreeExplainer with `feature_perturbation="interventional"`
- **Background Dataset:** 20 preprocessed training samples (`require_training_data=True` in pipeline usage)
- **Explanation Samples:** 200 random samples
- **Random Seed:** 42 (deterministic)
- **Feature Names:** Original names preserved; OneHot-encoded columns mapped back

### Global Feature Importance
Computed as mean absolute SHAP values across explanation samples:
```
importance[feature] = mean(|SHAP_values[feature]|)
```

### Feature Interaction Analysis
Pairwise SHAP interaction computation (`compute_feature_interactions()`) is **explicitly disabled** (`feature_interactions_supported = False`) when using `TreeExplainer(..., feature_perturbation="interventional")`, because SHAP's interventional explainer does not support `shap_interaction_values` and `tree_path_dependent` across 200 unlimited-depth trees is computationally intractable. The method safely returns `{}` without calling `shap_interaction_values`.

### Output Format
All SHAP analysis produces **aggregate-only** results:
- No individual student SHAP values exposed
- No row-level explanations provided
- Population-level feature importance rankings
- Demographic group comparison at cohort level only

---

## Data Provenance

### Source Dataset
- **Name:** Student Social Media And Mental Health Impact
- **Format:** CSV (`data/raw/Student Social Media And Mental Health Impact.csv`)
- **Records:** 5,000 anonymized/synthetic student survey records
- **Schema:** 13 columns (11 input features + 2 target columns: `Stress_Level`, `Mental_Health_Score`)
- **Scope & Rights:** Educational/research use only; no external redistribution warranty is claimed beyond project tracking.

### Data Limitations
See [MODEL_LIMITATIONS.md](MODEL_LIMITATIONS.md) for complete analysis:
- Self-reported metrics subject to bias
- Cross-sectional snapshot design
- Limited geographic representation
- Synthetic/anonymized data may not reflect real populations

---

## Fairness Assessment

### Demographic Groups Evaluated
1. **Gender:** Male, Female, Other/Non-binary
2. **Academic Level:** Undergraduate, Graduate, High School, Other
3. **Country:** US, UK, Canada, Australia, India, Other

### Suppression Policy
- Minimum cohort size: **n = 5** (per Responsible AI Framework)
- Groups < 5: Suppressed with explicit notation
- Complementary suppression applied across dimensions

### Metrics Reported
- **Regression:** R², RMSE, MAE per group
- **Classification:** Accuracy, F1-weighted, F1-macro, Confusion Matrix per group

See [FAIRNESS_ASSESSMENT.md](FAIRNESS_ASSESSMENT.md) for detailed results.

---

## Model Limitations

### Technical Limitations
- Multicollinearity among usage features
- ExtraTrees tendency toward overfitting on noisy features
- No temporal modeling capability
- Limited to features available in training data

### Deployment Limitations
- Aggregate-only contract enforced
- No individual prediction API
- Requires Redis for governance in production
- Fail-closed authentication required in production

See [MODEL_LIMITATIONS.md](MODEL_LIMITATIONS.md) for complete analysis.

---

## Responsible AI Compliance

### Framework Alignment
- ✅ CampusPulse Responsible AI Framework v1.0
- ✅ GDPR-inspired data minimization
- ✅ Aggregate-only design (k-anonymity ≥ 5)
- ✅ Complementary suppression (L1 differencing protection)
- ✅ Repeated-query governance (L3 budget + banding)
- ✅ Strict validation (L2 - StrictInt, bool rejection)
- ✅ Artifact integrity (L3 - SHA-256 + signature verification)

### Governance Controls
- Production auth fail-closed
- Rate limiting (distributed Redis)
- Query budget enforcement
- Equivalent-query detection
- Cohort-size banding

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-12-01 | Initial model card with Stage 5 SHAP explainability |

---

## Contact
For questions about this model card, contact the CampusPulse AI team.

---

*This model card complies with the CampusPulse Responsible AI Framework and is intended for research/educational use only.*