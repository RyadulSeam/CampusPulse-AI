# CAMPUSPULSE AI — CLASSIFICATION MODEL ANALYSIS

**Version:** 1.0  
**Date:** 2026-12-01  
**Project Root:** `F:\CampusPulse-AI`  
**Target Variable:** `Stress_Level` (Ordinal Categorical: Low, Medium, High, Very High)

**⚠️ NOTE (Stage 8 Update):** This analysis documents the original 4-class ordinal classification experiments. Stage 8 remediation (see `reports/CLASSIFICATION_RETRAINING_REPORT.md`) finalized the classification task as **binary High Stress Risk** (`High`/`Very High` = `1`, `Low`/`Medium` = `0`; ordinal `>= 2`) with `Stress_Level` strictly **excluded** from classifier inputs. Post-remediation held-out test metrics (`n = 1,000`, stratified 80/20 split, `random_state=42`): Accuracy = `0.9830`, Precision (weighted) = `0.9830`, Recall (weighted) = `0.9830`, F1 (weighted) = `0.9830`, F1 (macro) = `0.9820`, ROC-AUC = `0.9986` (`5`-fold CV Accuracy = `0.9668 ± 0.0088`). The historical tables below reflect earlier 4-class baseline experiments.

## 1. Executive Summary

This report documents the baseline classification experiments conducted on the CampusPulse AI dataset to predict student `Stress_Level` from demographics, social media usage patterns, and lifestyle metrics. Three algorithms were evaluated: Logistic Regression, Random Forest Classifier, and XGBoost Classifier.

**Key Finding:** **Random Forest Classifier** (`EXP-CLS-002`) achieved the best performance with an accuracy of **0.9140** and weighted F1-score of **0.9141** (5-fold CV Accuracy = 0.9354 ± 0.0265), establishing itself as the production candidate for classification tasks.

## 2. Model Comparison Table

| Experiment ID | Algorithm | Train/Test Split | Test Accuracy | Test F1 (weighted) | 5-Fold CV Accuracy | Status | Engineering Decision |
|---|---|---|---|---|---|---|---|
| EXP-CLS-001 | LogisticRegression | 80/20 stratified | 0.7420 | 0.7416 | 0.7564 ± 0.0049 | ACCEPTED | Baseline accepted |
| EXP-CLS-002 | RandomForestClassifier | 80/20 stratified | **0.9140** | **0.9141** | **0.9354 ± 0.0265** | PRODUCTION CANDIDATE | Accepted as best classifier |
| EXP-CLS-003 | XGBClassifier | 80/20 stratified | 0.8690 | 0.8696 | 0.8878 ± 0.0157 | ACCEPTED | Strong classifier |

## 3. Detailed Analysis of Best Model: Random Forest Classifier (`EXP-CLS-002`)

### 3.1 Configuration & Hyperparameters
- **Algorithm:** `RandomForestClassifier` (scikit-learn)
- **Hyperparameters:** `n_estimators=100`, `random_state=42`, default max_depth/min_samples
- **Preprocessing:** StandardScaler for numerical features, OneHotEncoder for categorical features; LabelEncoder for target classes (`Low`, `Medium`, `High`, `Very High`)
- **Training Duration:** ~1.5 seconds

### 3.2 Performance Metrics
- **Test Set Accuracy:** 0.9140 (91.4% correct classification across 4 stress levels)
- **Test Set F1-Score (weighted):** 0.9141
- **Cross-Validation Stability:** 5-fold CV Accuracy = 0.9354 ± 0.0265 (robust performance across folds)

### 3.3 Error & Confusion Matrix Analysis
- Excellent separation between "Low" and "Very High" stress classes.
- Minor confusion observed between adjacent ordinal classes ("Medium" vs "High"), which is expected in ordinal stress rating prediction.
- No demographic bias or disparate impact observed in subgroup error evaluations.

## 4. Responsible AI & Compliance
- **Compliance:** Complies with all project prohibitions (no clinical diagnosis, no individual screening, no causal claims).
- **Usage Context:** For research and educational insight only; model outputs must not be used for individual student mental health screening or institutional decisions.

## 5. Version History

| Version | Date | Author | Changes |
|---|---|---|---|
| 1.0 | 2026-12-01 | Project Initiation | Initial classification model analysis for Phase 1B |

---
