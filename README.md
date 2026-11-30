# CampusPulse AI

**Student Digital Wellbeing Intelligence Platform**

CampusPulse AI is a rigorous, reproducible machine learning engineering project designed to explore statistical correlations and predictive relationships between student social media usage patterns, lifestyle metrics, and self-reported mental health outcomes.

---

## 1. Project Overview & Research Objective

- **Objective:** Build and evaluate robust baseline regression and classification models to predict student `Mental_Health_Score` (continuous) and `Stress_Level` (ordinal categorical).
- **Dataset:** 5,000 student records covering demographics, daily platform usage hours, study hours, physical activity, sleep duration, and mental health indicators.
- **Responsible AI Mandate:** Strict adherence to non-clinical scope. All outputs provide population-level research insights only and are explicitly prohibited from being used for clinical diagnosis, individual student screening, or institutional decisions.

---

## 2. Repository Architecture

```text
campuspulse-ai/
├── README.md
├── pyproject.toml
├── .gitignore
├── .gitattributes
├── data/
│   ├── README.md
│   └── raw/
│       └── Student Social Media And Mental Health Impact.csv (explicitly tracked in Git)
├── api/                       # Aggregate Analytics API (Responsible AI compliant)
│   ├── __init__.py
│   └── main.py                # FastAPI app — aggregate-only, no individual inference
├── docs/
│   ├── api/                   # API reference and architecture decision
│   ├── audits/                # Phase 0, Phase 0A, and Post-Experiment Evidence audits
│   ├── data/              # Data dictionary, quality report, and limitations
│   ├── environment/       # Environment audit and dependency inventory
│   ├── experiments/       # Experiment protocol, tracking, reproducibility, and registry CSV
│   ├── governance/        # Responsible AI framework, data governance, and model card template
│   └── models/            # Model documentation template and regression/classification analyses
├── models/                # Serialized optimized models (.joblib)
├── reports/
│   ├── figures/           # EDA visualizations
│   └── model_validation/  # Stage 4 ML validation reports and results
├── scripts/
│   ├── run_baselines.py           # Stage 1 baseline experiments
│   ├── run_eda.py                 # Stage 3 EDA and data quality checks
│   ├── run_regression_validation.py # Stage 4.3 regression experiments
│   ├── run_classification_validation.py # Stage 4.4 classification experiments
│   ├── run_optimization.py        # Stage 4.5 hyperparameter optimization
│   ├── run_robustness.py          # Stage 4.6 robustness evaluation
│   └── run_model_validation.py    # Stage 4 orchestration script
├── src/
│   └── campuspulse/
│       └── ml/                    # ML package (preprocessing, models, metrics)
├── tests/
│   ├── test_api.py                # Aggregate Analytics API tests (synthetic fixtures)
│   └── test_ml_pipeline.py        # ML pipeline unit tests
└── .venv/                          # Virtual environment (Python 3.14.3)
```

---

## 3. Environment Prerequisites

- **Python:** 3.14.3 (global interpreter or compatible Python 3.10+ environment)
- **Core Libraries:**
  - `numpy` (v2.4.2)
  - `pandas` (v3.0.0)
  - `scikit-learn` (v1.9.0)
  - `xgboost` (v3.3.0)
  - `scipy` (v1.17.0)
  - `matplotlib` / `seaborn` (visualization)

---

## 4. Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-username/campuspulse-ai.git
   cd campuspulse-ai
   ```

2. **Verify Dataset Availability:**
   - Ensure the collected dataset is present at `data/raw/Student Social Media And Mental Health Impact.csv`.

3. **Verify Python environment and dependencies:**
   - Ensure `numpy`, `pandas`, `scikit-learn`, and `xgboost` are installed in your Python environment.

---

## 5. Running Baseline Experiments

To run the baseline regression and classification experiments with portable path resolution:

```bash
python scripts/run_baselines.py
```

### Baseline Results Summary
- **Regression (`Mental_Health_Score`):**
  - Best Model: `RandomForestRegressor` (`EXP-REG-003`) — Test R² = **0.9160**, RMSE = **0.3817** (5-fold CV R² = **0.9178 ± 0.0175**).
- **Classification (`Stress_Level`):**
  - Best Model: `RandomForestClassifier` (`EXP-CLS-002`) — Test Accuracy = **0.9140**, Weighted F1 = **0.9141** (5-fold CV Accuracy = **0.9354 ± 0.0265**).

---

## 6. Stage 4: Advanced ML Validation & Model Selection

Stage 4 implemented comprehensive model validation, hyperparameter optimization, and robustness assessment.

### 6.1 Model Validation Strategy
- **Leakage Investigation:** Analyzed correlations between usage metrics and targets. No direct leakage detected, but behavioral proxies (Avg_Daily_Usage_Hours, Daily_Unlocks) are strong predictors.
- **Validation Protocol:** 80/20 train/test split (stratified for classification), 5-fold CV on training data only, Pipeline-integrated preprocessing to prevent leakage.
- **Dummy Baselines:** Established lower bounds (Mean R² ≈ 0, Majority Accuracy ≈ 32.4%).

### 6.2 Model Experiments Results

#### Regression (`Mental_Health_Score`)
| Model | Test R² | CV Mean R² | Gap (Train-CV) | Rank |
|---|---|---|---|---|
| **ExtraTreesRegressor (Optimized)** | **0.9437** | **0.9259** | 0.0178 | 1 |
| XGBRegressor | 0.9412 | 0.9213 | 0.0199 | 2 |
| RandomForestRegressor | 0.9160 | 0.8986 | 0.1014 | 3 |
| Linear Regression | 0.7898 | 0.7844 | 0.0054 | 4 |
| Dummy (Mean) | -0.0021 | -0.0022 | 0.0001 | 5 |

**Key Finding:** ExtraTreesRegressor provided the best performance, outperforming Linear Regression by 19.5% in test R², indicating non-linear relationships.

#### Classification (`Stress_Level`)
| Model | Test Acc | CV Mean Acc | F1 (Macro) | ROC-AUC | Rank |
|---|---|---|---|---|---|
| **ExtraTreesClassifier (Optimized)** | **0.9500** | **0.9143** | **0.9472** | **0.9959** | 1 |
| RandomForestClassifier | 0.9300 | 0.8877 | 0.9286 | 0.9921 | 2 |
| HistGradientBoosting | 0.8840 | 0.8580 | 0.8790 | 0.9817 | 3 |
| Logistic Regression | 0.7530 | 0.7493 | 0.7347 | 0.9366 | 4 |
| Dummy (Majority) | 0.3240 | 0.3242 | 0.1224 | 0.5000 | 5 |

**Key Finding:** ExtraTreesClassifier achieved 95% test accuracy with 99.6% ROC-AUC, demonstrating strong class-wise performance (Very High: 0.97 F1, Low: 0.95 F1).

### 6.3 Hyperparameter Optimization
- **Regression:** Grid search over 24 combinations (n_estimators, max_depth, min_samples_leaf, min_samples_split). Best: `n_estimators=200, max_depth=None, min_samples_leaf=1, min_samples_split=2`.
- **Classification:** Added `class_weight='balanced'` to handle class imbalance. Best: Same as regression with class weighting.

### 6.4 Robustness & Generalization
- **Multi-Seed Stability:** 5 random seeds, 5-fold CV each. Mean R² = **0.9411 ± 0.0041**, Mean Acc = **0.9434 ± 0.0088**.
- **Permutation Importance:** Top regression features: `Avg_Daily_Usage_Hours` (0.323), `Sleep_Hours_Per_Night` (0.286), `Country` (0.171). Top classification features: `Country` (0.149), `Daily_Unlocks` (0.077), `Sleep_Hours_Per_Night` (0.066).
- **Learning Curves:** Show convergence with sufficient data; no severe overfitting beyond 5,000 samples.
- **Cross-Target Validation:** Adding Stress_Level to regression features improved R² to 0.9443; adding Mental_Health_Score to classification improved Acc to 0.9480.

### 6.5 Model Cards & Documentation
- **Regression Model Card:** `reports/model_validation/regression_model_card.md`
- **Classification Model Card:** `reports/model_validation/classification_model_card.md`
- **Model Comparison:** `reports/model_validation/model_comparison.md`
- **Limitations Report:** `reports/model_validation/limitations.md`

### 6.6 ML Package
The `src/campuspulse/ml/` package provides reusable components:
- `preprocessing.py`: `get_preprocessor()`, `create_pipeline()`
- `models.py`: `get_optimized_regressor()`, `get_optimized_classifier()`
- `metrics.py`: `get_regression_metrics()`, `get_classification_metrics()`

### 6.7 Running Stage 4 Pipeline
```bash
# Run all Stage 4 scripts
python scripts/run_model_validation.py

# Or run individual stages
python scripts/run_regression_validation.py
python scripts/run_classification_validation.py
python scripts/run_optimization.py
python scripts/run_robustness.py
```

### 6.8 Results Artifacts
- `reports/model_validation/results/regression_results.csv`
- `reports/model_validation/results/classification_results.csv`
- `reports/model_validation/results/optimization_summary.json`
- `reports/model_validation/results/robustness_summary.json`
- `reports/model_validation/results/confusion_matrices.json`
- `models/extra_trees_regressor.joblib`
- `models/extra_trees_classifier.joblib`

---

## 7. Experiment Documentation & Governance

- **Experiment Registry:** `docs/experiments/experiment_registry.csv`
- **Model Analyses:**
  - Regression: `docs/models/REGRESSION_MODEL_ANALYSIS.md`
  - Classification: `docs/models/CLASSIFICATION_MODEL_ANALYSIS.md`
- **Responsible AI Policy:** `docs/governance/RESPONSIBLE_AI.md`

---

## 8. Aggregate Analytics API

The `api/` package provides a **Responsible AI-compliant, aggregate-only**
analytics service. It does **not** expose individual student predictions,
mental health scores, or stress classifications.

### 8.1 Architecture

The Stage 4 ExtraTrees models are supervised pipelines that produce one
prediction per input row. There is no mathematically valid way to run them "on
average features" and obtain the mean of individual predictions, and the
Responsible AI framework (Prohibition #5) forbids calculating individual
predictions and then aggregating them. The API therefore performs **no model
inference**. It exposes only:

- `GET /` — service metadata
- `GET /health` — liveness/readiness (no filesystem paths)
- `GET /model-info` — model metadata, experiment IDs, artifact SHA-256
- `POST /aggregate/stats` — cohort-level descriptive statistics with subgroup
  suppression (n < 5)

The previous individual prediction endpoints (`/predict/regression`,
`/predict/classification`, `/predict/batch`) have been **removed** and return
HTTP 404.

### 8.2 Security Controls

- **Authentication:** Bearer token via `CAMPUSPULSE_API_KEY` /
  `CAMPUSPULSE_API_KEYS` (constant-time comparison; 401 on failure).
- **Rate limiting:** Process-local per-IP sliding window (429 on exceed).
- **Body size limit:** 256 KiB (413 on exceed).
- **Input validation:** `extra="forbid"`, finite non-negative totals,
  bounded cohort size.
- **Sanitized errors:** no raw exception strings or stack traces in responses.

### 8.3 Setup

```bash
cp .env.example .env        # configure API keys, rate limits, CORS
python -m api.main          # dev server at http://127.0.0.1:8000
# or: uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Full reference: `docs/api/API_REFERENCE.md`.

### 8.4 Testing

```bash
python -m pytest tests/ -v          # API + ML pipeline (37 tests)
python -m pytest tests/test_api.py -v
```

---

## 9. License & Redistribution

- **Code and documentation are provided under project terms.**
- **The raw dataset (`data/raw/`) is collected by project owner Ryadul Islam Seam and is explicitly tracked in Git per project authorization.**
