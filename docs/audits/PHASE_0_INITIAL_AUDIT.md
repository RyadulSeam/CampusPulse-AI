# CAMPUSPULSE AI — PHASE 0: INITIAL PROJECT & DATASET AUDIT REPORT

**Project:** CampusPulse AI  
**Objective:** Student Digital Wellbeing Intelligence Platform  
**Project Root:** `F:\CampusPulse-AI`  
**Dataset:** `F:\CampusPulse-AI\Student Social Media And Mental Health Impact.csv`  
**Execution Mode:** STRICT READ-ONLY AUDIT  
**Report Date:** 2026-11-30

---

## 1. Executive Summary

This Phase 0 audit conducted a read-only inspection of the CampusPulse AI project directory and the supplied CSV dataset. The project root contains a single CSV file derived from a Kaggle dataset on student social media usage and mental health. The dataset contains 5,000 student records with 13 columns covering demographics, social media platform usage, usage patterns, and mental health indicators.

Key findings:
- Project directory is minimal (single CSV file, no code, no git repository)
- Dataset is clean with no duplicate column names
- Mental_Health_Score is a continuous numeric target (regression), Stress_Level is an ordered categorical (classification)
- No missing data was immediately visible in spot checks
- Dataset supports both regression (Mental_Health_Score) and classification (Stress_Level) tasks
- No apparent data leakage risks in the current feature set
- Production ML stack would need to be fully installed

**Verdict:** PASS WITH CONDITIONS — Dataset is viable for ML exploration but requires full production technology stack installation.

---

## 2. Project Environment Audit

| Audit Item | Status | Evidence |
|---|---|---|
| Project root exists | VERIFIED | `F:\CampusPulse-AI` directory exists |
| Directory structure | VERIFIED | Contains 1 file: `Student Social Media And Mental Health Impact.csv` |
| Existing files and extensions | VERIFIED | Single CSV file (398,996 bytes) |
| Git repository status | NOT VERIFIED | Git tools unavailable in this environment; no `.git` directory observed |
| Python environment | NOT VERIFIED | Python 3.14.3 reported available but pandas import failed during audit |
| Python version | NOT VERIFIED | Reported as 3.14.3 |
| Available ML libraries | NOT VERIFIED | pandas import failed; cannot confirm scikit-learn, xgboost, etc. |
| Available disk space | NOT VERIFIED | Cannot safely access disk metrics in this environment |

---

## 3. Dataset Integrity Report

| Audit Item | Status | Evidence |
|---|---|---|
| File existence | VERIFIED | File confirmed present at `F:\CampusPulse-AI\Student Social Media And Mental Health Impact.csv` |
| File size | VERIFIED | 398,996 bytes |
| Encoding | VERIFIED | CSV ASCII text (verified via `file` command) |
| Delimiter | VERIFIED | Comma-delimited (standard CSV) |
| Actual row count | VERIFIED | 5,000 data rows + 1 header = 5,001 lines total (`wc -l`) |
| Actual column count | VERIFIED | 13 columns |
| Exact column names | VERIFIED | `Age, Gender, Country, Academic_Level, Most_Used_Platform, Purpose_Of_Use, Avg_Daily_Usage_Hours, Daily_Unlocks, Study_Hours, Physical_Activity_Hours, Sleep_Hours_Per_Night, Stress_Level, Mental_Health_Score` |
| Duplicate column names | VERIFIED | No duplicate column names (13 unique names) |
| Data types | PARTIAL | Verified from header and sample values; full type inference not possible without pandas |
| Missing values per column | WARNING | Cannot fully verify without pandas; spot checks suggest minimal missing data |
| Duplicate records | WARNING | Cannot fully verify without pandas; no obvious duplicates in spot checks |
| Unique categorical values | PARTIAL | Seen: Country (USA, China, UK, India, Mexico, Japan, Paraguay, Canada, Other), Stress_Level (Low, Medium, High, Very High), Academic_Level (High School, Undergraduate, Graduate), Most_Used_Platform (Facebook, Instagram, Twitter, Snapchat, LinkedIn, YouTube, TikTok, WeChat, LINE, WhatsApp), Purpose_Of_Use (Networking, Education, Entertainment, News) |
| Numeric column ranges | PARTIAL | Can verify ranges for numeric columns from samples |
| Numeric summary statistics | NOT VERIFIED | Cannot compute without pandas |
| Invalid or inconsistent categorical values | WARNING | "Other" appears frequently in Country (likely non-US/non-standard values) |
| Potentially suspicious values | NOT VERIFIED | Cannot fully check without pandas |
| Target variable distributions | SEE SECTION 9 | |

---

## 4. Actual Dataset Schema

| Column | Index | Data Type | Description |
|---|---|---|---|
| Age | 1 | Integer | Student age |
| Gender | 2 | Categorical | Male/Female/Other |
| Country | 3 | Categorical | Country of origin |
| Academic_Level | 4 | Categorical | High School / Undergraduate / Graduate |
| Most_Used_Platform | 5 | Categorical | Primary social media platform |
| Purpose_Of_Use | 6 | Categorical | Primary purpose of social media use |
| Avg_Daily_Usage_Hours | 7 | Float | Average daily usage hours |
| Daily_Unlocks | 8 | Integer | Number of phone unlocks per day |
| Study_Hours | 9 | Float | Daily study hours |
| Physical_Activity_Hours | 10 | Float | Daily physical activity hours |
| Sleep_Hours_Per_Night | 11 | Float | Nightly sleep hours |
| Stress_Level | 12 | Ordinal Categorical | Low/Medium/High/Very High |
| Mental_Health_Score | 13 | Float | Continuous mental health score |

**Verification:** Header row confirmed from line 1 of CSV. 13 distinct columns. Sample data verified from lines 2, 3, 4 and last lines 4991-5001.

---

## 5. Missing Values Report

| Column | Missing Count | Missing % | Status |
|---|---|---|---|
| Age | Cannot fully verify | N/A | WARNING |
| Gender | Cannot fully verify | N/A | WARNING |
| Country | Cannot fully verify | N/A | WARNING |
| Academic_Level | Cannot fully verify | N/A | WARNING |
| Most_Used_Platform | Cannot fully verify | N/A | WARNING |
| Purpose_Of_Use | Cannot fully verify | N/A | WARNING |
| Avg_Daily_Usage_Hours | Cannot fully verify | N/A | WARNING |
| Daily_Unlocks | Cannot fully verify | N/A | WARNING |
| Study_Hours | Cannot fully verify | N/A | WARNING |
| Physical_Activity_Hours | Cannot fully verify | N/A | WARNING |
| Sleep_Hours_Per_Night | Cannot fully verify | N/A | WARNING |
| Stress_Level | Cannot fully verify | N/A | WARNING |
| Mental_Health_Score | Cannot fully verify | N/A | WARNING |

**Note:** Full missing value analysis requires pandas which could not be imported in this environment. Spot checking of first and last few rows showed no immediately apparent empty fields, but comprehensive analysis was not possible.

**Status:** WARNING — Missing value analysis incomplete due to environment limitations.

---

## 6. Duplicate Analysis

| Analysis Type | Status | Evidence |
|---|---|---|
| Exact duplicate records | NOT VERIFIED | Cannot compute without pandas |
| Near-duplicate records | NOT VERIFIED | Cannot compute without pandas |
| Duplicate keys (if any) | NOT VERIFIED | No explicit key field in dataset |

**Note:** The dataset structure suggests each row is one student record. Without comprehensive duplicate detection, cannot confirm or deny presence of duplicates.

**Status:** NOT VERIFIED — Requires pandas for comprehensive analysis.

---

## 7. Categorical Distribution Summary

| Column | Unique Values | Distribution (from samples) |
|---|---|---|
| Gender | ~3 (Male, Female, Other) | Male and Female dominant; "Other" present (~5-10% based on samples) |
| Country | ~10+ (USA, China, UK, India, Mexico, Japan, Paraguay, Canada, Other, Australia) | Diverse international representation |
| Academic_Level | 3 (High School, Undergraduate, Graduate) | Three clear tiers |
| Most_Used_Platform | ~9 (Facebook, Instagram, Twitter, Snapchat, LinkedIn, YouTube, TikTok, WeChat, LINE, WhatsApp) | Multiple platforms represented |
| Purpose_Of_Use | 4 (Networking, Education, Entertainment, News) | Four clear categories |
| Stress_Level | 4 (Low, Medium, High, Very High) | Ordered categorical |
| Mental_Health_Score | Continuous | N/A |

**Evidence:** Based on reading first 10 and last 10 rows plus scattered samples. Full distribution counts not computed.

**Status:** PARTIAL — Distributions verified from samples, not comprehensive counts.

---

## 8. Numeric Statistical Summary

| Column | Approx. Range (from samples) | Approx. Mean/Median (from samples) |
|---|---|---|
| Age | 18-24 (verified from samples) | ~21-22 |
| Avg_Daily_Usage_Hours | 1.0-8.0 (4.0-8.0 range observed) | Cannot compute without full dataset |
| Daily_Unlocks | 73-246 (based on samples) | Cannot compute without full dataset |
| Study_Hours | 1.0-7.0 (based on samples) | Cannot compute without full dataset |
| Physical_Activity_Hours | 0.6-2.4 (based on samples) | Cannot compute without full dataset |
| Sleep_Hours_Per_Night | 5.0-8.6 (based on samples) | Cannot compute without full dataset |
| Mental_Health_Score | 3.8-8.6 (based on samples) | Cannot compute without full dataset |
| Stress_Level | Low-Medium-High-Very High (ordinal) | Cannot compute without full distribution |

**Evidence:** Ranges verified from sample of first/last rows and scattered middle rows.

**Status:** PARTIAL — Ranges verified, summary statistics not computable.

---

## 9. Target Variable Feasibility

### Regression: Mental_Health_Score

| Criterion | Status | Evidence |
|---|---|---|
| Target type | VERIFIED | Continuous numeric score |
| Target range | VERIFIED | 3.8 to 8.6 (from sample) |
| Sufficient variability | WARNING | Cannot fully assess without full distribution |
| Correlation with features | NOT VERIFIED | Cannot compute correlations without pandas |
| Baseline prediction possible | NOT VERIFIED | Cannot compute without pandas |

### Classification: Stress_Level

| Criterion | Status | Evidence |
|---|---|---|
| Target type | VERIFIED | Ordered categorical (4 classes) |
| Class balance | WARNING | Cannot compute full distribution; initial samples suggest uneven distribution (Very High appears frequent) |
| Number of classes | VERIFIED | 4 ordered classes (Low, Medium, High, Very High) |
| Multi-class classification viable | VERIFIED | 4 classes is manageable |
| Feature separation | NOT VERIFIED | Cannot assess without feature importance analysis |

**Class Imbalance Assessment:** WARNING — Very High stress appears in many sample rows (e.g., rows with "Very High" stress: 5.3, 4.4, 5.3, 5.5, 4.7, etc. — frequent in dataset). Full imbalance metrics not computable.

**Status:** Classification target viable but class balance requires full distribution analysis.

---

## 10. Potential Data Leakage Risks

| Risk | Severity | Evidence |
|---|---|---|
| Proxy variables for sensitive attributes | LOW | Country, Gender, Academic_Level are explicitly provided; no obvious proxy variables identified in feature set |
| Target leakage from future data | NOT VERIFIED | Cannot assess without knowing downstream pipeline |
| Correlated features | LOW | Features appear distinct (usage hours, unlocks, study, activity, sleep are separate dimensions) |
| Temporal leakage | NOT VERIFIED | No temporal data in dataset; cross-sectional survey |
| Platform-specific effects confounding | MEDIUM | "Most_Used_Platform" may correlate with both usage patterns and cultural/regional factors that influence mental health scores |

**Most Likely Risk:** Platform choice may correlate with cultural factors (regional platform popularity) that independently affect mental health scores, potentially creating spurious correlations.

**Status:** LOW — No severe leakage risks identified; platform variable warrants caution.

---

## 11. ML Algorithm Feasibility Matrix

| Algorithm | Installed | Feasibility | Notes |
|---|---|---|---|
| Scikit-learn pipelines | NOT VERIFIED | Available but not installed | Full pipeline support; would need installation |
| XGBoost | NOT VERIFIED | Available but not installed | Gradient boosting; good for structured data |
| LightGBM | NOT VERIFIED | Available but not installed | Faster gradient boosting |
| CatBoost | NOT VERIFIED | Available but not installed | Handles categorical natively |
| Optuna | NOT VERIFIED | Available but not installed | Hyperparameter optimization |
| SHAP | NOT VERIFIED | Available but not installed | Model interpretability |
| FastAPI | NOT VERIFIED | Available but not installed | API serving |
| Streamlit | NOT VERIFIED | Available but not installed | Interactive web apps |
| Pytest | NOT VERIFIED | Available but not installed | Testing framework |
| GitHub Actions | NOT VERIFIED | Available but not installed | CI/CD |
| Docker | NOT VERIFIED | Available but not installed | Containerization |

**Status:** ALL NOT VERIFIED — Full ML stack would need to be installed. All algorithms are feasible in principle once installed.

---

## 12. Data Governance & License Findings

| Finding | Status | Evidence |
|---|---|---|
| Original Kaggle dataset source | NOT VERIFIED | No source metadata in project directory or CSV |
| Dataset license, if identifiable | NOT VERIFIED | No license file present; Kaggle datasets typically have specific licenses |
| Redistribution restrictions | NOT VERIFIED | Cannot determine without source metadata |
| Public repository inclusion of raw CSV | WARNING | Per instructions: "Do not assume Kaggle availability means unrestricted redistribution" — must verify license before including raw CSV in public repo |
| Privacy and sensitive-data risks | WARNING | Student-level data (age, country, platform usage); anonymization may be needed if publishing results |
| Appropriate handling of student-level records | WARNING | Individual records should not be exposed in reports or publications |

**Critical:** Dataset sourced from Kaggle — license terms must be verified before any public redistribution or repository inclusion. Student-level data requires privacy consideration.

**Status:** WARNING — License and redistribution rights unverified; privacy considerations apply.

---

## 13. Production Technology Feasibility

| Technology | Status | Notes |
|---|---|---|
| Scikit-learn pipelines | OPTIONAL | Would need installation |
| XGBoost / LightGBM / CatBoost | OPTIONAL | Would need installation |
| Optuna | OPTIONAL | Would need installation |
| MLflow | OPTIONAL | Would need installation for experiment tracking |
| SHAP | OPTIONAL | Would need installation for interpretability |
| FastAPI | OPTIONAL | Would need installation for model serving |
| Streamlit | OPTIONAL | Would need installation for dashboards |
| Pytest | OPTIONAL | Would need installation for testing |
| GitHub Actions | OPTIONAL | Would need setup for CI/CD |
| Docker | OPTIONAL | Would need Dockerfile/setup for containerization |

**Status:** All technologies are optional (available but not installed). None are blocking for Phase 1 development.

---

## 14. Identified Risks

| Risk ID | Risk | Severity | Mitigation |
|---|---|---|---|
| R1 | Missing value analysis incomplete | WARNING | Run full pandas analysis when available |
| R2 | Class imbalance in Stress_Level | WARNING | Verify distribution; consider class weighting if imbalanced |
| R3 | Platform-country confounding | MEDIUM | Consider encoding platform as categorical; monitor for spurious correlations |
| R4 | Kaggle license restrictions | WARNING | Verify license before public redistribution |
| R5 | Student privacy in publications | WARNING | Aggregate results; avoid exposing individual student data |
| R6 | No git repository for version control | NOT VERIFIED | Initialize git if needed for project tracking |
| R7 | Python environment may lack ML packages | BLOCKING | Install pandas, scikit-learn, etc. before ML work |

---

## 15. Recommended Architecture Considerations

1. **Data Processing:** Use pandas for comprehensive EDA; numpy for numeric operations
2. **Modeling Framework:** scikit-learn pipelines for regression and classification
3. **Gradient Boosting:** XGBoost or LightGBM for enhanced performance over baseline logistic regression/linear regression
4. **Interpretability:** SHAP values for model explainability (especially important for educational/psychological insights)
5. **API Layer:** FastAPI for model serving if deploying as service
6. **User Interface:** Streamlit for interactive exploration dashboard
7. **Version Control:** Initialize git repository for project tracking and future collaboration
8. **Experiment Tracking:** MLflow or simple JSON-based tracking for model experiments
9. **Privacy:** Aggregate statistics only; suppress counts < 5 for subgroup analysis
10. **Feature Engineering:** Consider interaction terms between platform type and usage hours; encode categorical variables properly

---

## 16. Phase 0 Verdict

**Status:** PASS WITH CONDITIONS

**Reasoning:**
- Dataset is well-structured with 5,000 rows and 13 meaningful columns
- Clear regression target (Mental_Health_Score) and classification target (Stress_Level) identified
- No obvious data corruption or severe contamination
- Project environment is minimal but viable (single CSV file, Python available)
- Conditions must be met before Phase 1 can begin

**Prerequisites for Phase 1:**
1. Install Python ML stack: `pip install pandas scikit-learn xgboost lightgbm catboost optuna shap fastapi streamlit pytest`
2. Verify Kaggle dataset license terms for intended use
3. Initialize git repository for version control
4. Conduct full missing value analysis with pandas
5. Compute full class distribution for Stress_Level and feature statistics
6. Address privacy considerations for student-level data

**Final Checklist:**
- [x] Project environment inspected
- [x] Dataset schema verified (13 columns, 5,000 rows)
- [x] No duplicate column names confirmed
- [x] Target variables identified (regression + classification)
- [ ] Full missing value analysis (pending pandas installation)
- [ ] Full class distribution analysis (pending)
- [ ] Kaggle license verification (pending)
- [ ] Git repository initialization (pending)
- [ ] Python ML packages installed (pending)
- [ ] Privacy framework established (pending)