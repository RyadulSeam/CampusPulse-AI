# CAMPUSPULSE AI — MODEL VALIDATION: VALIDATION STRATEGY

**Version:** 1.0  
**Date:** 2026-12-01  
**Project Root:** `F:\CampusPulse-AI`  
**Commit:** `a416582bc2636694e3d8de343f3dc96826b9fb54`  
**Tag:** `v0.3.0`  

---

## 1. Dataset Characteristics

### 1.1 Dataset Structure
- **Rows:** 5,000 student records
- **Columns:** 13 (3 demographics, 6 numeric lifestyle metrics, 2 target variables, 2 categorical usage/platform variables)
- **Missing Values:** 0 (verified per Stage 3)
- **Duplicate Rows:** 2 exact duplicates (verified per Stage 3)
- **Target Variables:**
  - `Mental_Health_Score` — continuous regression target (3.6–9.4)
  - `Stress_Level` — ordinal classification target (Low < Medium < High < Very High)

### 1.2 Data Quality Notes
- All outputs must be aggregate-level only
- No individual student records or predictions exposed
- Correlation ≠ causation
- Self-reported data (subject to self-report bias)
- Cross-sectional snapshot (no longitudinal tracking)

---

## 2. Train/Test Split Design

### 2.1 Split Ratio
- **Test set:** 20% (n = 1,000 records)
- **Training set:** 80% (n = 4,000 records)
- **Stratification:** Used for classification target (`Stress_Level`) to preserve class distribution

### 2.2 Reproducibility
- **Random seed:** `random_state=42` (consistent with Stage 3 baseline)
- **Deterministic pipeline:** Fixed seeds across all stages

### 2.3 Stratification Justification
For classification (`Stress_Level`), stratification ensures:
- Class distribution preserved in train/test
- Very High: 32.4% (≈324 in test, ≈1,296 in train)
- High: 28.8% (≈288 in test, ≈1,152 in train)
- Medium: 25.9% (≈259 in test, ≈1,036 in train)
- Low: 12.9% (≈129 in test, ≈517 in train)

For regression (`Mental_Health_Score`), simple random split (no stratification on continuous variable).

### 2.4 Split Implementation
- **Code reference:** `scripts/run_eda.py` line 43 and `scripts/run_baselines.py` line 74
- Both use: `train_test_split(X, y, test_size=0.2, random_state=42, stratify=y_cls)` for classification

---

## 3. Cross-Validation Strategy

### 3.1 5-Fold Cross-Validation
- **Scope:** Training data only (never test data for hyperparameter selection)
- **Folds:** 5 equal partitions
- **Metric for regression:** R² (sklearn `cross_val_score(..., scoring='r2')`)
- **Metric for classification:** Accuracy (sklearn `cross_val_score(..., scoring='accuracy')`)

### 3.2 Why 5-Fold?
- Balances bias-variance tradeoff for n=5,000
- Computationally efficient vs 10-fold
- Standard default for moderate dataset sizes
- Consistent with Stage 3 baseline experiments

### 3.3 Cross-Validation Implementation
- **Regression:** `cross_val_score(pipe, X_train, y_train_r, cv=5, scoring='r2')`
- **Classification:** `cross_val_score(pipe, X_train, y_train_c, cv=5, scoring='accuracy')`

---

## 4. Preprocessing Leakage Prevention

### 4.1 Pipeline-Based Preprocessing
All preprocessing must be contained within sklearn `Pipeline` to prevent leakage.

### 4.2 Column Separation
| Feature Group | Columns |
|---|---|
| **Numeric (scale)** | Age, Avg_Daily_Usage_Hours, Daily_Unlocks, Study_Hours, Physical_Activity_Hours, Sleep_Hours_Per_Night, Mental_Health_Score |
| **Categorical (encode)** | Gender, Country, Academic_Level, Most_Used_Platform, Purpose_Of_Use, Stress_Level |

### 4.3 Scaling within Pipeline
- **StandardScaler()** fitted on training fold only
- Test fold scaling derived from training fold statistics
- **No manual preprocessing outside Pipeline**

### 4.4 Categorical Encoding within Pipeline
- **OneHotEncoder(handle_unknown='ignore', sparse_output=False)**
- Fitted on training fold classes only
- Test/ CV folds use training fold categories

### 4.5 Leakage Prevention Rules
| Rule | Status |
|---|---|
| Preprocessing inside Pipeline | ✅ Required |
| Scaler fit on training data only | ✅ Required |
| Encoder classes from training data only | ✅ Required |
| Test data preprocessing separately | ❌ Forbidden |
| Manual preprocessing outside Pipeline | ❌ Forbidden |

---

## 5. Dummy Baseline Comparison

### 5.1 Regression Dummy Baselines
| Model | Description | Expected R² |
|---|---|---|
| `DummyRegressor(strategy='mean')` | Predicts mean of y for all cases | ~0.0 |
| `DummyRegressor(strategy='median')` | Predicts median of y for all cases | ~0.0 |
| `DummyRegressor(strategy='quantile', quantile=0.5)` | Predicts median | ~0.0 |

### 5.2 Classification Dummy Baselines
| Model | Description | Expected Accuracy |
|---|---|---|
| `DummyClassifier(strategy='most_frequent')` | Predicts majority class (Very High) | ~32.4% |
| `DummyClassifier(strategy='uniform')` | Random predictions | 25.0% (4 classes) |
| `DummyClassifier(strategy='stratified')` | Stratified random | ~32.4% |

### 5.3 Why Dummy Baselines Matter
- Establish lower bound of model utility
- Detect trivial solutions (e.g., always predict mean/majority)
- Validate that models learn structure, not just constant

---

## 6. Generalization Limitations

### 6.1 No Temporal Validity
- Cross-sectional data only
- No tracking of individual students over time
- Cannot validate persistence of effects

### 6.2 No Group Identity
- No school/class/cohort identifiers
- Random split assumes i.i.d. data
- Geographic grouping (Country) possible but limited by "Other" category

### 6.3 Self-Report Bias
- Mental_Health_Score and Stress_Level are self-reported
- No clinical verification
- Subject to response bias, scale interpretation differences

### 6.4 Single Time Point
- Snapshot of current habits and self-reports
- No baseline or follow-up measurements

### 6.5 Cultural/Platform Confounding
- Platform popularity varies by region (WeChat/China, LINE/Japan)
- Country "Other" category (37.7%) obscures platform-region relationships
- Findings may not generalize across cultures

---

## 7. Summary: Appropriateness of Random Split

**Conclusion:** Random stratified split is statistically defensible for this dataset because:

1. **No valid temporal identifier** — data is cross-sectional only
2. **No group identifier** — no school, class, or cohort structure
3. **No valid grouping variable** — Country is too fragmented ("Other" = 37.7%)
4. **Random split is the default** for cross-sectional observational studies
5. **5-fold CV within training data** provides robust generalization estimate
6. **Test set held out exclusively** for final evaluation

**Remaining Limitations:**
- Results may not generalize to other student populations
- Self-reported data limits causal claims
- Cultural/platform confounding not fully controllable

**Recommended Strategy:**
- **Regression (Mental_Health_Score):** Simple random 80/20 split + 5-fold CV on training data
- **Classification (Stress_Level):** Stratified 80/20 split by Stress_Level + 5-fold CV on training data
- **Never use test set** for hyperparameter selection or model comparison

---

## 8. Deliverables
- `reports/model_validation/validation_strategy.md` — ✅ Created

**Next Phase:** Phase 4.3 — Regression Model Experiments