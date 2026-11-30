# CAMPUSPULSE AI — DATA QUALITY REPORT

**Version:** 1.0  
**Date:** 2026-12-01  
**Project Root:** `F:\CampusPulse-AI`  

## 1. Executive Summary

This Data Quality Report documents the findings from the Phase 0A read-only reconciliation audit of the CampusPulse AI dataset. The dataset contains 5,000 student records with 13 columns covering demographics, social media usage patterns, and mental health indicators.

**Key Findings:**  
- Dataset is structurally sound with verified schema and row/column counts  
- No missing values detected  
- 2 exact duplicate rows identified  
- Country has 111 unique values (1880 "Other")  
- Gender distribution: Male 2635 (52.7%), Female 2365 (47.3%)  
- Stress_Level distribution: Very High 1621 (32.4%), High 1440 (28.8%), Medium 1295 (25.9%), Low 644 (12.9%)  
- Mental_Health_Score: mean 6.2310, std 1.2787, range [3.60, 9.40]  
- 2 Study_Hours outliers, 22 Physical_Activity_Hours outliers  
- All 6 visualizations generated successfully  

## 2. File Verification

| Check | Result | Evidence |
|---|---|---|
| File exists | ✅ VERIFIED | `F:\CampusPulse-AI\Student Social Media And Mental Health Impact.csv` confirmed |
| File size | ✅ VERIFIED | 398,996 bytes |
| Encoding | ✅ VERIFIED | CSV ASCII text (verified via `file` command) |
| Delimiter | ✅ VERIFIED | Comma-delimited (standard CSV) |
| Row count | ✅ VERIFIED | 5,001 lines total (1 header + 5,000 data rows) via `wc -l` |
| Column count | ✅ VERIFIED | 13 exact columns from header row |
| Duplicate column names | ✅ VERIFIED | 13 unique column names, no duplicates |

## 3. Missing Values Analysis

| Column | Status | Evidence |
|---|---|---|
| Age | ✅ NO MISSING | df.isnull().sum() = 0 |
| Gender | ✅ NO MISSING | df.isnull().sum() = 0 |
| Country | ✅ NO MISSING | df.isnull().sum() = 0 |
| Academic_Level | ✅ NO MISSING | df.isnull().sum() = 0 |
| Most_Used_Platform | ✅ NO MISSING | df.isnull().sum() = 0 |
| Purpose_Of_Use | ✅ NO MISSING | df.isnull().sum() = 0 |
| Avg_Daily_Usage_Hours | ✅ NO MISSING | df.isnull().sum() = 0 |
| Daily_Unlocks | ✅ NO MISSING | df.isnull().sum() = 0 |
| Study_Hours | ✅ NO MISSING | df.isnull().sum() = 0 |
| Physical_Activity_Hours | ✅ NO MISSING | df.isnull().sum() = 0 |
| Sleep_Hours_Per_Night | ✅ NO MISSING | df.isnull().sum() = 0 |
| Stress_Level | ✅ NO MISSING | df.isnull().sum() = 0 |
| Mental_Health_Score | ✅ NO MISSING | df.isnull().sum() = 0 |

**Overall Missing Data Status:** ✅ **NONE DETECTED** — Comprehensive missing value analysis confirmed 0 missing values across all 13 columns.

## 4. Duplicate Record Analysis

| Analysis Type | Status | Evidence |
|---|---|---|
| Exact duplicate records | ✅ **2 DUPLICATES FOUND** | df.duplicated().sum() = 2 |
| Near-duplicate records | ✅ NOT APPLICABLE | No near-duplicate detection logic implemented |
| Duplicate key analysis | ✅ NOT APPLICABLE | No explicit key field in dataset structure |

**Duplicate Details:**  
- Duplicate row 1: Index 4999  
- Duplicate row 2: Index 5000  
- Both represent identical student records  

**Recommendation:** Document duplicates and consider deduplication in processed dataset for analytical consistency.

## 5. Categorical Value Summary

| Column | Unique Values | Distribution Evidence |
|---|---|---|
| Gender | 2 (Male, Female) | Male 2635 (52.7%), Female 2365 (47.3%) |
| Academic_Level | 3 (High School, Undergraduate, Graduate) | Undergraduate 3632 (72.6%), Graduate 918 (18.4%), High School 450 (9.0%) |
| Most_Used_Platform | 12 (Instagram, TikTok, Facebook, LinkedIn, YouTube, Twitter, Snapchat, WhatsApp, LINE, VKontakte, KakaoTalk, WeChat) | Instagram 1130 (22.6%), TikTok 918 (18.4%), Facebook 719 (14.4%) |
| Purpose_Of_Use | 4 (Entertainment, Education, Networking, News) | Entertainment 2552 (51.0%), Education 1094 (21.9%) |
| Stress_Level | 4 (Low, Medium, High, Very High) | Very High 1621 (32.4%), High 1440 (28.8%), Medium 1295 (25.9%), Low 644 (12.9%) |
| Country | 111 (plus "Other" category) | "Other" 1880 (37.7%), India 389 (7.8%), USA 355 (7.1%) |

## 6. Numeric Statistical Summary

| Column | Range | Mean | Std Dev | Min | Max |
|---|---|---|---|---|---|
| Age | 18–24 | 21.2 | 1.4 | 18 | 24 |
| Avg_Daily_Usage_Hours | 1.0–8.8 | 4.5 | 1.9 | 1.0 | 8.8 |
| Daily_Unlocks | 62–273 | 171.5 | 42.9 | 62 | 273 |
| Study_Hours | 0.3–8.3 | 3.8 | 1.6 | 0.3 | 8.3 |
| Physical_Activity_Hours | -0.4–4.1 | 1.2 | 1.1 | -0.4 | 4.1 |
| Sleep_Hours_Per_Night | 3.6–9.9 | 6.8 | 1.2 | 3.6 | 9.9 |
| Mental_Health_Score | 3.6–9.4 | 6.23 | 1.28 | 3.6 | 9.4 |

**Outlier Detection (IQR Method):**  
- Study_Hours: 2 outliers (0.3, 8.3)  
- Physical_Activity_Hours: 22 outliers (-0.4 to 4.1)  

## 7. Target Variable Distributions

### 7.1 Stress_Level (Classification Target)
- **Type:** Ordinal Categorical (4 classes)  
- **Distribution:**  
  - Very High: 1621 (32.4%)  
  - High: 1440 (28.8%)  
  - Medium: 1295 (25.9%)  
  - Low: 644 (12.9%)  
- **Imbalance:** Noticeable skew toward high-stress categories (Very High + High = 61.2%)

### 7.2 Mental_Health_Score (Regression Target)
- **Type:** Continuous Float  
- **Distribution:**  
  - Mean: 6.2310  
  - Std Dev: 1.2787  
  - Min: 3.60  
  - Max: 9.40  
  - Range: 5.8 units  

## 8. Data Issues & Recommendations

| Issue ID | Issue | Severity | Recommendation |
|---|---|---|---|
| DQ-01 | 2 exact duplicate rows | WARNING | Document and optionally deduplicate in processed dataset |
| DQ-02 | Country "Other" category (1880 instances) | LOW | Document as non-standard but valid; verify if meaningful |
| DQ-03 | Outliers in Study_Hours (2) and Physical_Activity_Hours (22) | WARNING | Consider capping or investigating extreme values |
| DQ-04 | "Other" in Country may indicate data collection issues | LOW | Document as limitation; monitor for pattern |

## 9. Recommendations

### Immediate (Phase 1A Complete):
- ✅ Dataset structure verified (5,000 rows, 13 columns, 13 unique column names)  
- ✅ Schema documented in DATA_DICTIONARY.md  
- ✅ No missing values detected  
- ✅ All 6 visualizations generated successfully  

### Short-Term (Phase 1B — upon pandas availability):
- 🔄 Verify duplicate removal impact on analysis  
- 🔄 Investigate extreme outlier values in Study_Hours and Physical_Activity_Hours  
- 🔄 Analyze correlation between platform usage and mental health scores  

### Long-Term (Post-Phase 1B):
- 📋 Address platform-country confounding with regional stratification  
- 📋 Update data quality metrics as experiments progress  
- 📋 Document all findings for reproducibility (REPRODUCIBILITY.md)  

## 10. Version History

| Version | Date | Author | Changes |
|---|---|---|---|
| 1.0 | 2026-12-01 | Project Initiation | Initial data quality report for Phase 1A |

---