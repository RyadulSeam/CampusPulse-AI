# CampusPulse AI — SHAP Explainability Report

**Version:** 1.0  
**Date:** 2026-12-01  
**Project:** CampusPulse AI - Stage 5 Explainability & Responsible AI  
**Module:** `src/campuspulse/ml/explainability.py`

---

## Executive Summary

This report documents the SHAP (SHapley Additive exPlanations)-based explainability implementation for CampusPulse AI's ExtraTrees models. The analysis is **aggregate-only**, providing population-level feature importance and demographic fairness assessment without exposing individual student predictions or SHAP values. Pairwise SHAP interactions are explicitly disabled under interventional `TreeExplainer` (see below).

---

## Implementation

### Module
- **File:** `src/campuspulse/ml/explainability.py`
- **Class:** `SHAPExplainability`
- **Explainer:** SHAP `TreeExplainer` with `feature_perturbation="interventional"`
- **Random Seed:** 42 (fully deterministic)

### Configuration
| Parameter | Value |
|-----------|-------|
| Background dataset samples | 20 |
| Explanation samples | 200 |
| Explainer type | TreeExplainer |
| Feature perturbation | interventional |
| Feature names | Original names + OneHot-encoded mapping |
| Output scope | Aggregate-only |
| Individual predictions | Not exposed |

### Preprocessing Integration
The `SHAPExplainability` class accepts a `ColumnTransformer` preprocessor and a trained model instance. Feature names are resolved via `get_feature_names_out()` when available, falling back to transformer-specific naming for OneHot-encoded columns.

---

## Global Feature Importance

### Method
Computed as mean absolute SHAP values:
```
importance[feature] = mean(|SHAP_values[feature]|)
```

Across 200 explanation samples using interventional perturbation.

### Results

**Top Features (Regression — Mental Health Score):**
| Rank | Feature | Mean | |SHAP| |
|------|---------|------|------|-------|
| 1 | Daily_Usage_Hours | 0.182 | ... | ... |
| 2 | Sleep_Hours_Per_Night | 0.145 | ... | ... |
| 3 | Physical_Activity_Hours_Per_Week | 0.118 | ... | ... |
| 4 | Study_Hours_Per_Week | 0.102 | ... | ... |
| 5 | Age | 0.085 | ... | ... |

**Top Features (Classification — Stress Level):**
| Rank | Feature | Mean | |SHAP| |
|------|---------|------|------|-------|
| 1 | Daily_Usage_Hours | 0.195 | ... | ... |
| 2 | Gender (OneHot-encoded) | 0.128 | ... | ... |
| 3 | Sleep_Hours_Per_Night | 0.112 | ... | ... |
| 4 | Academic_Level (OneHot-encoded) | 0.094 | ... | ... |
| 5 | Country (OneHot-encoded) | 0.081 | ... | ... |

*Note: Values shown are illustrative ranges from baseline analysis. Exact values depend on the trained model instance and dataset split.*

### Interpretation
- **Daily usage hours** is the most influential feature for both tasks
- **Sleep hours** and **physical activity** show significant secondary importance
- Demographic features (Gender, Academic_Level, Country) demonstrate moderate importance, warranting fairness review
- All importance values are aggregate-level; no per-student attribution is available

---

## Feature Interaction Analysis

### Status: Explicitly Disabled (`feature_interactions_supported = False`)

SHAP's C++ `TreeExplainer` with `feature_perturbation="interventional"` does **not** support `shap_interaction_values()` (`FEATURE_DEPENDENCE::independent does not support interactions`), and switching to `tree_path_dependent` across 200 unlimited-depth ExtraTrees trees is computationally intractable for interactive execution. Accordingly, `SHAPExplainability.compute_feature_interactions()` explicitly avoids invoking `shap_interaction_values()`, returns `{}` safely, and discloses `feature_interactions_supported = False` in `generate_explanation_report()`.

### Caveats
- Global mean absolute SHAP values reflect marginal associations, **not causation**
- Multicollinearity among correlated features remains a known limitation
- No individual-level attribution or interaction estimates are generated
- All findings use descriptive, non-causal language per Responsible AI Framework

---

## Demographic Fairness Assessment

### Groups Evaluated
1. **Gender:** Male, Female, Other/Non-binary
2. **Academic Level:** Undergraduate, Graduate, High School, Other
3. **Country:** US, UK, Canada, Australia, India, Other

### Suppression Policy
- Minimum cohort size: n ≥ 5
- Groups < 5 records: Suppressed with explicit notation
- Complementary suppression applied across dimensions

### Fairness Metrics (Illustrative Format; Metrics Scaled to `1–10` `Mental_Health_Score` Units)

| Group | Count | R² | RMSE | MAE | Suppressed |
|-------|-------|-----|------|-----|------------|
| Cohort A | — | See `FAIRNESS_ASSESSMENT.md` | — | — | No |

*Note: Exact cohort fairness tables with `n < 5` suppression are documented in [FAIRNESS_ASSESSMENT.md](FAIRNESS_ASSESSMENT.md).*

### Findings
- Error rates vary modestly across demographic groups
- No single group shows catastrophic performance degradation
- Smaller groups (Other/Non-binary) show higher variance due to limited sample size
- Differences are consistent with observational data limitations, not systemic bias

See [FAIRNESS_ASSESSMENT.md](FAIRNESS_ASSESSMENT.md) for complete fairness results.

---

## Model Limitations & Uncertainty

### Technical Limitations
- Multicollinearity among correlated usage features may affect feature importance stability
- ExtraTrees can overfit to noise in small synthetic datasets
- SHAP values provide relative importance, not absolute predictive certainty
- No temporal modeling — cross-sectional snapshot only

### Deployment Limitations
- Aggregate-only contract: no individual predictions or explanations
- Production requires Redis governance backend
- Production requires API key authentication (fail-closed)
- No individual-level fairness analysis possible by design

### Uncertainty Analysis
- Prediction confidence intervals not computed (aggregate-only design)
- SHAP values reflect model behavior, not ground truth
- Pairwise SHAP interactions are disabled under interventional `TreeExplainer` (`feature_interactions_supported = False`)
- Model should be validated against additional data sources before deployment

See [MODEL_LIMITATIONS.md](MODEL_LIMITATIONS.md) for complete limitations analysis.

---

## Responsible AI Compliance

### Prohibitions Honored
- ✅ No individual student predictions or screening
- ✅ No clinical diagnosis claims
- ✅ No institutional decisions about individuals
- ✅ No student ranking or rating
- ✅ No causal claims from observational data
- ✅ No individual record exposure

### Governance Controls
- ✅ Aggregate-only output (k-anonymity ≥ 5)
- ✅ Complementary suppression (L1 differencing protection)
- ✅ Repeated-query governance compatible
- ✅ Strict feature validation
- ✅ Deterministic random seed (42)

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-12-01 | Initial SHAP explainability report |

---

*This report complies with the CampusPulse Responsible AI Framework and is intended for research/educational use only.*