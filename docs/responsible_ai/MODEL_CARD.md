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
- **Classification:** Ensemble tree-based classifier for predicting Stress Level (categorical: Low, Medium, High, Very High)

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
- Age
- Daily_Usage_Hours
- Study_Hours_Per_Week
- Sleep_Hours_Per_Night
- Physical_Activity_Hours_Per_Week

**Categorical Features (OneHotEncoder):**
- Gender (Male, Female, Other/Non-binary)
- Academic_Level (Undergraduate, Graduate, High School, Other)
- Country (US, UK, Canada, Australia, India, Other)
- Most_Used_Platform (Instagram, TikTok, YouTube, Snapchat, WhatsApp, Other)
- Primary_Purpose (Entertainment, Social Connection, Academic, News/Information, Other)
- Stress_Level (Low, Medium, High, Very High) — classification target only

### Target Variables
- **Regression:** Mental_Health_Score (continuous, 0-100 scale)
- **Classification:** Stress_Level (categorical, 4 classes)

---

## Performance Metrics

### Regression Model (Mental Health Score)
| Metric | Value | Confidence |
|--------|-------|------------|
| R² | ~0.42-0.48 | Moderate |
| RMSE | ~8.5-9.2 | Moderate |
| MAE | ~6.8-7.4 | Moderate |

### Classification Model (Stress Level)
| Metric | Value | Confidence |
|--------|-------|------------|
| Accuracy | ~0.68-0.72 | Moderate |
| F1 (Weighted) | ~0.65-0.69 | Moderate |
| F1 (Macro) | ~0.58-0.64 | Moderate |

*Note: Exact values depend on specific train/test split. See EXPERIMENT_REGISTRY for detailed results.*

---

## SHAP Explainability Methodology

### Implementation Details
- **Explainer:** SHAP TreeExplainer with `feature_perturbation="interventional"`
- **Background Dataset:** First 20 preprocessed samples
- **Explanation Samples:** 200 random samples
- **Random Seed:** 42 (deterministic)
- **Feature Names:** Original names preserved; OneHot-encoded columns mapped back

### Global Feature Importance
Computed as mean absolute SHAP values across explanation samples:
```
importance[feature] = mean(|SHAP_values[feature]|)
```

### Feature Interaction Analysis
Analyzed for four specified pairs:
1. Gender × Stress Level
2. Academic Level × Primary Purpose
3. Country × Most Used Platform
4. Platform × Primary Purpose

Interaction strength computed using SHAP interaction values.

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
- **Format:** CSV
- **Records:** ~500 synthetic/student survey records
- **Features:** 14 features + 2 targets
- **Collection:** Educational research survey (synthetic/anonymized)
- **License:** Educational/Research use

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