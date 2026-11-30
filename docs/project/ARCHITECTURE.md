# CAMPUSPULSE AI — ARCHITECTURE DOCUMENT

**Version:** 1.0  
**Date:** 2026-12-01  
**Project Root:** `F:\CampusPulse-AI`  

## 1. System Architecture Overview

```
                    +----------------------+
                    |   Dataset (CSV, 5K)  |
                    |  Student Social      |
                    |  Media And Mental    |
                    |  Health Impact.csv   |
                    +----------+-----------+
                               |
                               v
 +----------------------+     +----------------------+     +----------------------+
 |  Data Processing     |     |  Model Training      |     |  Experiment &        |
 |  (Pandas, NumPy)     |     |  (Scikit-learn,     |     |  Tracking (CSV)      |
 |                      |     |   XGBoost, etc.)     |     |                      |
 +----------+-----------+     +-----------+-----------+ +----------+-----------+
            |                           |                   |
            |                   Cross-val            Aggregated
            |                   Results              Insights
            v                   v                      v
 +----------------------+     +----------------------+     +----------------------+
 |  Visualization       |     |  Model Documentation |     |  Experiment Registry |
 |  (Matplotlib,       |     |  (14-section template)|     |  (experiment_registry |
 |   Seaborn, Plotly)  |     |  per Mandatory Policy)|     |   CSV with columns)    |
 +----------+-----------+     +----------------------+     +----------------------+
            |                           |
            |                           v
            +----------------------+  Responsible AI
            |  Governance &       |  Framework:
            |  Reporting          |  - No clinical claims
            +----------------------|  - Aggregate insights
                                   - Privacy preserved
                                   - Reproducible results

## 2. Component Diagram

### 2.1 Data Layer
- **Source:** Kaggle dataset — `Student Social Media And Mental Health Impact.csv`
- **Format:** Comma-separated values (CSV), ASCII text
- **Size:** 398,996 bytes, 5,001 lines (1 header + 5,000 data rows)
- **Columns:** 13 columns covering demographics, social media usage, and mental health indicators
- **Location:** `F:\CampusPulse-AI\Student Social Media And Mental Health Impact.csv`

### 2.2 Processing Layer
- **Primary Tool:** Python 3.14.3 with pandas 3.0.0
- **Secondary Tools:** numpy 2.4.2, scipy 1.17.0
- **Operations:**
  - Data loading and validation
  - Missing value analysis
  - Categorical encoding
  - Feature scaling/normalization
  - Train/test split
  - Cross-validation

### 2.3 Modeling Layer
- **Algorithms (Phase 1B Baseline):**
  - Regression: LinearRegression, Ridge, Lasso, ElasticNet, DecisionTreeRegressor, RandomForestRegressor, XGBoost
  - Classification: LogisticRegression, DecisionTreeClassifier, RandomForestClassifier, XGBoost, SVC, GaussianNB
  - Clustering: KMeans, Agglomerative Clustering (unsupervised exploration only)

- **Validation Strategy:**
  - Train/test split (stratified for classification)
  - k-fold cross-validation (k=5 default)
  - Metrics: R² for regression, accuracy/f1/roc_auc for classification

### 2.4 Documentation Layer
- **Project Charter:** `docs/project/PROJECT_CHARTER.md`
- **Architecture Document:** `docs/project/ARCHITECTURE.md`
- **Data Dictionary:** `docs/data/DATA_DICTIONARY.md`
- **Data Quality Report:** `docs/data/DATA_QUALITY_REPORT.md`
- **Data Limitations:** `docs/data/DATA_LIMITATIONS.md`
- **Model Documentation Templates:** `docs/models/MODEL_DOCUMENTATION_TEMPLATE.md`
- **Model Selection Strategy:** `docs/models/MODEL_SELECTION_STRATEGY.md`
- **Algorithm Feasibility Matrix:** `docs/models/ALGORITHM_FEASIBILITY_MATRIX.md`
- **Regression Model Analysis:** `docs/models/REGRESSION_MODEL_ANALYSIS.md`
- **Classification Model Analysis:** `docs/models/CLASSIFICATION_MODEL_ANALYSIS.md`
- **Clustering Model Analysis:** `docs/models/CLUSTERING_MODEL_ANALYSIS.md`
- **Model Decision Log:** `docs/models/MODEL_DECISION_LOG.md`
- **Experiment Protocol:** `docs/experiments/EXPERIMENT_PROTOCOL.md`
- **Experiment Tracking:** `docs/experiments/EXPERIMENT_TRACKING.md`
- **Reproducibility Doc:** `docs/experiments/REPRODUCIBILITY.md`
- **Experiment Registry CSV:** `docs/experiments/experiment_registry.csv`
- **Responsible AI Doc:** `docs/governance/RESPONSIBLE_AI.md`
- **Data Governance Doc:** `docs/governance/DATA_GOVERNANCE.md`
- **Model Card Template:** `docs/governance/MODEL_CARD_TEMPLATE.md`
- **Environment Audit:** `docs/environment/ENVIRONMENT_AUDIT.md`
- **Dependency Inventory:** `docs/environment/DEPENDENCY_INVENTORY.md`
- **Dependency Compatibility:** `docs/environment/DEPENDENCY_COMPATIBILITY.md`
- **Installation Log:** `docs/environment/INSTALLATION_LOG.md`

### 2.5 Governance Layer
- **Responsible AI Framework:** `docs/governance/RESPONSIBLE_AI.md`
- **Data Governance:** `docs/governance/DATA_GOVERNANCE.md`
- **Model Cards:** Per-model documentation for transparency

### 2.6 Environment Layer
- **Python Interpreter:** 3.14.3 global (not venv)
- **Site-packages:** `C:\Users\User\AppData\Local\Programs\Python\Python314\Lib\site-packages`
- **All package versions:** Documented in DEPENDENCY_AUDIT.md
- **No virtual environment** — global interpreter used per Mandatory Dependency Reuse Policy

## 3. Data Flow Diagram

```
Dataset CSV
      |
  (Load & Validate)
      |
  Feature Engineering
  (Encoding, Scaling, Selection)
      |
  Train/Test Split
      |
  Model Training (per algorithm template)
      |
  Validation & Metrics
      |
  Cross-Validation Results
      |
  Model Documentation (14-section template)
      |
  Experiment Registry Update
      |
  Aggregated Insights Only
      |
  Responsible AI Compliance Check
      |
  Final Report (no individual student data)
```

## 4. Technology Stack

| Layer | Technology | Version | Status |
|---|---|---|---|
| Interpreter | Python | 3.14.3 | ✅ Global, verified |
| Numerical | numpy | 2.4.2 | ✅ Installed, reused |
| Dataframe | pandas | 3.0.0 | ✅ Installed, reused |
| SciPy | scipy | 1.17.0 | ✅ Installed, reused |
| ML Classical | scikit-learn | 1.9.0 | ✅ Installed, reused |
| Gradient Boosting | xgboost | 3.3.0 | ✅ Installed, reused |
| Visualization | matplotlib | 3.10.8 | ✅ Installed, reused |
| Statistical | seaborn | 0.13.2 | ✅ Installed, reused |
| Testing | pytest | 8.4.2 | ✅ Installed, reused |
| Data Validation | pydantic | 2.14.4 | ✅ Installed, reused |
| Automation | joblib | 1.5.3 | ✅ Installed, reused |

## 5. Reproducibility Strategy

### 5.1 Environment Reproducibility
- Python 3.14.3 global interpreter
- All package versions documented in DEPENDENCY_AUDIT.md
- No virtual environment — all packages in global site-packages
- Reproducibility verified via import tests (Phase 0A)

### 5.2 Data Reproducibility
- Dataset checksum: SHA256 of `F:\CampusPulse-AI\Student Social Media And Mental Health Impact.csv`
- Dataset version: Original Kaggle source (not stored locally; checksum ensures integrity)
- CSV file preserved as-found (no modifications per Phase 0A read-only audit)

### 5.3 Experiment Reproducibility
- Random seeds documented per experiment (recorded in experiment_registry.csv)
- Feature set versions tracked per experiment
- Preprocessing versions tracked per experiment
- Train/test split strategy documented per experiment
- Code versions tracked (Git will be initialized when ready)

### 5.4 Model Reproducibility
- Model configuration (hyperparameters, random_state) documented per Mandatory ML Engineering Documentation Policy
- Training duration recorded per experiment
- Evaluation metrics recorded per experiment
- Cross-validation results recorded per experiment

## 6. Security & Privacy Architecture

### 5.1 Data Privacy
- **No individual student records** exposed in any documentation or output
- **All analyses performed at aggregate level only**
- **Demographic subgroup analysis** reported with counts suppressed < 5
- **No clinical diagnosis** or screening claims

### 5.2 Proxy Variable Risks
- **Most_Used_Platform** may correlate with cultural/regional factors
- **Country** may proxy for socioeconomic factors
- **Analysis limitations** explicitly documented in DATA_LIMITATIONS.md
- **No causal claims** about platform usage → mental health outcomes

### 5.3 Output Sanitization
- All statistical reports aggregate to count/bin levels
- No row-level student data in any artifact
- Subgroup sizes < 5 suppressed or reported as "few students"
- All figures and tables based on aggregated statistics

## 7. Responsible AI Compliance

| Principle | Compliance Status | Documentation |
|---|---|---|
| No clinical diagnosis | ✅ Compliant | RESPONSIBLE_AI.md |
| No individual screening | ✅ Compliant | RESPONSIBLE_AI.md |
| No institutional decisions about individuals | ✅ Compliant | RESPONSIBLE_AI.md |
| No unsupported causal claims | ✅ Compliant | RESPONSIBLE_AI.md, DATA_LIMITATIONS.md |
| No individual student exposure | ✅ Compliant | DATA_LIMITATIONS.md, MODEL_CARD_TEMPLATE.md |
| Demographic subgroup evaluation | ✅ Planned | RESPONSIBLE_AI.md |
| Privacy preservation | ✅ Compliant | DATA_GOVERNANCE.md |
| Reproducible results | ✅ Compliant | REPRODUCIBILITY.md |

## 8. Version History

| Version | Date | Author | Changes |
|---|---|---|---|
| 1.0 | 2026-12-01 | Project Initiation | Initial architecture established for Phase 1A |

---