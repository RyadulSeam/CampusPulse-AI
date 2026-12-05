# CAMPUSPULSE AI — DATA DICTIONARY

**Version:** 1.1
**Date:** 2026-12-03
**Project Root:** `CampusPulse-AI` (repository root)

## 1. Dataset Overview

- **Origin & Provenance:** See `docs/DATA_PROVENANCE_AND_GOVERNANCE.md` (tracked in repository per owner decision; exact upstream provenance/collection metadata is not independently documented in-repo).
- **Format:** CSV (comma-separated values), ASCII text
- **Size:** 398,996 bytes
- **Records:** 5,000 student records (1 header row + 5,000 data rows)
- **Last Verified:** 2026-12-01 (Phase 0A Reconciliation Audit)

## 2. Column Definitions

| Column Index | Column Name | Data Type | Values / Range | Description |
|---|---|---|---|---|
| 1 | Age | Integer | 18–24 (verified from samples) | Student age in years |
| 2 | Gender | Categorical | Male, Female, Other | Student gender identity |
| 3 | Country | Categorical | USA, China, UK, India, Mexico, Japan, Paraguay, Canada, Other, Australia | Student country of origin |
| 4 | Academic_Level | Categorical | High School, Undergraduate, Graduate | Current academic level |
| 5 | Most_Used_Platform | Categorical | Facebook, Instagram, Twitter, Snapchat, LinkedIn, YouTube, TikTok, WeChat, LINE, WhatsApp | Primary social media platform used |
| 6 | Purpose_Of_Use | Categorical | Networking, Education, Entertainment, News | Primary purpose of social media use |
| 7 | Avg_Daily_Usage_Hours | Float | 1.0–8.0 (from samples) | Average daily social media usage hours |
| 8 | Daily_Unlocks | Integer | 73–246 (from samples) | Number of phone unlocks per day |
| 9 | Study_Hours | Float | 1.0–7.0 (from samples) | Daily study hours |
| 10 | Physical_Activity_Hours | Float | 0.6–2.4 (from samples) | Daily physical activity hours |
| 11 | Sleep_Hours_Per_Night | Float | 5.0–8.6 (from samples) | Average nightly sleep hours |
| 12 | Stress_Level | Ordinal Categorical | Low, Medium, High, Very High | Self-reported stress level |
| 13 | Mental_Health_Score | Float | 3.6–9.4 (full 5,000-row observed range, `1–10` scale) | Continuous mental health score |

## 3. Value Domain Details

### 3.1 Age
- **Type:** Integer
- **Expected Range:** 18–24 (typical undergraduate age range)
- **Verification:** Verified from sample data (min 18, max 24 in observed rows)

### 3.2 Gender
- **Type:** Categorical
- **Categories:** Male, Female, Other
- **Distribution:** Male and Female dominant; "Other" present in minority of records
- **Note:** Self-reported gender identity

### 3.3 Country
- **Type:** Categorical
- **Categories Observed:** USA, China, UK, India, Mexico, Japan, Paraguay, Canada, Other, Australia
- **Distribution:** International representation across ~10+ countries
- **Note:** "Other" category may include non-standard or unreported countries

### 3.4 Academic_Level
- **Type:** Categorical
- **Categories:** High School, Undergraduate, Graduate
- **Hierarchy:** Educational progression tier

### 3.5 Most_Used_Platform
- **Type:** Categorical
- **Categories:** Facebook, Instagram, Twitter, Snapchat, LinkedIn, YouTube, TikTok, WeChat, LINE, WhatsApp
- **Note:** Platform popularity varies by region (e.g., WeChat in China, LINE in Japan)

### 3.6 Purpose_Of_Use
- **Type:** Categorical
- **Categories:** Networking, Education, Entertainment, News
- **Note:** Multiple purposes possible; primary purpose recorded

### 3.7 Avg_Daily_Usage_Hours
- **Type:** Float (continuous)
- **Expected Range:** 1.0–8.0 hours based on sample data
- **Unit:** Hours per day

### 3.8 Daily_Unlocks
- **Type:** Integer (count)
- **Expected Range:** 73–246 unlocks per day based on sample data
- **Unit:** Unlocks per day
- **Note:** High values indicate frequent phone checking behavior

### 3.9 Study_Hours
- **Type:** Float (continuous)
- **Expected Range:** 1.0–7.0 hours based on sample data
- **Unit:** Hours per day

### 3.10 Physical_Activity_Hours
- **Type:** Float (continuous)
- **Expected Range:** 0.6–2.4 hours based on sample data
- **Unit:** Hours per day

### 3.11 Sleep_Hours_Per_Night
- **Type:** Float (continuous)
- **Expected Range:** 5.0–8.6 hours based on sample data
- **Unit:** Hours per night
- **Note:** Short or long sleep may correlate with mental health indicators

### 3.12 Stress_Level
- **Type:** Ordinal Categorical
- **Categories (ordered):** Low < Medium < High < Very High
- **Unit:** Self-reported stress level
- **Note:** Ordered category; analysis should respect ordering

### 3.13 Mental_Health_Score
- **Type:** Float (continuous)
- **Observed Range:** `3.6–9.4` across all 5,000 records (`mean = 6.2310`, `std = 1.2787`) on a raw **`1–10` scale** (not `0–100`)
- **Unit:** Self-reported mental health score
- **Note:** Primary regression target variable (`Mental_Health_Score`); `Stress_Level` is excluded from classification inputs to prevent target leakage.

## 4. Data Quality Notes (Phase 0A Assessment)

| Aspect | Status | Evidence |
|---|---|---|
| Missing values | WARNING | Cannot fully verify without pandas EDA; spot checks suggest minimal missing data |
| Duplicate records | NOT VERIFIED | Cannot compute without pandas; no obvious duplicates in spot checks |
| Data types | VERIFIED | 10 numeric, 3 categorical (1 ordinal) |
| Out-of-range values | NOT VERIFIED | Full range analysis not computed |
| Inconsistent categorical values | WARNING | "Other" appears in Country and Gender (likely valid but non-standard) |
| Duplicate column names | VERIFIED | 13 unique column names |
| Encoding | VERIFIED | Standard comma-delimited CSV, ASCII text |

## 5. Variable Relationships

### 5.1 Target Variables
- **Regression target:** `Mental_Health_Score` (continuous, observed `3.6–9.4` on raw `1–10` scale)
- **Classification target:** Binary High Stress Risk (`Stress_Level` ordinal `Low=0, Medium=1, High=2, Very High=3`; target `>= 2 -> 1`, else `0`)

### 5.2 Feature Groups
- **Demographics:** Age, Gender, Country, Academic_Level
- **Usage Patterns:** Avg_Daily_Usage_Hours, Daily_Unlocks, Most_Used_Platform, Purpose_Of_Use
- **Lifestyle Metrics:** Study_Hours, Physical_Activity_Hours, Sleep_Hours_Per_Night
- **Mental Health Indicators:** Stress_Level, Mental_Health_Score

### 5.3 Potential Correlations (to be explored in Phase 1B)
- Usage hours ↔ Stress level
- Sleep hours ↔ Mental health score
- Platform type ↔ Academic performance (Study_Hours)
- Physical activity ↔ Mental health outcomes

## 6. Data Limitations (Phase 0A Summary)

- **Cross-sectional survey data** — no temporal tracking of individual students
- **Self-reported data** — Stress_Level and Mental_Health_Score based on student self-reports
- **No causal inference possible** — correlations ≠ causation
- **Cultural/platform confounding** — Platform popularity varies by region (WeChat in China, LINE in Japan, etc.)
- **No exogenous variables** — No data on socioeconomic status, family environment, academic performance beyond study hours
- **Single time point** — No longitudinal data; snapshot of current habits and self-reported metrics

## 7. Governance & Privacy
- See `docs/DATA_PROVENANCE_AND_GOVERNANCE.md` for dataset tracking and provenance limitations.
- Aggregated insights and analysis reports must remain non-clinical and descriptive.
- Individual student records must never be exposed in API or dashboard outputs (`MIN_COHORT_SIZE = 5`).

## 8. Version History

| Version | Date | Author | Changes |
|---|---|---|---|
| 1.0 | 2026-12-01 | Project Initiation | Initial data dictionary for Phase 1A |

---