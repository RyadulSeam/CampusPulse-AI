#!/usr/bin/env python
"""
CAMPUSPULSE AI — STAGE 4: HYPERPARAMETER OPTIMIZATION
Phase 4.5: Hyperparameter Optimization
Optimizing ExtraTrees for both tasks.
"""

import json
import pathlib

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesClassifier, ExtraTreesRegressor
from sklearn.metrics import accuracy_score, r2_score
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "raw" / "Student Social Media And Mental Health Impact.csv"
RESULTS_DIR = PROJECT_ROOT / "reports" / "model_validation" / "results"
MODELS_DIR = PROJECT_ROOT / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42

# ---------------------------------------------------------------------------
# 1. Data Loading
# ---------------------------------------------------------------------------
print("=" * 70)
print("CAMPUSPULSE AI — STAGE 4: HYPERPARAMETER OPTIMIZATION")
print("=" * 70)

df = pd.read_csv(DATA_PATH)
feature_cols = [c for c in df.columns if c not in ['Mental_Health_Score', 'Stress_Level']]
numeric_features = df[feature_cols].select_dtypes(include=['int64', 'float64']).columns.tolist()
categorical_features = df[feature_cols].select_dtypes(include=['object', 'category', 'str']).columns.tolist()

# ---------------------------------------------------------------------------
# 2. Preprocessor
# ---------------------------------------------------------------------------
preprocessor = ColumnTransformer(
    transformers=[
        ('num', StandardScaler(), numeric_features),
        ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), categorical_features)
    ]
)

# ---------------------------------------------------------------------------
# 3. Regression Optimization (ExtraTreesRegressor)
# ---------------------------------------------------------------------------
print("\n[REGRESSION] Optimizing ExtraTreesRegressor...")
X = df[feature_cols]
y_reg = df['Mental_Health_Score']
X_train_r, X_test_r, y_train_r, y_test_r = train_test_split(X, y_reg, test_size=0.2, random_state=RANDOM_STATE)

reg_pipeline = Pipeline([
    ('preprocessor', preprocessor),
    ('model', ExtraTreesRegressor(random_state=RANDOM_STATE))
])

reg_param_grid = {
    'model__n_estimators': [100, 200],
    'model__max_depth': [None, 20, 30],
    'model__min_samples_split': [2, 5],
    'model__min_samples_leaf': [1, 2]
}

reg_search = GridSearchCV(reg_pipeline, reg_param_grid, cv=5, scoring='r2', n_jobs=-1, verbose=1)
reg_search.fit(X_train_r, y_train_r)

print(f"Best Regression R2: {reg_search.best_score_:.4f}")
print(f"Best Params: {reg_search.best_params_}")

# Evaluate on test set
y_pred_reg = reg_search.best_estimator_.predict(X_test_r)
test_r2 = r2_score(y_test_r, y_pred_reg)
print(f"Test R2: {test_r2:.4f}")

# Save model
joblib.dump(reg_search.best_estimator_, MODELS_DIR / "extra_trees_regressor.joblib")

# ---------------------------------------------------------------------------
# 4. Classification Optimization (ExtraTreesClassifier)
# ---------------------------------------------------------------------------
print("\n[CLASSIFICATION] Optimizing ExtraTreesClassifier...")
stress_order = ["Low", "Medium", "High", "Very High"]
stress_map = {level: idx for idx, level in enumerate(stress_order)}
y_cls = df['Stress_Level'].map(stress_map)

X_train_c, X_test_c, y_train_c, y_test_c = train_test_split(
    X, y_cls, test_size=0.2, random_state=RANDOM_STATE, stratify=y_cls
)

cls_pipeline = Pipeline([
    ('preprocessor', preprocessor),
    ('model', ExtraTreesClassifier(random_state=RANDOM_STATE))
])

cls_param_grid = {
    'model__n_estimators': [100, 200],
    'model__max_depth': [None, 20, 30],
    'model__min_samples_split': [2, 5],
    'model__class_weight': [None, 'balanced']
}

cls_search = GridSearchCV(cls_pipeline, cls_param_grid, cv=5, scoring='accuracy', n_jobs=-1, verbose=1)
cls_search.fit(X_train_c, y_train_c)

print(f"Best Classification Accuracy: {cls_search.best_score_:.4f}")
print(f"Best Params: {cls_search.best_params_}")

# Evaluate on test set
y_pred_cls = cls_search.best_estimator_.predict(X_test_c)
test_acc = accuracy_score(y_test_c, y_pred_cls)
print(f"Test Accuracy: {test_acc:.4f}")

# Save model
joblib.dump(cls_search.best_estimator_, MODELS_DIR / "extra_trees_classifier.joblib")

# ---------------------------------------------------------------------------
# 5. Save Optimization Summary
# ---------------------------------------------------------------------------
optimization_summary = {
    'regression': {
        'best_params': reg_search.best_params_,
        'best_cv_r2': reg_search.best_score_,
        'test_r2': test_r2
    },
    'classification': {
        'best_params': cls_search.best_params_,
        'best_cv_accuracy': cls_search.best_score_,
        'test_accuracy': test_acc
    }
}

with open(RESULTS_DIR / "optimization_summary.json", "w") as f:
    json.dump(optimization_summary, f, indent=2)

print(f"\n[OK] Optimization summary saved to: {RESULTS_DIR / 'optimization_summary.json'}")
print("=" * 70)
print("HYPERPARAMETER OPTIMIZATION COMPLETED")
print("=" * 70)
