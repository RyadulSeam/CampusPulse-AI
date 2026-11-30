# CAMPUSPULSE AI — DATA README

**Project:** CampusPulse AI  
**Dataset Name:** Student Social Media And Mental Health Impact  

## 1. Dataset Overview

The dataset contains 5,000 student records with 13 columns covering demographics, social media usage patterns, and mental health indicators.

- **File Format:** Comma-separated values (CSV), ASCII text
- **Expected Filename:** `Student Social Media And Mental Health Impact.csv`
- **Expected Relative Location:** `data/raw/Student Social Media And Mental Health Impact.csv`
- **Record Count:** 5,001 lines total (1 header + 5,000 data rows)
- **Column Count:** 13 exact columns

## 2. Columns

1. `Age` (Integer, 18–24)
2. `Gender` (Categorical: Male, Female, Other)
3. `Country` (Categorical: USA, China, UK, India, Mexico, Japan, Paraguay, Canada, Other, Australia)
4. `Academic_Level` (Categorical: High School, Undergraduate, Graduate)
5. `Most_Used_Platform` (Categorical: Facebook, Instagram, Twitter, Snapchat, LinkedIn, YouTube, TikTok, WeChat, LINE, WhatsApp)
6. `Purpose_Of_Use` (Categorical: Networking, Education, Entertainment, News)
7. `Avg_Daily_Usage_Hours` (Float)
8. `Daily_Unlocks` (Integer)
9. `Study_Hours` (Float)
10. `Physical_Activity_Hours` (Float)
11. `Sleep_Hours_Per_Night` (Float)
12. `Stress_Level` (Ordinal Categorical: Low, Medium, High, Very High)
13. `Mental_Health_Score` (Float)

## 3. Provenance, Collection Methodology & Placement
1. **Provenance & Collection:** The dataset originates from public Kaggle telemetry repository collections (*Student Social Media And Mental Health Impact*), gathering self-reported cross-sectional survey responses regarding daily digital habits, academic engagement, and mental wellbeing indicators among student populations. No synthetic data generation or artificial record fabrication was performed.
2. **Placement:** The raw CSV file is stored at `data/raw/Student Social Media And Mental Health Impact.csv`.
3. **Verification:** Total count is 5,001 lines (1 header + 5,000 data rows) across 13 columns.

## 4. Dataset Authorization & Git Tracking
- **Explicit Authorization:** Per user authorization, this dataset is explicitly tracked within the CampusPulse-AI Git repository.
- **Privacy & Responsible AI:** All individual records are strictly anonymized aggregate survey metrics. Per project governance, outputs are restricted to population-level research and are strictly prohibited from clinical diagnosis or individual screening.

---
