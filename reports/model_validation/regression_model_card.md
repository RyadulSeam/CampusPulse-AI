# CAMPUSPULSE AI — MODEL CARD: Mental_Health_Score (Regression)

## 1. Model Details
- **Model Name:** CampusPulse-Reg-v0.4
- **Version:** 0.4.0
- **Type:** Extra Trees Regressor (scikit-learn)
- **Target:** `Mental_Health_Score` (Continuous: 3.6–9.4)
- **Developer:** CampusPulse AI Team
- **Date:** 2026-12-01
- **License:** Proprietary / Educational

## 2. Intended Use
- **Primary Use:** Predicting aggregate student mental health score based on social media usage and lifestyle metrics.
- **Audience:** Educational researchers and student wellness administrators.
- **Out-of-Scope:** Individual student diagnosis, clinical decision support, or individual-level screening.

## 3. Factors
- **Demographics:** Age, Gender, Country, Academic Level.
- **Behavioral:** Avg Daily Usage Hours, Daily Unlocks, Most Used Platform, Purpose Of Use.
- **Lifestyle:** Study Hours, Physical Activity Hours, Sleep Hours Per Night.

## 4. Metrics
- **R² (Coefficient of Determination):** 0.9437 (Test Set)
- **RMSE (Root Mean Square Error):** 0.3113 (Test Set)
- **MAE (Mean Absolute Error):** 0.2315 (Test Set)
- **CV Mean R²:** 0.9259 ± 0.0051

## 5. Training Data
- **Source:** CampusPulse Student Social Media Dataset (n=5,000)
- **Split:** 80/20 Train/Test split
- **Preprocessing:** Standard scaling for numeric features, One-Hot Encoding for categorical features (Pipeline integrated).

## 6. Quantitative Analysis
- **Model Stability:** High stability across 5 random seeds (Mean R²: 0.9411).
- **Primary Predictors:**
  1. `Avg_Daily_Usage_Hours` (Permutation Importance: 0.323)
  2. `Sleep_Hours_Per_Night` (0.286)
  3. `Country` (0.171)
  4. `Daily_Unlocks` (0.113)

## 7. Ethical Considerations
- **No Individual Predictions:** Model is designed for aggregate population analysis.
- **Proxy Risk:** Usage hours are a strong behavioral proxy; results should not be interpreted as direct causation.
- **Geographic Bias:** Results may be influenced by the heavy "Other" country representation.

## 8. Caveats and Recommendations
- **Self-Report Bias:** Training data is based on self-reported metrics.
- **Cross-sectional:** The model captures a snapshot in time; it cannot predict changes over time for individuals.
- **Feature Interaction:** The high importance of `Country` suggests cultural or regional differences in platform usage and mental health perception.
