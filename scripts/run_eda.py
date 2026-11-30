#!/usr/bin/env python
"""
CAMPUSPULSE AI — STAGE 3: DATA QUALITY & EXPLORATORY DATA ANALYSIS
Reproducible EDA Script
"""

import pathlib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "raw" / "Student Social Media And Mental Health Impact.csv"
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"
FIGURES_DIR.mkdir(parents=True, exist_ok=True)

# Professional visual styling
sns.set_theme(style="whitegrid", context="notebook", palette="deep")
plt.rcParams.update({
    "figure.figsize": (10, 6),
    "figure.dpi": 150,
    "axes.titlesize": 14,
    "axes.labelsize": 12,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "legend.fontsize": 10,
})

# ---------------------------------------------------------------------------
# 1. Data Loading
# ---------------------------------------------------------------------------
print("=" * 70)
print("CAMPUSPULSE AI — STAGE 3: DATA QUALITY & EDA")
print("=" * 70)
print(f"\nProject root: {PROJECT_ROOT}")
print(f"Dataset: {DATA_PATH}")

df = pd.read_csv(DATA_PATH)
print(f"\nDataset loaded: {df.shape[0]} rows × {df.shape[1]} columns")

# ---------------------------------------------------------------------------
# 2. Data Quality Assessment
# ---------------------------------------------------------------------------
print("\n" + "-" * 70)
print("DATA QUALITY ASSESSMENT")
print("-" * 70)

# 2.1 Dimensions & Types
print("\n[2.1] Dataset Dimensions & Column Types")
for col, dtype in df.dtypes.items():
    print(f"  {col:30s} : {dtype}")

# 2.2 Missing Values
print("\n[2.2] Missing Values")
missing = df.isnull().sum()
missing_pct = (missing / len(df) * 100).round(2)
missing_df = pd.DataFrame({"Missing Count": missing, "Missing %": missing_pct})
if missing.sum() == 0:
    print("  [OK] No missing values detected.")
else:
    print(missing_df[missing_df["Missing Count"] > 0])

# 2.3 Duplicate Rows
print("\n[2.3] Duplicate Rows")
exact_dupes = df.duplicated().sum()
print(f"  Exact duplicate rows: {exact_dupes}")
if exact_dupes > 0:
    print("  [WARN] Duplicates found. Recommendation: document and optionally deduplicate in processed dataset.")

# 2.4 Categorical Value Summary
print("\n[2.4] Categorical Value Summary")
cat_cols = ["Gender", "Academic_Level", "Most_Used_Platform", "Purpose_Of_Use", "Stress_Level", "Country"]
for col in cat_cols:
    unique_vals = df[col].nunique()
    print(f"  {col:25s} : {unique_vals} unique values")
    if unique_vals <= 15:
        for val, count in df[col].value_counts().items():
            print(f"      {val}: {count} ({count/len(df)*100:.1f}%)")

# 2.5 Numeric Ranges & Potential Outliers (IQR)
print("\n[2.5] Numeric Ranges & Potential Outliers (IQR Method)")
numeric_cols = ["Age", "Avg_Daily_Usage_Hours", "Daily_Unlocks", "Study_Hours",
                "Physical_Activity_Hours", "Sleep_Hours_Per_Night", "Mental_Health_Score"]
for col in numeric_cols:
    Q1 = df[col].quantile(0.25)
    Q3 = df[col].quantile(0.75)
    IQR = Q3 - Q1
    lower = Q1 - 1.5 * IQR
    upper = Q3 + 1.5 * IQR
    outliers = df[(df[col] < lower) | (df[col] > upper)]
    status = "[OK]" if len(outliers) == 0 else "[WARN]"
    print(f"  {col:30s}: {len(outliers):3d} outliers | Range: [{df[col].min():.2f}, {df[col].max():.2f}] | IQR bounds: [{lower:.2f}, {upper:.2f}]")

# 2.6 Target Variable Distributions
print("\n[2.6] Target Variable Distributions")
print("  Stress_Level:")
for val, count in df["Stress_Level"].value_counts().sort_index().items():
    print(f"    {val:12s}: {count:5d} ({count/len(df)*100:.1f}%)")
print(f"\n  Mental_Health_Score: mean={df['Mental_Health_Score'].mean():.4f}, std={df['Mental_Health_Score'].std():.4f}, min={df['Mental_Health_Score'].min():.2f}, max={df['Mental_Health_Score'].max():.2f}")

# ---------------------------------------------------------------------------
# 3. Exploratory Data Analysis & Visualizations
# ---------------------------------------------------------------------------
print("\n" + "-" * 70)
print("EXPLORATORY DATA ANALYSIS")
print("-" * 70)

# A. Demographics
fig, axes = plt.subplots(2, 2, figsize=(14, 10))
fig.suptitle("CampusPulse AI — Demographic Overview", fontsize=16, fontweight="bold")

# Age distribution
axes[0, 0].hist(df["Age"], bins=7, color="steelblue", edgecolor="white", alpha=0.8)
axes[0, 0].set_title("Age Distribution")
axes[0, 0].set_xlabel("Age (years)")
axes[0, 0].set_ylabel("Count")

# Gender distribution
gender_counts = df["Gender"].value_counts()
axes[0, 1].bar(gender_counts.index, gender_counts.values, color=["#4C72B0", "#DD8452"], edgecolor="white")
axes[0, 1].set_title("Gender Distribution")
axes[0, 1].set_ylabel("Count")

# Academic level distribution
academic_counts = df["Academic_Level"].value_counts()
axes[1, 0].barh(academic_counts.index, academic_counts.values, color="steelblue", edgecolor="white")
axes[1, 0].set_title("Academic Level Distribution")
axes[1, 0].set_xlabel("Count")

# Country distribution (top 10)
country_top10 = df["Country"].value_counts().head(10)
axes[1, 1].barh(country_top10.index, country_top10.values, color="seagreen", edgecolor="white")
axes[1, 1].set_title("Country Distribution (Top 10)")
axes[1, 1].set_xlabel("Count")

plt.tight_layout()
plt.savefig(FIGURES_DIR / "01_demographics_overview.png", bbox_inches="tight")
plt.close()
print("  [OK] Saved: 01_demographics_overview.png")

# B. Social Media Usage
fig, axes = plt.subplots(2, 2, figsize=(14, 10))
fig.suptitle("CampusPulse AI — Social Media Usage Patterns", fontsize=16, fontweight="bold")

# Most used platform
platform_counts = df["Most_Used_Platform"].value_counts()
axes[0, 0].barh(platform_counts.index[:10], platform_counts.values[:10], color="steelblue", edgecolor="white")
axes[0, 0].set_title("Most Used Platform (Top 10)")
axes[0, 0].set_xlabel("Count")

# Purpose of use
purpose_counts = df["Purpose_Of_Use"].value_counts()
axes[0, 1].bar(purpose_counts.index, purpose_counts.values, color="coral", edgecolor="white")
axes[0, 1].set_title("Purpose of Use")
axes[0, 1].set_ylabel("Count")

# Avg daily usage hours
axes[1, 0].hist(df["Avg_Daily_Usage_Hours"], bins=30, color="steelblue", edgecolor="white", alpha=0.8)
axes[1, 0].set_title("Average Daily Usage Hours")
axes[1, 0].set_xlabel("Hours")
axes[1, 0].set_ylabel("Count")

# Daily unlocks
axes[1, 1].hist(df["Daily_Unlocks"], bins=30, color="coral", edgecolor="white", alpha=0.8)
axes[1, 1].set_title("Daily Unlocks")
axes[1, 1].set_xlabel("Unlocks")
axes[1, 1].set_ylabel("Count")

plt.tight_layout()
plt.savefig(FIGURES_DIR / "02_social_media_usage.png", bbox_inches="tight")
plt.close()
print("  [OK] Saved: 02_social_media_usage.png")

# C. Lifestyle & Wellbeing
fig, axes = plt.subplots(2, 3, figsize=(16, 10))
fig.suptitle("CampusPulse AI — Lifestyle & Wellbeing Metrics", fontsize=16, fontweight="bold")

axes[0, 0].hist(df["Study_Hours"], bins=30, color="steelblue", edgecolor="white", alpha=0.8)
axes[0, 0].set_title("Study Hours")

axes[0, 1].hist(df["Physical_Activity_Hours"], bins=30, color="seagreen", edgecolor="white", alpha=0.8)
axes[0, 1].set_title("Physical Activity Hours")

axes[0, 2].hist(df["Sleep_Hours_Per_Night"], bins=30, color="purple", edgecolor="white", alpha=0.8)
axes[0, 2].set_title("Sleep Hours Per Night")

# Stress level distribution
stress_order = ["Low", "Medium", "High", "Very High"]
stress_counts = df["Stress_Level"].value_counts().reindex(stress_order)
axes[1, 0].bar(stress_order, stress_counts.values, color="crimson", edgecolor="white")
axes[1, 0].set_title("Stress Level Distribution")
axes[1, 0].set_ylabel("Count")

# Mental health score
axes[1, 1].hist(df["Mental_Health_Score"], bins=30, color="darkorange", edgecolor="white", alpha=0.8)
axes[1, 1].set_title("Mental Health Score Distribution")
axes[1, 1].set_xlabel("Score")
axes[1, 1].set_ylabel("Count")

# Mental health by stress level (boxplot)
df["Stress_Level_Order"] = pd.Categorical(df["Stress_Level"], categories=stress_order, ordered=True)
sns.boxplot(data=df, x="Stress_Level_Order", y="Mental_Health_Score", hue="Stress_Level_Order", ax=axes[1, 2], palette="Set2", legend=False)
axes[1, 2].set_title("Mental Health Score by Stress Level")
axes[1, 2].set_xlabel("Stress Level")
axes[1, 2].set_ylabel("Mental Health Score")

plt.tight_layout()
plt.savefig(FIGURES_DIR / "03_lifestyle_wellbeing.png", bbox_inches="tight")
plt.close()
print("  [OK] Saved: 03_lifestyle_wellbeing.png")

# D. Relationship Analysis
fig, axes = plt.subplots(2, 2, figsize=(14, 10))
fig.suptitle("CampusPulse AI — Relationship Analysis (Correlation ≠ Causation)", fontsize=16, fontweight="bold")

# Social media usage vs study hours
axes[0, 0].scatter(df["Avg_Daily_Usage_Hours"], df["Study_Hours"], alpha=0.4, color="steelblue", s=10)
axes[0, 0].set_title("Social Media Usage vs Study Hours")
axes[0, 0].set_xlabel("Avg Daily Usage Hours")
axes[0, 0].set_ylabel("Study Hours")
# Add correlation annotation
r, p = stats.pearsonr(df["Avg_Daily_Usage_Hours"], df["Study_Hours"])
axes[0, 0].annotate(f"r = {r:.3f}", xy=(0.05, 0.95), xycoords="axes fraction", va="top")

# Social media usage vs sleep hours
axes[0, 1].scatter(df["Avg_Daily_Usage_Hours"], df["Sleep_Hours_Per_Night"], alpha=0.4, color="steelblue", s=10)
axes[0, 1].set_title("Social Media Usage vs Sleep Hours")
axes[0, 1].set_xlabel("Avg Daily Usage Hours")
axes[0, 1].set_ylabel("Sleep Hours Per Night")
r, p = stats.pearsonr(df["Avg_Daily_Usage_Hours"], df["Sleep_Hours_Per_Night"])
axes[0, 1].annotate(f"r = {r:.3f}", xy=(0.05, 0.95), xycoords="axes fraction", va="top")

# Physical activity vs mental health
axes[1, 0].scatter(df["Physical_Activity_Hours"], df["Mental_Health_Score"], alpha=0.4, color="seagreen", s=10)
axes[1, 0].set_title("Physical Activity vs Mental Health Score")
axes[1, 0].set_xlabel("Physical Activity Hours")
axes[1, 0].set_ylabel("Mental Health Score")
r, p = stats.pearsonr(df["Physical_Activity_Hours"], df["Mental_Health_Score"])
axes[1, 0].annotate(f"r = {r:.3f}", xy=(0.05, 0.95), xycoords="axes fraction", va="top")

# Sleep hours vs mental health
axes[1, 1].scatter(df["Sleep_Hours_Per_Night"], df["Mental_Health_Score"], alpha=0.4, color="purple", s=10)
axes[1, 1].set_title("Sleep Hours vs Mental Health Score")
axes[1, 1].set_xlabel("Sleep Hours Per Night")
axes[1, 1].set_ylabel("Mental Health Score")
r, p = stats.pearsonr(df["Sleep_Hours_Per_Night"], df["Mental_Health_Score"])
axes[1, 1].annotate(f"r = {r:.3f}", xy=(0.05, 0.95), xycoords="axes fraction", va="top")

plt.tight_layout()
plt.savefig(FIGURES_DIR / "04_relationship_analysis.png", bbox_inches="tight")
plt.close()
print("  [OK] Saved: 04_relationship_analysis.png")

# E. Correlation Heatmap
fig, ax = plt.subplots(figsize=(10, 8))
corr = df[numeric_cols].corr()
sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", center=0, square=True, linewidths=0.5, ax=ax, cbar_kws={"shrink": 0.8})
ax.set_title("CampusPulse AI — Numeric Correlation Heatmap", fontsize=16, fontweight="bold")
plt.tight_layout()
plt.savefig(FIGURES_DIR / "05_correlation_heatmap.png", bbox_inches="tight")
plt.close()
print("  [OK] Saved: 05_correlation_heatmap.png")

# F. Usage vs Stress Level (grouped boxplot)
fig, ax = plt.subplots(figsize=(10, 6))
sns.boxplot(data=df, x="Stress_Level_Order", y="Avg_Daily_Usage_Hours", hue="Stress_Level_Order", ax=ax, palette="Set2", legend=False)
ax.set_title("Social Media Usage Hours by Stress Level", fontsize=14, fontweight="bold")
ax.set_xlabel("Stress Level")
ax.set_ylabel("Avg Daily Usage Hours")
plt.tight_layout()
plt.savefig(FIGURES_DIR / "06_usage_by_stress.png", bbox_inches="tight")
plt.close()
print("  [OK] Saved: 06_usage_by_stress.png")

# ---------------------------------------------------------------------------
# 4. Summary
# ---------------------------------------------------------------------------
print("\n" + "=" * 70)
print("STAGE 3 EDA COMPLETED SUCCESSFULLY")
print("=" * 70)
print(f"\nFigures saved to: {FIGURES_DIR}")
print(f"Total figures generated: 6")