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
│       └── Student Social Media And Mental Health Impact.csv (restricted/not tracked in Git)
├── docs/
│   ├── audits/            # Phase 0, Phase 0A, and Post-Experiment Evidence audits
│   ├── data/              # Data dictionary, quality report, and limitations
│   ├── environment/       # Environment audit and dependency inventory
│   ├── experiments/       # Experiment protocol, tracking, reproducibility, and registry CSV
│   ├── governance/        # Responsible AI framework, data governance, and model card template
│   └── models/            # Model documentation template and regression/classification analyses
├── scripts/
│   ├── run_baselines.py   # Baseline model training and evaluation script
│   └── experiments/       # Experiment registry population script
└── artifacts/             # Serialized model artifacts (.joblib)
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

2. **Obtain and place the dataset:**
   - Download the dataset from Kaggle (*Student Social Media And Mental Health Impact*).
   - Place the CSV file at `data/raw/Student Social Media And Mental Health Impact.csv`.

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

## 6. Experiment Documentation & Governance

- **Experiment Registry:** `docs/experiments/experiment_registry.csv`
- **Model Analyses:**
  - Regression: `docs/models/REGRESSION_MODEL_ANALYSIS.md`
  - Classification: `docs/models/CLASSIFICATION_MODEL_ANALYSIS.md`
- **Responsible AI Policy:** `docs/governance/RESPONSIBLE_AI.md`

---

## 7. License & Redistribution

- Code and documentation are provided under project terms.
- The raw dataset (`data/raw/`) is restricted by its original Kaggle license and is excluded from Git tracking (`.gitignore`).
