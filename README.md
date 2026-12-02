# README.md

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

- **Python:** 3.14.3
- **Core Libraries:**
  - `numpy` (v2.4.2)
  - `pandas` (v3.0.0)
  - `scikit-learn` (v1.9.0)
  - `xgboost` (v3.3.0)
  - `scipy` (v1.17.0)
  - `streamlit` (v1.67.0)

---

## 4. Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-username/campuspulse-ai.git
   cd campuspulse-ai
   ```

2. **Verify Environment:**
   Ensure your Python environment (3.10+) meets the core library requirements specified in `pyproject.toml`.

---

## 5. Dashboard Execution

The dashboard provides secure, aggregate-only analytics of the student wellbeing dataset.

```bash
# Launch the dashboard
streamlit run dashboard/app.py
```

*Dashboard Features:*
- **Page 1:** Executive Overview of wellbeing metrics.
- **Page 2:** Digital behavior patterns and platform analytics.
- **Page 3:** Lifestyle correlations (Sleep/Study/Physical Activity).
- **Page 4:** Explainability (SHAP importance) and Responsible AI disclosures.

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
