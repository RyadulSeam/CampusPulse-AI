import pathlib
import sys

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_squared_error,
    r2_score,
)
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, OneHotEncoder, StandardScaler
from xgboost import XGBClassifier, XGBRegressor

print("=== CAMPUSPULSE AI — PHASE 1B BASELINE EXPERIMENTS ===")

# Portable project root discovery
PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "raw" / "Student Social Media And Mental Health Impact.csv"

print(f"Project root resolved: {PROJECT_ROOT}")
print(f"Loading dataset from: {DATA_PATH}")

if not DATA_PATH.exists():
    raise FileNotFoundError(f"Dataset not found at {DATA_PATH}. Please place the CSV file in data/raw/.")

df = pd.read_csv(DATA_PATH)
print(f"Dataset loaded successfully: {df.shape[0]} rows, {df.shape[1]} columns")

feature_cols = [c for c in df.columns if c not in ['Mental_Health_Score', 'Stress_Level']]
numeric_features = df[feature_cols].select_dtypes(include=['int64', 'float64']).columns.tolist()
categorical_features = df[feature_cols].select_dtypes(include=['object', 'category', 'str']).columns.tolist()

preprocessor = ColumnTransformer(
    transformers=[
        ('num', StandardScaler(), numeric_features),
        ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), categorical_features)
    ]
)

# Split data for Regression (Target: Mental_Health_Score)
X = df[feature_cols]
y_reg = df['Mental_Health_Score']

X_train_r, X_test_r, y_train_r, y_test_r = train_test_split(X, y_reg, test_size=0.2, random_state=42)

print("\n--- REGRESSION BASELINES (Target: Mental_Health_Score) ---")
reg_models = {
    "LinearRegression": LinearRegression(),
    "Ridge": Ridge(alpha=1.0, random_state=42),
    "RandomForestRegressor": RandomForestRegressor(n_estimators=100, random_state=42),
    "XGBRegressor": XGBRegressor(n_estimators=100, random_state=42, eval_metric='rmse')
}

for name, model in reg_models.items():
    pipe = Pipeline(steps=[('preprocessor', preprocessor), ('model', model)])
    pipe.fit(X_train_r, y_train_r)
    y_pred = pipe.predict(X_test_r)
    mse = mean_squared_error(y_test_r, y_pred)
    rmse = np.sqrt(mse)
    r2 = r2_score(y_test_r, y_pred)

    cv_scores = cross_val_score(pipe, X, y_reg, cv=5, scoring='r2')

    print(f"Model: {name}")
    print(f"  Test RMSE: {rmse:.4f}")
    print(f"  Test R²:   {r2:.4f}")
    print(f"  5-Fold CV R²: {cv_scores.mean():.4f} +/- {cv_scores.std():.4f}")

# Split data for Classification (Target: Stress_Level)
y_cls_raw = df['Stress_Level']
le = LabelEncoder()
y_cls = le.fit_transform(y_cls_raw)
print(f"\nStress_Level classes: {le.classes_} -> encoded as {np.unique(y_cls)}")

X_train_c, X_test_c, y_train_c, y_test_c = train_test_split(X, y_cls, test_size=0.2, random_state=42, stratify=y_cls)

print("\n--- CLASSIFICATION BASELINES (Target: Stress_Level) ---")
cls_models = {
    "LogisticRegression": LogisticRegression(max_iter=1000, random_state=42),
    "RandomForestClassifier": RandomForestClassifier(n_estimators=100, random_state=42),
    "XGBClassifier": XGBClassifier(n_estimators=100, random_state=42, eval_metric='mlogloss')
}

for name, model in cls_models.items():
    pipe = Pipeline(steps=[('preprocessor', preprocessor), ('model', model)])
    pipe.fit(X_train_c, y_train_c)
    y_pred = pipe.predict(X_test_c)
    acc = accuracy_score(y_test_c, y_pred)
    f1 = f1_score(y_test_c, y_pred, average='weighted')

    cv_scores = cross_val_score(pipe, X, y_cls, cv=5, scoring='accuracy')

    print(f"Model: {name}")
    print(f"  Test Accuracy: {acc:.4f}")
    print(f"  Test F1 (weighted): {f1:.4f}")
    print(f"  5-Fold CV Accuracy: {cv_scores.mean():.4f} +/- {cv_scores.std():.4f}")

print("\n=== BASELINE EXPERIMENTS COMPLETED SUCCESSFULLY ===")
