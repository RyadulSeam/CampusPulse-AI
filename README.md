# CampusPulse AI

**Student Digital Wellbeing Intelligence Platform**

CampusPulse AI is an end-to-end student digital wellbeing analytics and machine learning platform combining reproducible predictive pipelines, explainability, privacy-aware aggregate reporting, and cryptographically verified model artifacts.

**Owner:** Ryadul Islam Seam — *Logistics & Operations Analytics Consultant*

[![Python](https://img.shields.io/badge/Python-3.10%2B%20%7C%20CI%203.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-1.9.0-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.165.0-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.67.0-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![SHAP](https://img.shields.io/badge/SHAP-0.54.1-6A1B9A)](https://shap.readthedocs.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## Live Application Links

- **Live Dashboard:** [Streamlit Dashboard](https://campuspulse-ai-pexznt4ffhn8kdahw6gakv.streamlit.app/)
- **API Health:** [Render API Health Check](https://campuspulse-api-6ev0.onrender.com/health)
- **GitHub Repository:** [RyadulSeam/CampusPulse-AI](https://github.com/RyadulSeam/CampusPulse-AI)

> Hosted endpoint availability varies depending on external Render and Streamlit Community Cloud free-tier sleep/wake cycles and deployment status.

---

## Executive Overview

Academic teams and researchers frequently collect student digital-habit surveys without a structured pipeline to model wellbeing indicators, verify artifact provenance, or share group-level findings safely. CampusPulse AI organizes a 5,000-record student behavioral dataset into two reproducible modeling tasks surfaced through an aggregate-only REST API and a four-page interactive analytics workspace.

Its architecture separates research modeling from individual-level risk scoring:

- **Predictive Modeling:** Separate `ExtraTrees` pipelines predict continuous `Mental_Health_Score` and binary `Stress_Level` groupings while excluding target leakage from classifier inputs.
- **Aggregate-Only Delivery:** A hardened FastAPI service exposes cohort distributions subject to a minimum threshold ($k \ge 5$) and Redis/Valkey Lua rate and repeated-query controls, with individual prediction routes permanently removed.
- **Artifact Verification:** Large serialized `.joblib` models are excluded from Git, hosted via GitHub Release `v1.0.0`, and verified using SHA-256 digests and RSA-PSS signatures before loading.

> **Research Boundary:** CampusPulse AI is built strictly for population-level research and analytics engineering demonstration. It is not a clinical system and must not be used for medical diagnosis, individual screening, student ranking, or institutional decisions about individuals.

---

## Business Problem and Analytical Value

| Engineering Capability | Practical Analytical Value |
|---|---|
| Reproducible ML pipelines | Standardized preprocessing and deterministic random seeds (`42`) across splits |
| Leakage-aware validation | Strict exclusion of target-derived features and duplicate-aware grouped cross-validation |
| Explainability integration | Interventional `TreeExplainer` setup exposing model behavior boundaries transparently |
| Aggregate-only API contract | Reduced individual-level exposure by restricting access exclusively to cohort statistics |
| Cohort suppression ($k \ge 5$) | Reduced small-group disclosure risk in reported categorical distributions |
| Signed model artifacts | Independent SHA-256 and RSA-PSS integrity checks prior to loading `.joblib` binaries |
| Automated CI with Redis | Repeatable integration testing across API governance and privacy safeguards |

---

## System Architecture

```mermaid
flowchart LR
    A["Survey CSV Dataset\n(5,000 x 13)"] --> B["Validation & Preprocessing\n(ColumnTransformer)"]
    B --> C["ExtraTreesRegressor\n(Mental_Health_Score)"]
    B --> D["ExtraTreesClassifier\n(Binary Stress Classification)"]
    C --> E["SHAP Explainability\n(Interventional TreeExplainer)"]
    C --> F["Verified Model Assets\n(.joblib v1.0.0 Release +\nmanifest.json + .sig + PEM)"]
    D --> F
    F --> G["FastAPI Service\n/health, /model-info,\n/aggregate/stats"]
    H["Redis / Valkey\nRate Limit & Query Budget"] <--> G
    A --> I["Streamlit Dashboard\nPages 1-3: Aggregate EDA\nPage 4: Explainability & Integrity"]
    F -. "SHA-256 + RSA-PSS Check" .-> I
```

---

## Dataset Overview and Provenance

- **File:** `data/raw/Student Social Media And Mental Health Impact.csv` (`398,996` bytes; SHA-256 `32b542a497c39389735710fb4e2f43bdf444af5d9bacde6289801d201b6bebd3`)
- **Shape & Completeness:** `5,000` records $\times$ `13` columns (`0` missing values; `2` full-row duplicates and `7` extra 11-feature duplicates across `4,993` unique feature profiles)
- **Observed Columns:**
  - **Numeric Predictors (6):** `Age` (`18`–`24`), `Avg_Daily_Usage_Hours` (`1.0`–`8.8`), `Daily_Unlocks` (`62`–`273`), `Study_Hours` (`0.3`–`8.3`), `Physical_Activity_Hours` (`-0.4`–`4.1`, including `10` negative rows), `Sleep_Hours_Per_Night` (`3.6`–`9.9`)
  - **Categorical Predictors (5):** `Gender` (`Male`: 2,635, `Female`: 2,365 in CSV), `Academic_Level` (`3` tiers), `Country` (`111` distinct entries, `64` with $n < 5$), `Most_Used_Platform` (`12` platforms), `Purpose_Of_Use` (`4` purposes)
  - **Targets (2):** `Stress_Level` (`Low`: 644, `Medium`: 1,295, `High`: 1,440, `Very High`: 1,621) and `Mental_Health_Score` (`3.6`–`9.4` on a `1`–`10` scale; mean `6.231`, std `1.279`)

### Provenance Note
Repository documentation records conflicting origins: [data/README.md](data/README.md) attributes collection to the project owner, [DATA_LIMITATIONS.md](docs/data/DATA_LIMITATIONS.md) notes an untracked Kaggle version, and [MODEL_CARD.md](docs/responsible_ai/MODEL_CARD.md) characterizes records as anonymized or synthetic survey data (consistent with negative physical-activity noise values). As documented in [DATA_PROVENANCE_AND_GOVERNANCE.md](docs/DATA_PROVENANCE_AND_GOVERNANCE.md), no external third-party license file, participant consent record, or IRB document is present in the repository.

---

## Machine Learning Methodology

Both production pipelines (`src/campuspulse/ml/preprocessing.py`, `src/campuspulse/ml/models.py`) wrap `StandardScaler` (numeric features) and `OneHotEncoder(handle_unknown="ignore", sparse_output=False)` (categorical features) inside `sklearn.pipeline.Pipeline`, fitted strictly on training data (`random_state = 42`):

- **Regression (`scripts/run_optimization.py` -> `models/extra_trees_regressor.joblib`):**
  - Predicts continuous `Mental_Health_Score` (`1`–`10` scale) using `ExtraTreesRegressor(n_estimators=200, max_depth=None, min_samples_leaf=1, min_samples_split=2, random_state=42)` selected via 5-fold training `GridSearchCV(scoring="r2")`.
  - **Notebook vs. Production Discrepancy:** The persisted production regressor (`extra_trees_regressor.joblib`) and Dashboard Page 4 exclude `Stress_Level` (`11` predictors), whereas Chapters 5–6 of `notebooks/CampusPulse_Complete_ML_Walkthrough.ipynb` retain `Stress_Level` (`12` predictors). Because the predictor sets differ, notebook and production regression results are not directly comparable.
- **Binary Stress-Level Classification (`scripts/retrain_classifier.py` -> `models/extra_trees_classifier.joblib`):**
  - Maps ordinal `Stress_Level` (`Low=0, Medium=1, High=2, Very High=3`) into binary stress classification ($y = 1$ for `High`/`Very High` $\ge 2$, `61.22%` positive; $y = 0$ for `Low`/`Medium`, `38.78%` negative).
  - Strictly excludes both `Stress_Level` and `Mental_Health_Score` from its `11` predictors.
  - Uses `ExtraTreesClassifier(n_estimators=200, max_depth=None, min_samples_split=2, class_weight="balanced", random_state=42)` validated across a stratified 80/20 holdout (`4,000` / `1,000`), training-only 5-fold `StratifiedKFold`, and 5-fold duplicate-aware `StratifiedGroupKFold` (`0` group overlap, `0` label conflicts).

---

## Model Performance and Validation

Metrics below are isolated by evaluation protocol and source. **High accuracy and ROC-AUC reflect structured feature separability within this dataset rather than validated real-world or clinical generalization.**

### Persisted Production Model Evaluation (`models/*.joblib`)

| Model Artifact | Evaluation Scope & Source | Verified Metrics |
|---|---|---|
| `ExtraTreesRegressor` | Held-out 80/20 split (`1,000` rows, `11` features, `1`–`10` scale; `scripts/run_optimization.py` / audit records) | **R² = `0.9437`**, **RMSE = `0.3124`**, **MAE = `0.2208`** (5-fold train CV **R² = `0.9259`**) |
| `ExtraTreesClassifier` | Stratified 80/20 holdout (`1,000` rows, `11` features; `classifier_retraining_metrics.json`) | **Accuracy = `0.9830`**, **F1-weighted = `0.9830`**, **F1-macro = `0.9820`**, **ROC-AUC = `0.9986`**, CM `[[376, 12], [5, 607]]` |

### Training-Only and Grouped Cross-Validation (`classifier_retraining_metrics.json`)

| Protocol | Split Basis | Verified Result |
|---|---|---|
| 5-Fold `StratifiedKFold` | Training split (`n = 4,000`) | Accuracy **`0.9668 ± 0.0088`**; F1-weighted **`0.9668 ± 0.0088`** |
| 5-Fold `StratifiedGroupKFold` | Grouped by exact 11-feature profile (`0` overlap) | Accuracy **`0.9784 ± 0.0030`**; F1-macro **`0.9772 ± 0.0032`**; ROC-AUC **`0.9969 ± 0.0003`** |

### Exploratory Regression Baselines (`reports/model_validation/results/regression_results.json`)

| Candidate (`n_estimators=100` for tree models) | Train $R^2$ | Test $R^2$ | Test RMSE | Test MAE | 5-Fold Train CV $R^2$ |
|---|---:|---:|---:|---:|---:|
| `ExtraTreesRegressor` | `1.0000` | `0.9435` | `0.3129` | `0.2219` | `0.9249` |
| `RandomForestRegressor` | `0.9870` | `0.9160` | `0.3817` | `0.2726` | `0.8986` |
| `XGBRegressor` | `0.9667` | `0.9031` | `0.4099` | `0.3013` | `0.8891` |
| `HistGradientBoostingRegressor` | `0.9284` | `0.8854` | `0.4458` | `0.3391` | `0.8694` |
| `LinearRegression` | `0.7772` | `0.7898` | `0.6037` | `0.4709` | `0.7699` |
| `Ridge Regression` | `0.7768` | `0.7894` | `0.6044` | `0.4726` | `0.7696` |
| `DummyRegressor (mean)` | `0.0000` | `-0.00003` | `1.3169` | `1.1131` | `-0.0018` |

### Notebook and Benchmarking Status
- **Research Notebook:** `notebooks/CampusPulse_Complete_ML_Walkthrough.ipynb` reports `R² = 0.9455`, `RMSE = 0.3074`, `MAE = 0.2182` for its 12-feature regression fit (which includes `Stress_Level`) and `0.9830` held-out accuracy for its 11-feature classifier (`0.9724 ± 0.0031` grouped CV in `NOTEBOOK_ACCEPTANCE_REPORT.md`).
- **Formal Benchmarking Status:** The comparative framework in `experiments/model_benchmarking/` (checkpoint recovery, OOF scoring, fairness slicing, and selection logic) is implemented and verified only with mock/synthetic unit tests (`GATE_C2_NO_REAL_EXECUTION_CONFIRMATION.md`). Real comparative benchmarking across candidate algorithms has not been executed.

---

## Explainable AI

`src/campuspulse/ml/explainability.py` configures `shap.TreeExplainer` with `feature_perturbation="interventional"`, `model_output="raw"`, deterministic seed `42`, and `20` training-split background samples (`require_training_data=True` enforced on Page 4). Pairwise interactions (`compute_feature_interactions()`) explicitly return `{}` (`FEATURE_INTERACTIONS_SUPPORTED = False`).

**Important Limitation:** In the current implementation, `compute_global_importance()` evaluates `TreeExplainer` over `100` uniform synthetic `[0, 1)` vectors (`rng.rand`) rather than actual preprocessed student observations. As a result, the Page 4 feature-importance chart illustrates sensitivity under uniform synthetic perturbation rather than representative feature distributions across the real cohort.

---

## Responsible AI, Privacy, and Fairness

- **Aggregate-Only Endpoints:** `/predict/regression`, `/predict/classification`, and `/predict/batch` are omitted (`404`); no individual-level inference or student SHAP values are exposed.
- **Cohort Suppression ($k \ge 5$):** When `cohort_size < 5` or any category count inside a dimension is `< 5`, `api/main.py` suppresses that categorical distribution (`counts: null, percentages: null, suppressed: true`).
- **Query Governance & Whitelisting:** `POST /aggregate/stats` limits inputs to `6` approved dimensions, normalizes equivalent queries, bands cohort sizes, and enforces rolling rate limits and query budgets (`1000` queries / `3600s` default) via atomic Redis Lua scripts in production.
- **Privacy and Fairness Boundaries:**
  - These controls reduce disclosure risk in aggregate queries, but do **not** implement formal differential privacy or eliminate all theoretical inference risks.
  - Suppression in `api/main.py` applies independently **per dimension** (not cross-dimension complementary suppression across all dimensions of a query), and cohort-level `cohort_size` plus continuous hourly averages remain present in `POST /aggregate/stats` outputs even when `cohort_size < 5`.
  - Dashboard Page 4 computes demographic fairness slices (`n < 5` suppressed) across the full 5,000-row dataset rather than strictly the held-out test split.

---

## API Capabilities and Security

Implemented in `api/main.py` (`FastAPI`):

| Method | Route | Auth | Governance / Rate Limit | Purpose |
|---|---|---|---|---|
| `GET` | `/` | No | No | Service metadata, disclaimer, and endpoint index |
| `GET` | `/health` | No | No | Liveness check (`status`, `auth_enabled`) |
| `GET` | `/model-info` | No | No | Model manifest presence, SHA-256 checksums, and signature verification status |
| `POST` | `/aggregate/stats` | Conditional | Yes | Aggregate cohort distributions and rounded hourly means |

When `CAMPUSPULSE_ENV=production`, startup fails closed (`RuntimeError`) without bearer API keys (`CAMPUSPULSE_API_KEY` / `CAMPUSPULSE_API_KEYS`) or `CAMPUSPULSE_REDIS_URL`. Request handling enforces a `256 KiB` body limit, strict schema validation (`extra="forbid"`), CIDR-validated proxy headers (`CAMPUSPULSE_TRUSTED_PROXIES`), disabled-by-default CORS, and defensive HTTP headers (`nosniff`, `DENY`, `no-referrer`).

---

## Dashboard Experience

Launched via `dashboard/app.py`:

1. **Executive Overview (`page1_executive_overview.py`):** Cohort KPI summary, `Mental_Health_Score` distribution, and platform overview (no model binary dependency).
2. **Digital Behaviour Analytics (`page2_digital_behaviour.py`):** Usage hours, daily unlocks, platform breakdown, and usage purpose analytics (no model binary dependency).
3. **Lifestyle & Wellbeing (`page3_lifestyle_wellbeing.py`):** Sleep, study, physical activity, stress-level distributions, and associative correlation views (no model binary dependency).
4. **Explainability & Responsible AI (`page4_explainability.py`):** Verifies `models/artifact_manifest.json`, RSA-PSS `.sig`, and public key before loading `.joblib` pipelines; supports single-session lazy provisioning from GitHub Release `v1.0.0` via `scripts/provision_artifacts.py` and fails closed cleanly without runtime retraining if verified artifacts are unavailable.

---

## Technology Stack

Verified against `pyproject.toml`, `requirements.txt`, `.github/workflows/ci.yml`, and `render.yaml`:

- **Runtime:** Python `>=3.10` (`3.13` in CI, `3.13.2` on Render, `3.14.3` locally)
- **Data & Modeling:** `pandas==3.0.0`, `numpy==2.4.2`, `scipy==1.17.0`, `scikit-learn==1.9.0`, `xgboost==3.3.0`, `joblib==1.5.3`, `shap==0.54.1`
- **Backend & Security:** `fastapi==0.165.0`, `uvicorn==0.55.0`, `pydantic==2.14.4`, `httpx==0.28.1`, `cryptography==51.0.0`, `redis==5.0.1`
- **Dashboard & Testing:** `streamlit==1.67.0`, `plotly==7.2.0`, `matplotlib==3.10.8`, `seaborn==0.13.2`, `pytest>=8.0.0`

---

## Repository Structure

```text
CampusPulse-AI/
├── .env.example
├── .gitattributes
├── .github/workflows/ci.yml              # Python 3.13 + redis:7-alpine CI workflow
├── .gitignore
├── LICENSE                               # MIT License (code & documentation; on GitHub remote)
├── pyproject.toml                        # Package metadata (campuspulse-ai v1.0.0)
├── requirements.txt                      # Pinned runtime constraints (17 packages)
├── render.yaml                           # Render Web Service + Valkey Blueprint
├── README.md
├── RELEASE_CHECKLIST.md
├── RELEASE_NOTES_v1.0.0.md
├── api/
│   ├── __init__.py
│   └── main.py                           # Aggregate Analytics FastAPI backend
├── dashboard/
│   ├── app.py                            # Streamlit entry point & shared renderer
│   ├── page1_executive_overview.py
│   ├── page2_digital_behaviour.py
│   ├── page3_lifestyle_wellbeing.py
│   └── page4_explainability.py
├── data/
│   ├── README.md
│   └── raw/Student Social Media And Mental Health Impact.csv
├── docs/                                 # Architecture, API, data, deployment & RAI documentation
├── experiments/model_benchmarking/       # Unexecuted comparative benchmark framework & mock tests
├── models/
│   ├── artifact_manifest.json
│   ├── artifact_manifest.json.sig
│   └── artifact_manifest_public.pem
├── notebooks/
│   └── CampusPulse_Complete_ML_Walkthrough.ipynb
├── reports/                              # Validation, audit & retraining metrics reports
├── scripts/                              # Provisioning, signing, training & validation CLIs
├── src/campuspulse/                      # Core ML preprocessing, models, SHAP & artifact checks
└── tests/                                # API, provisioning, dashboard, ML & Redis test suites
```

---

## Installation and Local Execution

```bash
git clone https://github.com/RyadulSeam/CampusPulse-AI.git
cd CampusPulse-AI

python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS:        source .venv/bin/activate
pip install --upgrade pip
pip install -c requirements.txt -e ".[dev]"

# Download and cryptographically verify v1.0.0 .joblib artifacts:
python scripts/provision_artifacts.py --require-signature --public-key models/artifact_manifest_public.pem

# Run API (development defaults; auth optional without CAMPUSPULSE_ENV=production):
uvicorn api.main:app --host 127.0.0.1 --port 8000

# Run Streamlit dashboard:
streamlit run dashboard/app.py
```

For production testing (`CAMPUSPULSE_ENV=production`), configure `CAMPUSPULSE_API_KEY` (or `CAMPUSPULSE_API_KEYS`), `CAMPUSPULSE_REDIS_URL`, and `CAMPUSPULSE_ARTIFACT_MANIFEST_PUBLIC_KEY` from `.env.example` or environment variables without committing secrets.

---

## Testing and CI Evidence

- **Local Suite Command:** `python -m pytest tests/ -v -m "not release_artifacts"` (`14` Redis tests in `test_redis_governance.py` and `test_redis_rate_limit.py` require a local Redis server on port `6379`).
- **GitHub Actions CI (`.github/workflows/ci.yml`):** Provisions Python `3.13` and `redis:7-alpine` with `-c requirements.txt` and enforces zero skipped tests (`SKIPPED -eq 0`). Per [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md), CI run `47557440610` passed on commit `a9f2f46` (`221 passed, 3 deselected, 0 skipped`). Four commits (`1aef4e1` through `cc89c45`) followed that CI run, and `224` tests are currently collected across `tests/`.

---

## Deployment Architecture

- **Render Blueprint (`render.yaml`):** Configures `campuspulse-api` (`PYTHON_VERSION="3.13.2"`, `CAMPUSPULSE_ENV=production`, `CAMPUSPULSE_PROVISION_ARTIFACTS="true"`) paired with private-network `campuspulse-valkey` (`ipAllowList: []`, `maxmemoryPolicy: noeviction`). Free-tier Key Value storage is strictly in-memory, so rate-limit and query counters reset on datastore restart with no persistent SLA.
- **Streamlit Community Cloud (`docs/deployment/STREAMLIT_DEPLOYMENT.md`):** Configured for `dashboard/app.py` using `requirements.txt`, lazy Page 4 binary provisioning, and tracked CSV data. Note that configuration files define intended deployment topology, whereas [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) (`cc89c45`) recorded cloud deployment as not yet completed at release time.

---

## Model Artifact Integrity

Model binaries (`~125.6 MB` combined) are distributed through GitHub Release `v1.0.0` rather than Git history. `scripts/provision_artifacts.py` restricts non-loopback downloads to HTTPS with host allowlists, blocks untrusted redirects, caps artifact size at `256 MiB`, guards against symlinks/path traversal, verifies SHA-256 digests against `models/artifact_manifest.json`, and checks RSA-PSS signatures using `models/artifact_manifest_public.pem` and `models/artifact_manifest.json.sig` prior to atomic placement. On Windows checkouts, LF/CRLF normalization can alter `models/artifact_manifest.json` raw bytes relative to the Linux-signed manifest unless LF endings are preserved.

---

## Limitations and Future Roadmap

### Key Limitations
1. **Dataset Provenance & Realism:** Conflicting origin descriptions across repository docs, missing consent/IRB/third-party license documentation, and `10` negative `Physical_Activity_Hours` values (`min = -0.4`) restrict generalization beyond exploratory analytics.
2. **Notebook vs. Production Feature Divergence:** Notebook regression includes `Stress_Level` (`12` features), whereas the persisted production regressor excludes it (`11` features).
3. **SHAP & Fairness Scope:** `compute_global_importance()` evaluates `100` uniform random synthetic inputs rather than real student feature rows, and Page 4 demographic fairness evaluates all `5,000` rows rather than holdout test records only.
4. **Unexecuted Comparative Benchmarking:** `experiments/model_benchmarking/` contains validated structural infrastructure only; real comparative candidate execution remains pending.
5. **Privacy & Hosting Constraints:** API suppression operates per dimension (not cross-dimension) and retains cohort-level continuous means below $k = 5$; no differential privacy is provided; free Render Valkey lacks persistence; CI run `47557440610` precedes `cc89c45`; and Page 4 visual QA screenshots predate Stage 8 updates.

### Future Roadmap
1. Update `compute_global_importance()` to evaluate real preprocessed validation samples and restrict Page 4 fairness evaluation to held-out test records.
2. Standardize `.json` line endings cleanly in `.gitattributes` and run the comparative Phase 2 benchmark (`experiments/model_benchmarking/run_benchmark.py`) on real splits.
3. Reconcile dataset schema documentation, align notebook and production regression predictors, refresh visual QA screenshots, and verify CI on the latest commit.
4. Pair production deployments with persistent Redis/Valkey if restart-durable governance state is required.

---

## About the Author

**Ryadul Islam Seam**

**Logistics & Operations Analytics Consultant**

*Predictive Delivery Risk & Automated Power BI Dashboards for E-Commerce, Retail & Distribution | SQL • Python • DAX • ML*

CampusPulse AI applies end-to-end analytical engineering practices—schema validation, leakage-resistant modeling, explainability disclosure, automated dashboards, and audited API delivery—to student digital wellbeing research alongside consulting work in operational and supply-chain analytics.

---

## License and Dataset Acknowledgements

- **Software and Documentation:** Released under the MIT License. See [LICENSE](LICENSE).
- **Dataset Acknowledgements:** `data/raw/Student Social Media And Mental Health Impact.csv` is included per owner authorization for aggregate research and portfolio analytics; the MIT License applies to the codebase and documentation and does not imply third-party dataset licensing, consent documentation, or clinical validation.
