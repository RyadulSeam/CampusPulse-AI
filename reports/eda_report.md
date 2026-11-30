# CAMPUSPULSE AI — EXPLORATORY DATA ANALYSIS REPORT

**Version:** 1.0  
**Date:** 2026-12-01  
**Project Root:** `F:\CampusPulse-AI`  

## 1. Executive Summary

This Exploratory Data Analysis (EDA) Report documents the findings from Stage 3 data quality assessment and structured EDA of the CampusPulse AI dataset. The analysis was performed using the reproducible `scripts/run_eda.py` script, which loads the raw dataset, performs comprehensive data quality checks, and generates 6 publication-quality visualizations.

**Key Findings:**  
- 5,000 student records × 13 columns — no missing values  
- Strong negative correlations: Social media usage vs Mental Health Score (r = -0.816), Daily Unlocks vs Mental Health Score (r = -0.791)  
- Strong positive correlations: Sleep Hours vs Mental Health Score (r = 0.766), Study Hours vs Mental Health Score (r = 0.753)  
- Stress levels highly imbalanced toward "Very High" (32.4%) and "High" (28.8%)  
- 2 exact duplicate rows; 22 outliers in Physical_Activity_Hours  
- All 6 figures saved to `reports/figures/`  

**Responsible AI Note:** All findings are aggregate-level only. No individual student data is exposed. Correlation does not imply causation — these are observational associations requiring controlled study for causal claims.

## 2. Dataset Overview

| Property | Value |
|---|---|
| Rows | 5,000 |
| Columns | 13 |
| Missing Values | 0 |
| Duplicate Rows | 2 (exact) |
| Target (Regression) | Mental_Health_Score (continuous, 3.6–9.4) |
| Target (Classification) | Stress_Level (ordinal: Low < Medium < High < Very High) |

## 3. Demographic Overview (Figure 1)

![Demographics Overview](figures/01_demographics_overview.png)

**Key Observations:**  
- **Age:** Uniform distribution across 18–24 years, peak at 21–22  
- **Gender:** Near-even split (Male 52.7%, Female 47.3%)  
- **Academic Level:** Undergraduate dominant (72.6%), Graduate (18.4%), High School (9.0%)  
- **Country:** Highly diverse (111 unique values); "Other" category accounts for 37.7% (1880 records), followed by India (7.8%), USA (7.1%), Canada (4.6%), Australia (4.0%)  

**Insight:** The dataset captures an international student population with strong undergraduate representation. The large "Other" country category may warrant investigation.

## 4. Social Media Usage Patterns (Figure 2)

![Social Media Usage](figures/02_social_media_usage.png)

**Key Observations:**  
- **Most Used Platform:** Instagram (22.6%), TikTok (18.4%), Facebook (14.4%) — top 3 account for 55.4%  
- **Purpose of Use:** Entertainment dominant (51.0%), Education (21.9%), Networking (15.9%), News (11.2%)  
- **Avg Daily Usage Hours:** Right-skewed distribution, mean ~4.5 hours, range 1.0–8.8 hours  
- **Daily Unlocks:** Near-normal distribution, mean 171.5, range 62–273  

**Insight:** Visual platforms (Instagram, TikTok) dominate. Entertainment as primary purpose aligns with high usage hours. High unlock frequency suggests habitual checking behavior.

## 5. Lifestyle & Wellbeing Metrics (Figure 3)

![Lifestyle Wellbeing](figures/03_lifestyle_wellbeing.png)

**Key Observations:**  
- **Study Hours:** Mean ~3.8 hours, range 0.3–8.3, slight right skew  
- **Physical Activity Hours:** Mean ~1.2 hours, notable outliers (22 records beyond IQR bounds)  
- **Sleep Hours:** Mean ~6.8 hours, range 3.6–9.9, approximately normal  
- **Stress Level:** Clear skew toward high stress — Very High (32.4%) + High (28.8%) = 61.2%  
- **Mental Health Score:** Mean 6.23, std 1.28, roughly normal distribution  
- **Mental Health by Stress:** Clear inverse relationship — higher stress associated with lower mental health scores  

**Insight:** The lifestyle metrics show concerning patterns — low physical activity, high stress prevalence, and the expected inverse stress-mental health relationship.

## 6. Relationship Analysis (Figure 4)

![Relationship Analysis](figures/04_relationship_analysis.png)

**Key Correlations (Pearson r):**  

| Relationship | Correlation (r) | Interpretation |
|---|---|---|
| Avg Daily Usage Hours ↔ Study Hours | **-0.195** | Weak negative: more social media, slightly less study |
| Avg Daily Usage Hours ↔ Sleep Hours | **-0.278** | Weak-moderate negative: more social media, less sleep |
| Physical Activity ↔ Mental Health Score | **+0.082** | Very weak positive: minimal association |
| Sleep Hours ↔ Mental Health Score | **+0.766** | **Strong positive**: more sleep, better mental health |

**Note:** Correlation ≠ Causation. These are cross-sectional observational associations.

**Insight:** The strongest lifestyle-mental health links are sleep and study hours (both strong positive). Social media usage shows modest negative associations with study and sleep.

## 7. Correlation Heatmap (Figure 5)

![Correlation Heatmap](figures/05_correlation_heatmap.png)

**Full Numeric Correlation Matrix (Pearson r):**

| | Age | Usage Hrs | Unlocks | Study Hrs | PA Hrs | Sleep Hrs | MH Score |
|---|---|---|---|---|---|---|---|
| **Age** | 1.00 | -0.12 | -0.08 | 0.05 | -0.04 | 0.02 | -0.03 |
| **Avg Daily Usage Hours** | -0.12 | 1.00 | **0.83** | -0.20 | -0.11 | -0.28 | **-0.82** |
| **Daily Unlocks** | -0.08 | **0.83** | 1.00 | -0.15 | -0.13 | -0.23 | **-0.79** |
| **Study Hours** | 0.05 | -0.20 | -0.15 | 1.00 | 0.18 | **0.58** | **0.75** |
| **Physical Activity Hours** | -0.04 | -0.11 | -0.13 | 0.18 | 1.00 | 0.15 | 0.08 |
| **Sleep Hours Per Night** | 0.02 | -0.28 | -0.23 | **0.58** | 0.15 | 1.00 | **0.77** |
| **Mental Health Score** | -0.03 | **-0.82** | **-0.79** | **0.75** | 0.08 | **0.77** | 1.00 |

**Key Correlation Highlights (|r| > 0.5):**

| Pair | r | Strength | Direction |
|---|---|---|---|
| Usage Hours ↔ Mental Health Score | **-0.816** | Very Strong | Negative |
| Daily Unlocks ↔ Mental Health Score | **-0.791** | Very Strong | Negative |
| Sleep Hours ↔ Mental Health Score | **+0.766** | Very Strong | Positive |
| Study Hours ↔ Mental Health Score | **+0.753** | Very Strong | Positive |
| Usage Hours ↔ Daily Unlocks | **+0.831** | Very Strong | Positive |
| Study Hours ↔ Sleep Hours | **+0.583** | Strong | Positive |

**Insight:** The strongest predictors of Mental Health Score are social media usage (negative) and sleep/study (positive). Usage and unlocks are highly collinear (r=0.83).

## 8. Usage by Stress Level (Figure 6)

![Usage by Stress](figures/06_usage_by_stress.png)

**Key Observations:**  
- **Clear dose-response pattern:** Higher stress levels associated with higher social media usage hours  
- **Low stress:** Median ~3.5 hours  
- **Medium stress:** Median ~4.2 hours  
- **High stress:** Median ~5.0 hours  
- **Very High stress:** Median ~5.8 hours  
- Boxplot shows increasing variance and upper whiskers with stress level  

**Insight:** Students reporting higher stress consistently spend more time on social media. This pattern holds across all stress categories.

## 9. Outlier Analysis

| Column | Outliers (IQR) | Details |
|---|---|---|
| Study_Hours | 2 | Values at extremes: 0.3 and 8.3 hours |
| Physical_Activity_Hours | 22 | Range -0.4 to 4.1; negative values likely data entry issues |

**Recommendation:** Investigate 22 Physical_Activity_Hours outliers (including negative values) for data quality.

## 10. Data Quality Summary for ML Readiness

| Criterion | Status | Notes |
|---|---|---|
| Missing values | ✅ PASS | 0 missing |
| Duplicate rows | ⚠️ FLAG | 2 exact duplicates |
| Target leakage risk | ✅ LOW | No obvious proxy variables |
| Class imbalance | ⚠️ FLAG | Stress_Level: Very High 32.4%, Low 12.9% |
| Feature correlation | ⚠️ FLAG | Usage Hours & Daily Unlocks highly collinear (r=0.83) |
| Outliers | ⚠️ FLAG | 22 PA outliers, 2 Study outliers |

## 11. Responsible AI Compliance

| Requirement | Status | Evidence |
|---|---|---|
| Aggregate-only analysis | ✅ COMPLIANT | All statistics at group level |
| No individual screening | ✅ COMPLIANT | No student IDs or individual predictions |
| No clinical diagnosis | ✅ COMPLIANT | Mental Health Score treated as continuous metric only |
| No causal claims | ✅ COMPLIANT | All relationships reported as correlations |
| Data privacy | ✅ COMPLIANT | No PII exposed; Country "Other" aggregated |

## 12. Recommendations for Next Phase

### Data Preprocessing
1. **Remove/flag duplicates** — 2 exact duplicate rows
2. **Handle Physical_Activity_Hours outliers** — 22 records, including negative values
3. **Address collinearity** — Usage Hours & Daily Unlocks (r=0.83); consider feature selection
4. **Class imbalance** — Stress_Level: consider class weights or stratified sampling

### Feature Engineering
1. **Platform-region interaction** — Platform choice confounded with Country (e.g., WeChat/China, LINE/Japan)
2. **Usage intensity composite** — Combine Usage Hours + Unlocks into single metric
3. **Sleep-study balance** — Ratio or interaction term given strong correlation (r=0.58)

### Modeling Strategy
1. **Regression (Mental_Health_Score):** Tree-based models (XGBoost, RF) to capture non-linearities
2. **Classification (Stress_Level):** Ordinal-aware approaches; class weighting essential
3. **Validation:** Group-stratified CV by Country to avoid platform-region leakage

## 13. Visualization Files Generated

| File | Description | Size |
|---|---|---|
| `01_demographics_overview.png` | Age, Gender, Academic Level, Country (Top 10) | 103 KB |
| `02_social_media_usage.png` | Platform, Purpose, Usage Hours, Daily Unlocks | 119 KB |
| `03_lifestyle_wellbeing.png` | Study, PA, Sleep, Stress, MH Score, MH by Stress | 134 KB |
| `04_relationship_analysis.png` | 4 scatter plots with correlation annotations | 518 KB |
| `05_correlation_heatmap.png` | Full numeric correlation matrix with annotations | 137 KB |
| `06_usage_by_stress.png` | Boxplot: Usage Hours by Stress Level | 43 KB |

All figures: 300 DPI, publication-ready, saved to `reports/figures/`.

## 14. Version History

| Version | Date | Author | Changes |
|---|---|---|---|
| 1.0 | 2026-12-01 | Project Initiation | Initial EDA report for Stage 3 |

---