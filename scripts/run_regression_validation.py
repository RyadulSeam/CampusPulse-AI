#!/usr/bin/env python
"""
CAMPUSPULSE AI — STAGE 4: VALIDATION AND MODEL SELECTION
Phase 4.3: Regression Model Experiments
Target: Mental_Health_Score
"""

import json
import pathlib

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import (
    ExtraTreesRegressor,
    HistGradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBRegressor

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "raw" / "Student Social Media And Mental Health Impact.csv"
RESULTS_DIR = PROJECT_ROOT / "reports" / "model_validation" / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
FIGURES_DIR = PROJECT_ROOT / "reports" / "model_validation" / "figures"
FIGURES_DIR.mkdir(parents=True, exist_ok=True)

# Random seed for reproducibility
RANDOM_STATE = 42

# ---------------------------------------------------------------------------
# 1. Data Loading
# ---------------------------------------------------------------------------
print("=" * 70)
print("CAMPUSPULSE AI — STAGE 4: REGRESSION MODEL EXPERIMENTS")
print("=" * 70)
print(f"\nProject root: {PROJECT_ROOT}")
print(f"Dataset: {DATA_PATH}")

df = pd.read_csv(DATA_PATH)
print(f"Dataset loaded: {df.shape[0]} rows × {df.shape[1]} columns")

# ---------------------------------------------------------------------------
# 2. Feature Selection (Based on Leakage Investigation)
# ---------------------------------------------------------------------------
# Excluded from features: Mental_Health_Score (target), Stress_Level (classification target)
# Included lifestyle features: Study_Hours, Physical_Activity_Hours, Sleep_Hours_Per_Night
# Behavioral features (usage metrics) included with caution per leakage assessment
feature_cols = [c for c in df.columns if c not in ['Mental_Health_Score', 'Stress_Level']]
print(f"\nFeatures selected: {feature_cols}")

# Separate features by type
numeric_features = df[feature_cols].select_dtypes(include=['int64', 'float64']).columns.tolist()
categorical_features = df[feature_cols].select_dtypes(include=['object', 'category', 'str']).columns.tolist()

print(f"  Numeric features ({len(numeric_features)}): {numeric_features}")
print(f"  Categorical features ({len(categorical_features)}): {categorical_features}")

# ---------------------------------------------------------------------------
# 3. Train/Test Split (Regression)
# ---------------------------------------------------------------------------
X = df[feature_cols]
y_reg = df['Mental_Health_Score']

# 80/20 split, no stratification for continuous target
X_train, X_test, y_train, y_test = train_test_split(X, y_reg, test_size=0.2, random_state=RANDOM_STATE)

print(f"\nTrain set: {X_train.shape[0]} samples")
print(f"Test set: {X_test.shape[0]} samples")

# ---------------------------------------------------------------------------
# 4. Preprocessor Pipeline (Preprocessing Leakage Prevention)
# ---------------------------------------------------------------------------
preprocessor = ColumnTransformer(
    transformers=[
        ('num', StandardScaler(), numeric_features),
        ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), categorical_features)
    ]
)

# ---------------------------------------------------------------------------
# 5. Model Definitions
# ---------------------------------------------------------------------------
reg_models = {
    "DummyRegressor (mean)": DummyRegressor(strategy="mean"),
    "LinearRegression": LinearRegression(),
    "Ridge Regression": Ridge(alpha=1.0, random_state=RANDOM_STATE),
    "RandomForestRegressor": RandomForestRegressor(n_estimators=100, random_state=RANDOM_STATE, max_depth=None),
    "ExtraTreesRegressor": ExtraTreesRegressor(n_estimators=100, random_state=RANDOM_STATE, max_depth=None),
    "HistGradientBoostingRegressor": HistGradientBoostingRegressor(max_iter=100, random_state=RANDOM_STATE),
    "XGBRegressor": XGBRegressor(n_estimators=100, random_state=RANDOM_STATE, eval_metric='rmse')
}

# ---------------------------------------------------------------------------
# 6. Model Training and Evaluation
# ---------------------------------------------------------------------------
print("\n" + "-" * 70)
print("REGRESSION MODEL RESULTS")
print("-" * 70)

results = []

for name, model in reg_models.items():
    # Create pipeline with preprocessor + model
    pipe = Pipeline(steps=[('preprocessor', preprocessor), ('model', model)])

    # Fit on training data
    pipe.fit(X_train, y_train)

    # Predictions
    y_pred_train = pipe.predict(X_train)
    y_pred_test = pipe.predict(X_test)

    # Metrics
    r2_train = r2_score(y_train, y_pred_train)
    r2_test = r2_score(y_test, y_pred_test)
    rmse_test = np.sqrt(mean_squared_error(y_test, y_pred_test))
    mae_test = mean_absolute_error(y_test, y_pred_test)

    # Cross-validation on training data
    cv_scores = cross_val_score(pipe, X_train, y_train, cv=5, scoring='r2', n_jobs=-1)
    cv_mean = cv_scores.mean()
    cv_std = cv_scores.std()

    # Generalization gap (difference between train and CV)
    gap = r2_train - cv_mean

    results.append({
        'Model': name,
        'Train R²': r2_train,
        'Test R²': r2_test,
        'Test RMSE': rmse_test,
        'Test MAE': mae_test,
        'CV Mean R²': cv_mean,
        'CV Std R²': cv_std,
        'Generalization Gap': gap
    })

    print(f"\nModel: {name}")
    print(f"  Train R²: {r2_train:.4f}")
    print(f"  Test R²:  {r2_test:.4f}")
    print(f"  Test RMSE: {rmse_test:.4f}")
    print(f"  Test MAE:  {mae_test:.4f}")
    print(f"  CV Mean R²: {cv_mean:.4f} ± {cv_std:.4f}")
    print(f"  Gap (Train - CV): {gap:.4f}")

# ---------------------------------------------------------------------------
# 7. Results Table
# ---------------------------------------------------------------------------
results_df = pd.DataFrame(results)
print("\n" + "=" * 70)
print("SUMMARY TABLE")
print("=" * 70)
print(results_df.to_string(index=False))

# Save results
results_path = RESULTS_DIR / "regression_results.csv"
results_df.to_csv(results_path, index=False)
print(f"\n[OK] Saved results to: {results_path}")

# Save as JSON
results_json = results_df.to_dict(orient='records')
with open(RESULTS_DIR / "regression_results.json", "w") as f:
    json.dump(results_json, f, indent=2)
print(f"[OK] Saved JSON to: {RESULTS_DIR / 'regression_results.json'}")

print("\n" + "=" * 70)
print("REGRESSION EXPERIMENTS COMPLETED")
print("=" * 70)