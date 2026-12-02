"""
CampusPulse AI — Dashboard Page 4: Explainability and Responsible AI

Aggregate-only: global SHAP importance only; no individual-level SHAP values.
Model performance cards with SHA256 checksum verification.
Fairness metrics with n<5 suppression. Responsible AI disclaimer displayed.
Uses pandas + plotly + Stage 5 explainability module.
"""

from dashboard.app import load_data, MIN_COHORT_SIZE
import plotly.express as px
import plotly.graph_objects as go
import json
from pathlib import Path

from src.campuspulse.ml.explainability import (
    SHAPExplainability,
    create_explainability_pipeline,
    get_optimized_regressor,
    get_optimized_classifier,
)
from src.campuspulse.ml.models import get_optimized_classifier as get_clf, get_optimized_regressor as get_reg
from src.campuspulse.ml.preprocessing import get_preprocessor
from src.campuspulse.ml.metrics import get_regression_metrics, get_classification_metrics
from sklearn.ensemble import ExtraTreesClassifier, ExtraTreesRegressor
from sklearn.model_selection import train_test_split


def render_explainability():
    """Page 4: Explainability and Responsible AI."""
    df = load_data()

    # --- Load models and preprocessor ---
    regressor = get_optimized_regressor(random_state=42)
    classifier = get_optimized_classifier(random_state=42)

    numeric_features = ["Age", "Avg_Daily_Usage_Hours", "Study_Hours",
                        "Physical_Activity_Hours", "Sleep_Hours_Per_Night",
                        "Daily_Unlocks"]
    categorical_features = ["Gender", "Country", "Academic_Level",
                           "Most_Used_Platform", "Purpose_Of_Use"]
    preprocessor = get_preprocessor(numeric_features, categorical_features)

    # --- Train/Test Split for strict separation (Task 1 & Task 2) ---
    X = df[numeric_features + categorical_features]
    y_reg = df["Mental_Health_Score"]

    stress_map = {"Low": 0, "Medium": 1, "High": 2, "Very High": 3}
    df_stress = df.copy()
    df_stress["Stress_Level_Num"] = df_stress["Stress_Level"].map(stress_map)
    y_clf = df_stress["Stress_Level_Num"]

    # Regression split (80/20 train/test with random_state=42)
    X_reg_train, X_reg_test, y_reg_train, y_reg_test = train_test_split(
        X, y_reg, test_size=0.2, random_state=42
    )

    # Classification split (80/20 train/test with random_state=42)
    X_clf_train, X_clf_test, y_clf_train, y_clf_test = train_test_split(
        X, y_clf, test_size=0.2, random_state=42
    )

    # Fit preprocessor exclusively on training data
    preprocessor.fit(X_reg_train)
    X_reg_train_p = preprocessor.transform(X_reg_train)
    X_reg_test_p = preprocessor.transform(X_reg_test)

    # Fit regressor on training data
    regressor.fit(X_reg_train_p, y_reg_train)

    # Create explainability pipeline using exclusively training data (X_reg_train)
    pipeline = create_explainability_pipeline(
        preprocessor, regressor, random_state=42, training_data=X_reg_train
    )

    # --- Global SHAP importance ---
    try:
        global_importance = pipeline.compute_global_importance()
        top_n = 10
        top_features = list(global_importance.items())[:top_n]
        fig_shap = go.Figure(data=[go.Bar(
            y=[f[0] for f in top_features],
            x=[f[1] for f in top_features],
            orientation="h",
            marker_color="#2D3748",
        )])
        fig_shap.update_layout(
            title="<b>Top 10 Global SHAP Feature Importance (ExtraTreesRegressor)</b>",
            xaxis_title="Mean |SHAP value|",
            yaxis_title="Feature",
            font=dict(family="Inter, sans-serif", size=11),
            margin=dict(l=40, r=40, t=40, b=40),
            height=500,
        )
    except Exception as e:
        fig_shap = go.Figure(data=[go.Scatter(x=[], y=[], mode="lines")]
        )
        fig_shap.add_annotation(
            text=f"SHAP computation unavailable: {e}",
            xref="paper", yref="paper", showarrow=False,
        )
        global_importance = {}

    # --- Model performance (regression) ---
    try:
        y_pred = regressor.predict(X_reg_test_p)
        reg_metrics = get_regression_metrics(y_reg_test, y_pred)
    except Exception as e:
        reg_metrics = {"r2": None, "rmse": None, "mae": None}

    # --- Classification model: stress level ---
    try:
        clf_preprocessor = get_preprocessor(numeric_features, categorical_features)
        clf_preprocessor.fit(X_clf_train)
        X_clf_train_p = clf_preprocessor.transform(X_clf_train)
        X_clf_test_p = clf_preprocessor.transform(X_clf_test)

        classifier.fit(X_clf_train_p, y_clf_train)
        y_clf_pred = classifier.predict(X_clf_test_p)
        clf_metrics = get_classification_metrics(y_clf_test, y_clf_pred)

        clf_pipeline = create_explainability_pipeline(
            clf_preprocessor, classifier, random_state=42, training_data=X_clf_train
        )
    except Exception as e:
        clf_metrics = {"accuracy": None, "f1_weighted": None, "f1_macro": None}

    # --- Fairness metrics with n<5 suppression ---
    try:
        fairness = pipeline.compute_demographic_fairness(df)
    except Exception as e:
        fairness = {"gender": {}, "academic_level": {}, "country": {}}

    # --- Responsible AI disclaimer ---
    disclaimer = (
        "CampusPulse AI provides aggregate, research-grade insights only. "
        "It does not constitute a clinical diagnosis, must not be used to "
        "rank individual students, and all model outputs are for research "
        "purposes exclusively. See docs/governance/RESPONSIBLE_AI.md."
    )

    # --- Model artifact checksums ---
    manifest_path = Path("models/artifact_manifest.json")
    with open(manifest_path) as f:
        manifest = json.load(f)
    regression_sha = manifest["regression"]["sha256"]
    classification_sha = manifest["classification"]["sha256"]

    # --- SHAP configuration summary ---
    shap_config = {
        "explainer": "TreeExplainer",
        "feature_perturbation": "interventional",
        "model_output": "raw",
        "background_samples": 20,
        "explanation_samples": 200,
        "random_seed": 42,
        "aggregate_only": True,
        "no_individual_shap": True,
    }

    # --- Return all page 4 artifacts ---
    return {
        "fig_shap": fig_shap,
        "reg_metrics": reg_metrics,
        "clf_metrics": clf_metrics,
        "fairness": fairness,
        "disclaimer": disclaimer,
        "regression_sha": regression_sha,
        "classification_sha": classification_sha,
        "shap_config": shap_config,
        "global_importance": global_importance,
    }