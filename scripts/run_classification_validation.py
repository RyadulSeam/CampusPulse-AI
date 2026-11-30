#!/usr/bin/env python
"""
CAMPUSPULSE AI — STAGE 4: CLASSIFICATION MODEL EXPERIMENTS
Phase 4.4: Classification Model Experiments
Target: Stress_Level
"""

import json
import pathlib

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import (
    ExtraTreesClassifier,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, label_binarize
from xgboost import XGBClassifier

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "raw" / "Student Social Media And Mental Health Impact.csv"
RESULTS_DIR = PROJECT_ROOT / "reports" / "model_validation" / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42

# ---------------------------------------------------------------------------
# 1. Data Loading
# ---------------------------------------------------------------------------
print("=" * 70)
print("CAMPUSPULSE AI — STAGE 4: CLASSIFICATION MODEL EXPERIMENTS")
print("=" * 70)

df = pd.read_csv(DATA_PATH)
print(f"Dataset loaded: {df.shape[0]} rows × {df.shape[1]} columns")

# ---------------------------------------------------------------------------
# 2. Feature Selection
# ---------------------------------------------------------------------------
feature_cols = [c for c in df.columns if c not in ['Mental_Health_Score', 'Stress_Level']]
numeric_features = df[feature_cols].select_dtypes(include=['int64', 'float64']).columns.tolist()
categorical_features = df[feature_cols].select_dtypes(include=['object', 'category', 'str']).columns.tolist()

print(f"Features selected: {feature_cols}")

# ---------------------------------------------------------------------------
# 3. Target Encoding (Ordinal)
# ---------------------------------------------------------------------------
stress_order = ["Low", "Medium", "High", "Very High"]
stress_map = {level: idx for idx, level in enumerate(stress_order)}
df['Stress_Level_Encoded'] = df['Stress_Level'].map(stress_map)

print(f"\nStress_Level classes: {stress_order} -> encoded as {list(stress_map.values())}")
print("Class distribution:")
for level in stress_order:
    count = (df['Stress_Level'] == level).sum()
    print(f"  {level}: {count} ({count/len(df)*100:.1f}%)")

# ---------------------------------------------------------------------------
# 4. Train/Test Split (Stratified)
# ---------------------------------------------------------------------------
X = df[feature_cols]
y_cls = df['Stress_Level_Encoded']

X_train, X_test, y_train, y_test = train_test_split(
    X, y_cls, test_size=0.2, random_state=RANDOM_STATE, stratify=y_cls
)

print(f"\nTrain set: {X_train.shape[0]} samples")
print(f"Test set: {X_test.shape[0]} samples")
print(f"Train class distribution: {np.bincount(y_train)}")
print(f"Test class distribution: {np.bincount(y_test)}")

# ---------------------------------------------------------------------------
# 5. Preprocessor Pipeline
# ---------------------------------------------------------------------------
preprocessor = ColumnTransformer(
    transformers=[
        ('num', StandardScaler(), numeric_features),
        ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), categorical_features)
    ]
)

# ---------------------------------------------------------------------------
# 6. Model Definitions
# ---------------------------------------------------------------------------
cls_models = {
    "DummyClassifier (most_frequent)": DummyClassifier(strategy="most_frequent"),
    "LogisticRegression": LogisticRegression(max_iter=1000, random_state=RANDOM_STATE),
    "RandomForestClassifier": RandomForestClassifier(n_estimators=100, random_state=RANDOM_STATE),
    "ExtraTreesClassifier": ExtraTreesClassifier(n_estimators=100, random_state=RANDOM_STATE),
    "HistGradientBoostingClassifier": HistGradientBoostingClassifier(max_iter=100, random_state=RANDOM_STATE),
    "XGBClassifier": XGBClassifier(n_estimators=100, random_state=RANDOM_STATE, eval_metric='mlogloss')
}

# ---------------------------------------------------------------------------
# 7. Model Training and Evaluation
# ---------------------------------------------------------------------------
print("\n" + "-" * 70)
print("CLASSIFICATION MODEL RESULTS")
print("-" * 70)

results = []
confusion_matrices = {}

for name, model in cls_models.items():
    pipe = Pipeline(steps=[('preprocessor', preprocessor), ('model', model)])
    pipe.fit(X_train, y_train)

    y_pred_train = pipe.predict(X_train)
    y_pred_test = pipe.predict(X_test)

    # Metrics
    acc_train = accuracy_score(y_train, y_pred_train)
    acc_test = accuracy_score(y_test, y_pred_test)
    precision_macro = precision_score(y_test, y_pred_test, average='macro', zero_division=0)
    recall_macro = recall_score(y_test, y_pred_test, average='macro', zero_division=0)
    f1_macro = f1_score(y_test, y_pred_test, average='macro', zero_division=0)
    f1_weighted = f1_score(y_test, y_pred_test, average='weighted', zero_division=0)

    # ROC-AUC (macro, one-vs-rest) - only if predict_proba available
    roc_auc = None
    if hasattr(pipe.named_steps['model'], 'predict_proba'):
        try:
            y_proba = pipe.predict_proba(X_test)
            classes = np.unique(y_cls)
            if len(classes) > 2:
                y_test_bin = label_binarize(y_test, classes=classes)
                roc_auc = roc_auc_score(y_test_bin, y_proba, average='macro', multi_class='ovr')
        except (ValueError, TypeError, RuntimeError):
            roc_auc = None

    # Cross-validation on training data
    cv_scores = cross_val_score(pipe, X_train, y_train, cv=5, scoring='accuracy', n_jobs=-1)
    cv_mean = cv_scores.mean()
    cv_std = cv_scores.std()

    gap = acc_train - cv_mean

    results.append({
        'Model': name,
        'Train Acc': acc_train,
        'Test Acc': acc_test,
        'Precision (macro)': precision_macro,
        'Recall (macro)': recall_macro,
        'F1 (macro)': f1_macro,
        'F1 (weighted)': f1_weighted,
        'ROC-AUC (macro)': roc_auc if roc_auc is not None else 'N/A',
        'CV Mean Acc': cv_mean,
        'CV Std Acc': cv_std,
        'Generalization Gap': gap
    })

    confusion_matrices[name] = confusion_matrix(y_test, y_pred_test).tolist()

    print(f"\nModel: {name}")
    print(f"  Train Acc: {acc_train:.4f}")
    print(f"  Test Acc:  {acc_test:.4f}")
    print(f"  F1 (macro): {f1_macro:.4f}")
    print(f"  F1 (weighted): {f1_weighted:.4f}")
    if roc_auc is not None:
        print(f"  ROC-AUC (macro): {roc_auc:.4f}")
    print(f"  CV Mean Acc: {cv_mean:.4f} ± {cv_std:.4f}")
    print(f"  Gap (Train - CV): {gap:.4f}")

# ---------------------------------------------------------------------------
# 8. Results Table
# ---------------------------------------------------------------------------
results_df = pd.DataFrame(results)
print("\n" + "=" * 70)
print("SUMMARY TABLE")
print("=" * 70)
print(results_df.to_string(index=False))

# Save results
results_df.to_csv(RESULTS_DIR / "classification_results.csv", index=False)
print(f"\n[OK] Saved results to: {RESULTS_DIR / 'classification_results.csv'}")

with open(RESULTS_DIR / "classification_results.json", "w") as f:
    json.dump(results_df.to_dict(orient='records'), f, indent=2, default=str)
print(f"[OK] Saved JSON to: {RESULTS_DIR / 'classification_results.json'}")

with open(RESULTS_DIR / "confusion_matrices.json", "w") as f:
    json.dump(confusion_matrices, f, indent=2)
print(f"[OK] Saved confusion matrices to: {RESULTS_DIR / 'confusion_matrices.json'}")

# ---------------------------------------------------------------------------
# 9. Detailed Report for Best Model (ExtraTrees)
# ---------------------------------------------------------------------------
print("\n" + "=" * 70)
print("DETAILED CLASSIFICATION REPORT — ExtraTreesClassifier")
print("=" * 70)
best_pipe = Pipeline(steps=[('preprocessor', preprocessor), ('model', ExtraTreesClassifier(n_estimators=100, random_state=RANDOM_STATE))])
best_pipe.fit(X_train, y_train)
y_pred_best = best_pipe.predict(X_test)
print(classification_report(y_test, y_pred_best, target_names=stress_order, zero_division=0))

print("\n" + "=" * 70)
print("CLASSIFICATION EXPERIMENTS COMPLETED")
print("=" * 70)
