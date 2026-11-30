# CAMPUSPULSE AI — MODEL CARD: Stress_Level (Classification)

## 1. Model Details
- **Model Name:** CampusPulse-Cls-v0.4
- **Version:** 0.4.0
- **Type:** Extra Trees Classifier (scikit-learn)
- **Target:** `Stress_Level` (Ordinal: Low, Medium, High, Very High)
- **Developer:** CampusPulse AI Team
- **Date:** 2026-12-01
- **License:** Proprietary / Educational

## 2. Intended Use
- **Primary Use:** Classifying student cohorts into stress levels based on behavioral and lifestyle patterns.
- **Audience:** Campus mental health task forces and administrative planners.
- **Out-of-Scope:** Clinical diagnosis of stress or anxiety disorders.

## 3. Factors
- **Demographics:** Age, Gender, Country, Academic Level.
- **Behavioral:** Avg Daily Usage Hours, Daily Unlocks, Most Used Platform, Purpose Of Use.
- **Lifestyle:** Study Hours, Physical Activity Hours, Sleep Hours Per Night.

## 4. Metrics
- **Accuracy:** 0.9500 (Test Set)
- **Weighted F1-Score:** 0.9481 (Test Set)
- **Macro F1-Score:** 0.9472 (Test Set)
- **ROC-AUC (Macro):** 0.9959
- **CV Mean Accuracy:** 0.9143 ± 0.0072

## 5. Training Data
- **Source:** CampusPulse Student Social Media Dataset (n=5,000)
- **Split:** 80/20 Stratified Train/Test split
- **Preprocessing:** Pipeline-integrated StandardScaler and OneHotEncoder.
- **Class Balancing:** `class_weight='balanced'` used in final model.

## 6. Quantitative Analysis
- **Model Stability:** Stable across 5 random seeds (Mean Acc: 0.9434).
- **Class Performance (F1-score):**
  - Low: 0.95
  - Medium: 0.94
  - High: 0.93
  - Very High: 0.97
- **Primary Predictors:**
  1. `Country` (Permutation Importance: 0.149)
  2. `Daily_Unlocks` (0.077)
  3. `Sleep_Hours_Per_Night` (0.066)
  4. `Avg_Daily_Usage_Hours` (0.064)

## 7. Ethical Considerations
- **Categorical Risk:** Misclassification of high-stress cohorts as low-stress (and vice versa) may lead to misallocated resources.
- **Cultural Confounding:** Platform popularity and stress perception are highly country-dependent.

## 8. Caveats and Recommendations
- **Ordinal Nature:** While treated as a multiclass classification problem, the underlying relationship is ordinal.
- **Platform Bias:** The dominance of visual platforms (Instagram, TikTok) in the training data may limit generalization to text-centric platform users.
