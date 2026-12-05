# README.md

# CampusPulse AI

**Student Digital Wellbeing Intelligence Platform**

CampusPulse AI is a rigorous, reproducible machine learning engineering project designed to explore statistical correlations and predictive relationships between student social media usage patterns, lifestyle metrics, and self-reported mental health outcomes.

---

## 1. Project Overview & Research Objective

- **Objective:** Build and evaluate robust regression and classification models to predict student `Mental_Health_Score` (continuous) and binary High Stress Risk (`Stress_Level` ordinal `>= 2`, i.e., `High` / `Very High` vs `Low` / `Medium`), without target leakage.
- **Dataset:** 5,000 student records covering demographics, daily platform usage hours, study hours, physical activity, sleep duration, and self-reported mental health indicators.
- **Responsible AI Mandate:** Strict adherence to non-clinical scope. All outputs provide population-level research insights only and are explicitly prohibited from being used for clinical diagnosis, individual student screening, or institutional decisions.

---

## 2. Repository Architecture

```text
campuspulse-ai/
├── README.md
├── pyproject.toml
├── .gitignore
├── .gitattributes
├── api/                       # Aggregate Analytics API (Responsible AI compliant)
├── data/                      # Data source (tracked via Git)
├── dashboard/                 # Streamlit multi-page dashboard
│   ├── app.py                 # Main entry point & type-aware rendering
│   ├── page1_executive_overview.py
│   ├── page2_digital_behaviour.py
│   ├── page3_lifestyle_wellbeing.py
│   └── page4_explainability.py
├── docs/                      # Comprehensive documentation (API, Governance, Data)
├── models/                    # Serialized optimized models (.joblib) & manifest
├── reports/                   # Validation, QA, and visual audit reports
├── scripts/                   # Experimentation and validation orchestrators
├── src/                       # CampusPulse ML core package
└── tests/                     # API and ML pipeline unit/integration tests
```

---

## 3. Environment Prerequisites

- **Python:** `>=3.10` (validated locally on Python `3.14.3` and configured for Python `3.13` in CI)
- **Core Libraries:** See `pyproject.toml` for minimum constraints and `requirements.txt` for exact pinned versions (`numpy`, `pandas`, `scikit-learn`, `xgboost`, `scipy`, `fastapi`, `uvicorn`, `redis`, `cryptography`, `shap`, `streamlit`, `plotly`).

---

## 4. Installation, Artifact Provisioning & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/RyadulSeam/CampusPulse-AI.git
   cd CampusPulse-AI
   ```

2. **Install package and dependencies:**
   ```bash
   python -m venv .venv
   # Activate .venv, then:
   pip install -e .[dev]
   # Or install from built wheel:
   # pip install dist/campuspulse_ai-1.0.0-py3-none-any.whl
   ```

3. **Model Artifact Provisioning (Required for `/model-info` & Dashboard Page 4 verification):**
   Large `.joblib` model binaries are intentionally `.gitignore`d and excluded from source distributions.
   - **Download & verify release artifacts (recommended on fresh clone once release assets are published):**
     ```bash
     python scripts/provision_artifacts.py
     # Override mirror/release URL or verify local artifacts only:
     # python scripts/provision_artifacts.py --base-url https://...
     # python scripts/provision_artifacts.py --verify-only
     ```
   - **Or regenerate & hash locally (pinned `scikit-learn==1.9.0`, `joblib==1.5.3`):**
     ```bash
     python scripts/run_optimization.py      # Generates regression artifact
     python scripts/retrain_classifier.py    # Generates leakage-free binary classifier artifact
     python scripts/provision_artifact_manifest.py
     ```

---

## 5. Running the API & Dashboard

### Aggregate Analytics API
```bash
uvicorn api.main:app --host 127.0.0.1 --port 8000
```
Exposes `GET /`, `GET /health`, `GET /model-info`, and `POST /aggregate/stats` (prohibited individual prediction routes are permanently removed).

### Streamlit Dashboard
The dashboard provides aggregate-only analytics of the student wellbeing dataset:

```bash
streamlit run dashboard/app.py
```

*Dashboard Features:*
- **Page 1:** Executive Overview of wellbeing metrics.
- **Page 2:** Digital behavior patterns and platform analytics.
- **Page 3:** Lifestyle correlations (Sleep/Study/Physical Activity).
- **Page 4:** Explainability (global SHAP importance) and Responsible AI disclosures. Loads verified `.joblib` artifacts matching `models/artifact_manifest.json` and fails closed with an unavailable notice (no silent runtime retraining) when artifacts are missing or mismatched.

---

## 6. Responsible AI & Governance

CampusPulse AI incorporates rigorous privacy and ethics controls:
- **Aggregate-Only Analytics:** No individual-level inference endpoints.
- **Privacy Suppression:** Automated suppression of demographic cohorts with $n < 5$.
- **Transparent Model Auditing:** SHA-256 model checksum verification.
- **Documentation:** Full governance, provenance, and policy disclosure in `docs/`.

---

## 7. Development & Validation

- **Testing:** Comprehensive regression, API, and visual QA suite:
  ```bash
  python -m pytest tests/ -v
  ```
- **Visual QA:** The dashboard has undergone an automated 16-screenshot visual audit (see `reports/STAGE_6_VISUAL_QA_REPORT.md`).

---

## 8. License & Attribution

- **Project:** CampusPulse AI (C) 2026 Ryadul Islam Seam.
- **Responsible AI:** Strictly for research and population-level analysis. Not for diagnostic use.
