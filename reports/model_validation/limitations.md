# CAMPUSPULSE AI — DATA & MODEL LIMITATIONS

## 1. Data Quality Limitations

### 1.1 Self-Reporting
The dataset relies entirely on student self-reports for all variables:
- **Usage Metrics:** Students often underestimate their actual screen time and unlock frequency compared to device-logged data.
- **Wellbeing Metrics:** `Mental_Health_Score` and `Stress_Level` are subjective self-assessments, which may vary significantly between individuals based on their personal scale and current mood.

### 1.2 Outliers
- **Physical Activity:** 22 records were identified as outliers, including negative values. While the models are robust (Extra Trees), these data entry errors suggest potential quality issues in smaller feature sets.
- **Lifestyle Extremes:** Values like 0.3 study hours or 9.9 sleep hours, while possible, represent extreme student archetypes that may not generalize.

### 1.3 Geographic Fragmentation
- 37.7% of the dataset falls into the "Country: Other" category. This obscures potential regional patterns in social media platform dominance (e.g., WeChat in China, LINE in Japan) and local academic stress factors.

---

## 2. Model Performance Limitations

### 2.1 Overfitting Risk
Tree-based ensemble models (Extra Trees, Random Forest) reached 100% training accuracy/R². While cross-validation and test set performance remained high (>0.90), the gap indicates the models are highly sensitive to the specific noise in the training samples.

### 2.2 Lack of Causal Inference
The high correlation between social media usage (r=-0.82) and mental health scores is purely associative. The models cannot distinguish between:
- Social media usage *causing* lower mental health.
- Students with lower mental health *using* social media as a coping mechanism.
- A third variable (e.g., loneliness) causing both.

### 2.3 Classification Granularity
The `Stress_Level` target is binned into 4 categories. Boundary cases (e.g., a student between 'Medium' and 'High') may be inconsistently classified, leading to potential "label jitter" where small changes in input lead to category flips.

---

## 3. Deployment & Ethical Limitations

### 3.1 Individual Prediction Prohibition
Per Stage 4 constraints, these models are strictly for **aggregate cohort analysis**. Using them to screen or "flag" individual students for intervention is forbidden, as the false positive rate at the individual level could lead to unnecessary student distress or privacy violations.

### 3.2 Bias in Platform representation
The dataset is skewed toward visual-heavy platforms (Instagram, TikTok). The model's findings might not apply to student populations whose primary social interaction occurs on text-based platforms (e.g., Reddit, Discord) or professional networks (e.g., LinkedIn).

### 3.3 Dynamic Nature of Social Media
Social media algorithms and platform popularity change rapidly. Models trained on 2026 data may quickly become obsolete as platforms evolve their engagement strategies and students change their digital habits.
