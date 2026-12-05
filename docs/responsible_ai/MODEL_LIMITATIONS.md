# CampusPulse AI — Model Limitations

**Version:** 1.0  
**Date:** 2026-12-01  
**Project:** CampusPulse AI - Stage 5 Explainability & Responsible AI  
**Models:** ExtraTreesRegressor, ExtraTreesClassifier

---

## Executive Summary

This document catalogs the known limitations of CampusPulse AI's predictive models, spanning data, model architecture, deployment, uncertainty quantification, and geographic coverage. All limitations are **aggregate-only** — no individual student limitations are reported.

---

## Data Limitations

### Self-Reported Metrics
- **Source:** Student self-reported survey data on mental health and social media usage
- **Risk:** Response bias, social desirability bias, recall bias
- **Impact:** Model may learn patterns in reporting behavior rather than underlying phenomena
- **Mitigation:** All findings qualified as associative, not causal

### Cross-Sectional Snapshot Design
- **Limitation:** Single time-point data collection
- **Impact:** Cannot capture temporal dynamics, seasonal effects, or developmental changes
- **Mitigation:** Model documented as snapshot analysis only; no longitudinal claims

### Synthetic/Anonymized Data
- **Limitation:** Dataset may be synthetic or anonymized
- **Impact:** Statistical properties may not match real-world distributions
- **Mitigation:** Model validation on real data required before production deployment

### Feature Completeness
- **Limitation:** 14 features + 2 targets only
- **Impact:** Missing important predictors (socioeconomic status, clinical history, support systems)
- **Mitigation:** Feature set documented; model limitations explicitly stated

---

## Model Limitations

### ExtraTrees Architecture
| Limitation | Description | Impact |
|------------|-------------|--------|
| Multicollinearity | Correlated usage features (e.g., Daily_Usage_Hours, Study_Hours_Per_Week) | Feature importance may be unstable across correlated features |
| Overfitting risk | 200 estimators, max_depth=None on small synthetic data | May memorize noise rather than signal |
| No temporal modeling | Static feature set, no time-series component | Cannot model trends or changes over time |
| No uncertainty quantification | Tree ensemble provides point estimates only | No prediction intervals or confidence bands |

### Training Data Constraints
- Cross-sectional synthetic/self-reported dataset (`5,000` records total; `4,993` unique 11-feature profiles)
- Restricted geographic coverage (`6` primary country buckets + `Other` categories)
- Small demographic cohorts (`n < 5`) are suppressed under the privacy threshold
- No clinical validation data

---

## Prediction Uncertainty

### Confidence Intervals
- **Status:** Not computed (aggregate-only design)
- **Reason:** No individual predictions exposed, so per-prediction uncertainty is not applicable
- **Alternative:** Aggregate error metrics (RMSE, MAE on raw `1–10` `Mental_Health_Score` units) reported per demographic group

### SHAP Value Uncertainty
- SHAP values reflect model behavior, not ground truth
- Pairwise SHAP feature interaction computation is explicitly disabled (`{}`) under interventional `TreeExplainer`
- No bootstrapped confidence intervals on SHAP importance rankings
- All SHAP-based findings are descriptive, not inferential

### Reliability
- Model reliability varies by demographic group
- Smaller cohorts show higher variance in error metrics
- No formal uncertainty quantification framework implemented

---

## Geographic Coverage

### Covered Countries
- US, UK, Canada, Australia, India, Other

### Gaps
- No coverage of Africa (except South Africa if included in "Other")
- No coverage of South America
- No coverage of Middle East
- No coverage of Eastern Europe, Central Asia, Southeast Asia (beyond India)
- "Other" category aggregates all remaining countries, preventing subgroup analysis

### Impact
- Model may not generalize to regions outside the training distribution
- Platform preferences and usage patterns vary significantly by region
- Cultural factors affecting mental health reporting are not captured

---

## Deployment Limitations

### Aggregate-Only Contract
- No individual student predictions or explanations available
- No per-student risk scoring or flagging
- All outputs subject to complementary suppression (k-anonymity ≥ 5)

### Production Requirements
- Redis governance backend mandatory in production
- API key authentication required in production (fail-closed)
- No in-memory fallback for governance in production
- TLS/HTTPS required for production deployment

### Operational Constraints
- Query budgets enforced (per-client, per-query)
- Equivalent-query detection prevents differencing attacks
- Cohort-size banding applied to all queries
- Rate limiting distributed across workers

---

## Responsible AI Limitations

### Prohibited Uses (Non-Negotiable)
1. No clinical diagnosis claims
2. No individual student screening
3. No institutional decisions about individuals
4. No unsupported causal claims
5. No individual record exposure
6. No student ranking/rating
7. No medical effectiveness claims

### Analysis Constraints
- Aggregate-only statistical insights
- Exploratory data analysis only
- Research-only predictive modeling
- Educational visualizations only
- Methodological documentation only

---

## Mitigation Summary

| Limitation | Mitigation Status |
|------------|-------------------|
| Self-reported metrics | Qualified as associative, not causal |
| Cross-sectional design | Documented; no longitudinal claims |
| Synthetic data | Model validation required before production |
| Feature completeness | Feature set documented explicitly |
| Multicollinearity | Noted; SHAP importance interpreted cautiously |
| Overfitting risk | Documented; validation required |
| No uncertainty quantification | Aggregate metrics only; no per-prediction intervals |
| Geographic gaps | Coverage explicitly documented |
| Aggregate-only contract | Enforced by API design |
| Production auth | Fail-closed guard implemented |
| Redis requirement | Mandatory in production |

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-12-01 | Initial model limitations documentation |

---

*This document complies with the CampusPulse Responsible AI Framework and is intended for research/educational use only.*