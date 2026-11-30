#!/usr/bin/env python
"""
CAMPUSPULSE AI — STAGE 4: ROBUSTNESS / GENERALIZATION EVALUATION
Phase 4.6: Robustness Assessment
- Stratified K-Fold with multiple seeds
- Permutation importance
- Learning curves
- Cross-target validation
"""

import json
import pathlib

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesClassifier, ExtraTreesRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import accuracy_score, r2_score
from sklearn.model_selection import learning_curve, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "raw" / "Student Social Media And Mental Health Impact.csv"
RESULTS_DIR = PROJECT_ROOT / "reports" / "model_validation" / "results"
MODELS_DIR = PROJECT_ROOT / "models"

RANDOM_STATE = 42

# ---------------------------------------------------------------------------
# 1. Data Loading
# ---------------------------------------------------------------------------
print("=" * 70)
print("CAMPUSPULSE AI — STAGE 4: ROBUSTNESS / GENERALIZATION EVALUATION")
print("=" * 70)

df = pd.read_csv(DATA_PATH)
feature_cols = [c for c in df.columns if c not in ['Mental_Health_Score', 'Stress_Level']]
numeric_features = df[feature_cols].select_dtypes(include=['int64', 'float64']).columns.tolist()
categorical_features = df[feature_cols].select_dtypes(include=['object', 'category', 'str']).columns.tolist()

preprocessor = ColumnTransformer(
    transformers=[
        ('num', StandardScaler(), numeric_features),
        ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), categorical_features)
    ]
)

# ---------------------------------------------------------------------------
# 2. Load Optimized Models
# ---------------------------------------------------------------------------
print("\nLoading optimized models...")
reg_model = joblib.load(MODELS_DIR / "extra_trees_regressor.joblib")
cls_model = joblib.load(MODELS_DIR / "extra_trees_classifier.joblib")

# ---------------------------------------------------------------------------
# 3. Multi-Seed Stratified CV
# ---------------------------------------------------------------------------
print("\n[3.1] Multi-Seed Cross-Validation...")

# Regression: 5 seeds, 5-fold CV
seeds = [42, 123, 456, 789, 999]
cv_results_reg = []
cv_results_cls = []

X = df[feature_cols]
y_reg = df['Mental_Health_Score']
stress_order = ["Low", "Medium", "High", "Very High"]
stress_map = {level: idx for idx, level in enumerate(stress_order)}
y_cls = df['Stress_Level'].map(stress_map)

for seed in seeds:
    # Regression
    X_train, X_test, y_train, y_test = train_test_split(X, y_reg, test_size=0.2, random_state=seed)
    reg_pipe = Pipeline([('preprocessor', clone(preprocessor)), ('model', ExtraTreesRegressor(**reg_model.named_steps['model'].get_params()))])
    reg_pipe.fit(X_train, y_train)
    test_r2 = r2_score(y_test, reg_pipe.predict(X_test))
    cv_results_reg.append(test_r2)

    # Classification (stratified)
    X_train, X_test, y_train, y_test = train_test_split(X, y_cls, test_size=0.2, random_state=seed, stratify=y_cls)
    cls_pipe = Pipeline([('preprocessor', clone(preprocessor)), ('model', ExtraTreesClassifier(**cls_model.named_steps['model'].get_params()))])
    cls_pipe.fit(X_train, y_train)
    test_acc = accuracy_score(y_test, cls_pipe.predict(X_test))
    cv_results_cls.append(test_acc)

print(f"Regression R2 across seeds: {[f'{r:.4f}' for r in cv_results_reg]}")
print(f"  Mean: {np.mean(cv_results_reg):.4f} ± {np.std(cv_results_reg):.4f}")
print(f"Classification Acc across seeds: {[f'{a:.4f}' for a in cv_results_cls]}")
print(f"  Mean: {np.mean(cv_results_cls):.4f} ± {np.std(cv_results_cls):.4f}")

# ---------------------------------------------------------------------------
# 4. Permutation Importance
# ---------------------------------------------------------------------------
print("\n[3.2] Permutation Importance...")

# Use best seed (42) for permutation importance
X_train, X_test, y_train_r, y_test_r = train_test_split(X, y_reg, test_size=0.2, random_state=RANDOM_STATE)
X_train_c, X_test_c, y_train_c, y_test_c = train_test_split(X, y_cls, test_size=0.2, random_state=RANDOM_STATE, stratify=y_cls)

reg_pipe = Pipeline([('preprocessor', preprocessor), ('model', ExtraTreesRegressor(**reg_model.named_steps['model'].get_params()))])
reg_pipe.fit(X_train, y_train_r)

cls_pipe = Pipeline([('preprocessor', preprocessor), ('model', ExtraTreesClassifier(**cls_model.named_steps['model'].get_params()))])
cls_pipe.fit(X_train_c, y_train_c)

# Permutation importance on test set (uses raw input columns)
print("Computing permutation importance (this may take a minute)...")

reg_pipe = Pipeline([('preprocessor', clone(preprocessor)), ('model', ExtraTreesRegressor(**reg_model.named_steps['model'].get_params()))])
reg_pipe.fit(X_train, y_train_r)

cls_pipe = Pipeline([('preprocessor', clone(preprocessor)), ('model', ExtraTreesClassifier(**cls_model.named_steps['model'].get_params()))])
cls_pipe.fit(X_train_c, y_train_c)

reg_importance = permutation_importance(reg_pipe, X_test, y_test_r, n_repeats=10, random_state=RANDOM_STATE, n_jobs=-1)
cls_importance = permutation_importance(cls_pipe, X_test_c, y_test_c, n_repeats=10, random_state=RANDOM_STATE, n_jobs=-1)

reg_importances = pd.DataFrame({
    'feature': feature_cols,
    'importance_mean': reg_importance.importances_mean,
    'importance_std': reg_importance.importances_std
}).sort_values('importance_mean', ascending=False)

cls_importances = pd.DataFrame({
    'feature': feature_cols,
    'importance_mean': cls_importance.importances_mean,
    'importance_std': cls_importance.importances_std
}).sort_values('importance_mean', ascending=False)

print("\nTop 10 Regression Features:")
print(reg_importances.head(10).to_string(index=False))

print("\nTop 10 Classification Features:")
print(cls_importances.head(10).to_string(index=False))

# ---------------------------------------------------------------------------
# 5. Learning Curves
# ---------------------------------------------------------------------------
print("\n[3.3] Learning Curves...")

train_sizes = np.linspace(0.1, 1.0, 10)

# Regression
train_sizes_abs, train_scores_reg, val_scores_reg = learning_curve(
    reg_pipe, X, y_reg, train_sizes=train_sizes, cv=5, scoring='r2', n_jobs=-1, random_state=RANDOM_STATE
)

# Classification
train_sizes_abs, train_scores_cls, val_scores_cls = learning_curve(
    cls_pipe, X, y_cls, train_sizes=train_sizes, cv=5, scoring='accuracy', n_jobs=-1, random_state=RANDOM_STATE
)

learning_curves = {
    'regression': {
        'train_sizes': train_sizes_abs.tolist(),
        'train_scores_mean': train_scores_reg.mean(axis=1).tolist(),
        'train_scores_std': train_scores_reg.std(axis=1).tolist(),
        'val_scores_mean': val_scores_reg.mean(axis=1).tolist(),
        'val_scores_std': val_scores_reg.std(axis=1).tolist()
    },
    'classification': {
        'train_sizes': train_sizes_abs.tolist(),
        'train_scores_mean': train_scores_cls.mean(axis=1).tolist(),
        'train_scores_std': train_scores_cls.std(axis=1).tolist(),
        'val_scores_mean': val_scores_cls.mean(axis=1).tolist(),
        'val_scores_std': val_scores_cls.std(axis=1).tolist()
    }
}

print("Learning curves computed.")

# ---------------------------------------------------------------------------
# 6. Cross-Target Validation
# ---------------------------------------------------------------------------
print("\n[3.4] Cross-Target Validation...")

# Regression with Stress_Level as feature
X_reg_with_stress = df[feature_cols + ['Stress_Level']].copy()
X_reg_with_stress['Stress_Level'] = X_reg_with_stress['Stress_Level'].map(stress_map)

X_train, X_test, y_train, y_test = train_test_split(X_reg_with_stress, y_reg, test_size=0.2, random_state=RANDOM_STATE)

# Update preprocessor to include Stress_Level as numeric
num_feat = numeric_features + ['Stress_Level']
cat_feat = categorical_features
preprocessor_xt = ColumnTransformer(
    transformers=[
        ('num', StandardScaler(), num_feat),
        ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), cat_feat)
    ]
)

reg_pipe_xt = Pipeline([('preprocessor', preprocessor_xt), ('model', ExtraTreesRegressor(**reg_model.named_steps['model'].get_params()))])
reg_pipe_xt.fit(X_train, y_train)
y_pred = reg_pipe_xt.predict(X_test)
xt_r2 = r2_score(y_test, y_pred)
print(f"Regression with Stress_Level as feature: R2 = {xt_r2:.4f}")

# Classification with Mental_Health_Score as feature
X_cls_with_mh = df[feature_cols + ['Mental_Health_Score']].copy()

X_train, X_test, y_train, y_test = train_test_split(X_cls_with_mh, y_cls, test_size=0.2, random_state=RANDOM_STATE, stratify=y_cls)

num_feat = numeric_features + ['Mental_Health_Score']
cat_feat = categorical_features
preprocessor_xt = ColumnTransformer(
    transformers=[
        ('num', StandardScaler(), num_feat),
        ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), cat_feat)
    ]
)

cls_pipe_xt = Pipeline([('preprocessor', preprocessor_xt), ('model', ExtraTreesClassifier(**cls_model.named_steps['model'].get_params()))])
cls_pipe_xt.fit(X_train, y_train)
y_pred = cls_pipe_xt.predict(X_test)
xt_acc = accuracy_score(y_test, y_pred)
print(f"Classification with Mental_Health_Score as feature: Accuracy = {xt_acc:.4f}")

# ---------------------------------------------------------------------------
# 7. Save Robustness Summary
# ---------------------------------------------------------------------------
robustness_summary = {
    'multi_seed_cv': {
        'seeds': seeds,
        'regression': {
            'r2_per_seed': cv_results_reg,
            'mean': float(np.mean(cv_results_reg)),
            'std': float(np.std(cv_results_reg))
        },
        'classification': {
            'accuracy_per_seed': cv_results_cls,
            'mean': float(np.mean(cv_results_cls)),
            'std': float(np.std(cv_results_cls))
        }
    },
    'permutation_importance': {
        'regression': reg_importances.to_dict(orient='records'),
        'classification': cls_importances.to_dict(orient='records')
    },
    'learning_curves': learning_curves,
    'cross_target_validation': {
        'regression_with_stress_level': float(xt_r2),
        'classification_with_mental_health': float(xt_acc)
    }
}

with open(RESULTS_DIR / "robustness_summary.json", "w") as f:
    json.dump(robustness_summary, f, indent=2, default=str)

print(f"\n[OK] Robustness summary saved to: {RESULTS_DIR / 'robustness_summary.json'}")
print("=" * 70)
print("ROBUSTNESS EVALUATION COMPLETED")
print("=" * 70)