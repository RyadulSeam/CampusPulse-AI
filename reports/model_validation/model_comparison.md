# CAMPUSPULSE AI — MODEL COMPARISON & LIMITATIONS

## 1. Model Selection Summary

The Stage 4 validation pipeline evaluated multiple algorithms for both Regression and Classification tasks.

### 1.1 Regression (Mental_Health_Score)
| Model | Test R² | CV Mean R² | Gap (Train-CV) | Rank |
|---|---|---|---|---|
| **ExtraTreesRegressor (Optimized)** | **0.9437** | **0.9259** | 0.0178 | 1 |
| XGBRegressor | 0.9412 | 0.9213 | 0.0199 | 2 |
| RandomForestRegressor | 0.9160 | 0.8986 | 0.1014 | 3 |
| Linear Regression | 0.7898 | 0.7844 | 0.0054 | 4 |
| Dummy (Mean) | -0.0021 | -0.0022 | 0.0001 | 5 |

**Conclusion:** ExtraTreesRegressor provided the best balance of performance and generalization. It significantly outperformed the Linear Regression baseline, suggesting non-linear relationships in the data.

### 1.2 Classification (Stress_Level)
| Model | Test Acc | CV Mean Acc | F1 (Macro) | Rank |
|---|---|---|---|---|
| **ExtraTreesClassifier (Optimized)** | **0.9500** | **0.9143** | **0.9472** | 1 |
| RandomForestClassifier | 0.9300 | 0.8877 | 0.9286 | 2 |
| HistGradientBoosting | 0.8840 | 0.8580 | 0.8790 | 3 |
| Logistic Regression | 0.7530 | 0.7493 | 0.7347 | 4 |
| Dummy (Majority) | 0.3240 | 0.3242 | 0.1224 | 5 |

**Conclusion:** ExtraTreesClassifier dominated the classification task. The high ROC-AUC (0.995) and F1-scores across all classes confirm the model's reliability for cohort segmentation.

---

## 2. Technical Limitations

### 2.1 Collinearity
- `Avg_Daily_Usage_Hours` and `Daily_Unlocks` are highly collinear (r=0.83). While tree-based models handle this well, it makes interpreting individual feature contributions challenging.
- `Study_Hours` and `Sleep_Hours_Per_Night` also show moderate correlation (r=0.58).

### 2.2 Feature Sparsity
- The `Country` feature has 111 unique values, with 37.7% aggregated as "Other". This sparsity can lead to over-reliance on the most frequent countries (India, USA, Canada) and reduced accuracy for students from smaller regional cohorts.

### 2.3 Generalization Gap
- High-capacity models (Random Forest, Extra Trees) showed some overfitting (Train Acc 1.0 vs CV Acc 0.91), though the generalization gap was managed through hyperparameter optimization and was consistent across random seeds.

---

## 3. Data & Ethical Limitations

### 3.1 Self-Report Bias
- All metrics are self-reported. Students may under-report social media usage or over-report study/sleep hours due to social desirability bias.

### 3.2 Cross-Sectional Nature
- The models capture a correlation at a single point in time. They cannot prove that reducing social media usage *causes* an improvement in mental health scores.

### 3.3 Responsible AI Constraints
- **Aggregate Only:** These models must never be used to predict or flag individual students.
- **No Clinical Diagnosis:** Mental Health Score is a proxy metric, not a clinical diagnosis of depression or anxiety.
- **Data Privacy:** Any deployment must ensure no student identifiers are linked to the features.

---

## 4. Recommendations for Future Work
1. **Longitudinal Analysis:** Track cohorts over semesters to identify causal trends.
2. **Clinical Validation:** Correlate proxy scores with professional psychological assessments.
3. **Region-Specific Models:** Develop sub-models for major regions (e.g., South Asia, North America) to improve performance on cultural nuances.
