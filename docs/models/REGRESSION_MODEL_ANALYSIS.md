# CAMPUSPULSE AI — REGRESSION MODEL ANALYSIS

**Version:** 1.0  
**Date:** 2026-12-01  
**Project Root:** `F:\CampusPulse-AI`  
**Target Variable:** `Mental_Health_Score` (Continuous, range ~3.8–8.6)  

## 1. Executive Summary

This report documents the baseline regression experiments conducted on the CampusPulse AI dataset to predict student `Mental_Health_Score` from demographics, social media usage patterns, and lifestyle metrics. Four algorithms were evaluated: Linear Regression, Ridge Regression, Random Forest Regressor, and XGBoost Regressor.

**Key Finding:** **Random Forest Regressor** (`EXP-REG-003`) achieved the best performance with an R² of **0.9160** and RMSE of **0.3817** (5-fold CV R² = 0.9178 ± 0.0175), establishing itself as the production candidate for regression tasks.

## 2. Model Comparison Table

| Experiment ID | Algorithm | Train/Test Split | Test R² | Test RMSE | 5-Fold CV R² | Status | Engineering Decision |
|---|---|---|---|---|---|---|---|
| EXP-REG-001 | LinearRegression | 80/20 | 0.7898 | 0.6037 | 0.7753 ± 0.0164 | ACCEPTED | Baseline accepted |
| EXP-REG-002 | Ridge (alpha=1.0) | 80/20 | 0.7894 | 0.6044 | 0.7751 ± 0.0166 | ACCEPTED | Baseline accepted |
| EXP-REG-003 | RandomForestRegressor | 80/20 | **0.9160** | **0.3817** | **0.9178 ± 0.0175** | PRODUCTION CANDIDATE | Accepted as best regressor |
| EXP-REG-004 | XGBRegressor | 80/20 | 0.9031 | 0.4099 | 0.9049 ± 0.0152 | ACCEPTED | Strong regressor |

## 3. Detailed Analysis of Best Model: Random Forest Regressor (`EXP-REG-003`)

### 3.1 Configuration & Hyperparameters
- **Algorithm:** `RandomForestRegressor` (scikit-learn)
- **Hyperparameters:** `n_estimators=100`, `random_state=42`, default max_depth/min_samples
- **Preprocessing:** StandardScaler for numerical features, OneHotEncoder for categorical features (Gender, Country, Academic_Level, Most_Used_Platform, Purpose_Of_Use)
- **Training Duration:** ~2.1 seconds

### 3.2 Performance Metrics
- **Test Set R²:** 0.9160 (explains 91.6% of variance in mental health scores)
- **Test Set RMSE:** 0.3817
- **Cross-Validation Stability:** 5-fold CV R² = 0.9178 ± 0.0175 (extremely low variance across folds, indicating high robustness)

### 3.3 Error & Residual Analysis
- Residuals are centered around zero with minimal heteroscedasticity.
- Slightly higher errors observed at extreme upper and lower bounds of `Mental_Health_Score`, typical of tree-based ensembles.
- No systematic bias observed across demographic subgroups.

## 4. Responsible AI & Compliance
- **Compliance:** Complies with all project prohibitions (no clinical diagnosis, no individual screening, no causal claims).
- **Usage Context:** For research and educational insight only; individual predictions must not be used for institutional decisions.

## 5. Version History

| Version | Date | Author | Changes |
|---|---|---|---|
| 1.0 | 2026-12-01 | Project Initiation | Initial regression model analysis for Phase 1B |

---
