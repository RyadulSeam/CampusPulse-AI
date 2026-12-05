"""
CampusPulse AI — Dashboard Page 4: Explainability and Responsible AI

Aggregate-only: global SHAP importance only; no individual-level SHAP values.
Loads verified serialized model artifacts from disk with SHA-256 and RSA-PSS
signature verification; lazily invokes `scripts/provision_artifacts.py` when
missing in cloud environments, and fails closed with an unavailable state rather
than silently training unverified replacement models at runtime.
Fairness metrics with n<5 suppression. Responsible AI disclaimer displayed.
"""

from __future__ import annotations

import os
import threading
from pathlib import Path

import joblib
import plotly.graph_objects as go
import streamlit as st
from sklearn.model_selection import train_test_split

from dashboard.app import MIN_COHORT_SIZE, load_data
from scripts.provision_artifacts import _parse_allowed_hosts, provision_artifacts
from src.campuspulse.artifact_verification import (
    check_artifact_integrity,
    load_trusted_manifest,
)
from src.campuspulse.ml.explainability import create_explainability_pipeline
from src.campuspulse.ml.metrics import get_classification_metrics, get_regression_metrics

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODELS_DIR = PROJECT_ROOT / "models"
DEFAULT_MANIFEST_PATH = DEFAULT_MODELS_DIR / "artifact_manifest.json"
PROVISIONING_HINT = (
    "Run `python scripts/provision_artifacts.py --require-signature` after publishing release assets."
)
STRESS_MAP = {"Low": 0, "Medium": 1, "High": 2, "Very High": 3}

NUMERIC_FEATURES = [
    "Age",
    "Avg_Daily_Usage_Hours",
    "Daily_Unlocks",
    "Study_Hours",
    "Physical_Activity_Hours",
    "Sleep_Hours_Per_Night",
]
CATEGORICAL_FEATURES = [
    "Gender",
    "Country",
    "Academic_Level",
    "Most_Used_Platform",
    "Purpose_Of_Use",
]

_PROVISION_LOCK = threading.Lock()
_PROVISION_FAILURE_CACHE: dict[tuple[str, str, str], str] = {}


def _get_config_value(key: str, default: str = "") -> str:
    """Resolve configuration from environment variables or Streamlit secrets without exposing values."""
    env_val = os.environ.get(key)
    if env_val is not None and env_val.strip():
        return env_val.strip()
    try:
        secrets_obj = getattr(st, "secrets", None)
        if secrets_obj is not None and key in secrets_obj:
            val = secrets_obj[key]
            if val is not None and str(val).strip():
                return str(val).strip()
    except (KeyError, AttributeError, RuntimeError, TypeError, OSError, ValueError):
        return default
    return default


def _unavailable_shap_figure(message: str) -> go.Figure:
    """Build a placeholder Plotly figure when verified model artifacts are unavailable."""
    fig = go.Figure(data=[go.Scatter(x=[], y=[], mode="lines")])
    fig.add_annotation(
        text=message,
        xref="paper",
        yref="paper",
        x=0.5,
        y=0.5,
        showarrow=False,
    )
    fig.update_layout(
        title="<b>Global SHAP Feature Importance (Unavailable)</b>",
        margin=dict(l=40, r=40, t=40, b=40),
        height=400,
    )
    return fig


def _extract_pipeline_parts(artifact, fallback_feature_cols: list[str]):
    """Return (preprocessor, estimator, input_columns) for a verified saved Pipeline."""
    if hasattr(artifact, "named_steps") and "preprocessor" in artifact.named_steps and "model" in artifact.named_steps:
        preprocessor = artifact.named_steps["preprocessor"]
        estimator = artifact.named_steps["model"]
    else:
        raise ValueError("Verified artifact must be a scikit-learn Pipeline with 'preprocessor' and 'model' steps.")

    feature_cols = list(getattr(artifact, "feature_names_in_", [])) or list(fallback_feature_cols)
    if "Stress_Level" in feature_cols:
        raise ValueError("Refusing classifier/regressor artifact that includes Stress_Level as input feature.")
    return preprocessor, estimator, feature_cols


def render_explainability(
    models_dir: Path | str | None = None,
    manifest_path: Path | str | None = None,
    public_key_path: Path | str | None = None,
    auto_provision: bool | None = None,
):
    """Page 4: Explainability and Responsible AI backed strictly by verified artifacts."""
    df = load_data()

    resolved_models_dir = Path(
        models_dir
        or _get_config_value("CAMPUSPULSE_MODELS_DIR")
        or DEFAULT_MODELS_DIR
    )
    resolved_manifest_path = Path(
        manifest_path
        or _get_config_value("CAMPUSPULSE_ARTIFACT_MANIFEST_PATH")
        or (resolved_models_dir / "artifact_manifest.json")
    )

    cfg_pub_key = str(public_key_path) if public_key_path else _get_config_value("CAMPUSPULSE_ARTIFACT_MANIFEST_PUBLIC_KEY")
    default_dir_pub_key = resolved_models_dir / "artifact_manifest_public.pem"
    resolved_public_key_path: Path | None = (
        Path(cfg_pub_key)
        if cfg_pub_key
        else (default_dir_pub_key if default_dir_pub_key.exists() else None)
    )
    require_signature = (
        resolved_public_key_path is not None
        or _get_config_value("CAMPUSPULSE_ENV", "development").lower() == "production"
    )

    reg_path = resolved_models_dir / "extra_trees_regressor.joblib"
    clf_path = resolved_models_dir / "extra_trees_classifier.joblib"

    trust = load_trusted_manifest(
        resolved_manifest_path,
        public_key_path=resolved_public_key_path,
        require_signature=require_signature,
    )
    reg_status, reg_actual_sha, _ = check_artifact_integrity(
        reg_path, trust.manifest, trust.trusted, "regression"
    )
    clf_status, clf_actual_sha, _ = check_artifact_integrity(
        clf_path, trust.manifest, trust.trusted, "classification"
    )

    # Lazy cloud provisioning only when manifest+signature are trusted, a binary is missing
    # (never overwrite a corrupted "mismatch" binary), and provisioning isn't disabled.
    provision_flag = _get_config_value("CAMPUSPULSE_PROVISION_ARTIFACTS", "true").lower()
    should_provision = (
        auto_provision
        if auto_provision is not None
        else (
            provision_flag not in {"false", "0", "no"}
            and trust.trusted
            and resolved_public_key_path is not None
        )
    )
    missing_any = (not reg_path.exists()) or (not clf_path.exists())
    base_url = _get_config_value("CAMPUSPULSE_ARTIFACTS_BASE_URL") or None
    allowed_hosts = _parse_allowed_hosts(_get_config_value("CAMPUSPULSE_ARTIFACTS_ALLOWED_HOSTS"))
    cache_key = (
        str(resolved_models_dir.resolve()),
        str(resolved_manifest_path.resolve()),
        base_url or "default",
    )

    provision_note = ""
    if should_provision and trust.trusted and missing_any:
        with _PROVISION_LOCK:
            # Re-check local files inside lock to avoid duplicate downloads across threads/reruns
            if (not reg_path.exists()) or (not clf_path.exists()):
                if cache_key in _PROVISION_FAILURE_CACHE:
                    provision_note = _PROVISION_FAILURE_CACHE[cache_key]
                else:
                    rc = provision_artifacts(
                        models_dir=resolved_models_dir,
                        manifest_path=resolved_manifest_path,
                        base_url=base_url,
                        allowed_hosts=allowed_hosts,
                        public_key_path=resolved_public_key_path,
                        require_signature=require_signature,
                        verify_only=False,
                        if_enabled=False,
                    )
                    if rc != 0:
                        provision_note = (
                            "Lazy artifact download/verification failed cleanly (fail-closed); "
                            "cached for this session to avoid repeated retries."
                        )
                        _PROVISION_FAILURE_CACHE[cache_key] = provision_note
                    else:
                        _PROVISION_FAILURE_CACHE.pop(cache_key, None)

        # Re-validate manifest, RSA-PSS signature, and SHA-256 digests before any joblib.load()
        trust = load_trusted_manifest(
            resolved_manifest_path,
            public_key_path=resolved_public_key_path,
            require_signature=require_signature,
        )
        reg_status, reg_actual_sha, _ = check_artifact_integrity(
            reg_path, trust.manifest, trust.trusted, "regression"
        )
        clf_status, clf_actual_sha, _ = check_artifact_integrity(
            clf_path, trust.manifest, trust.trusted, "classification"
        )

    fallback_features = NUMERIC_FEATURES + CATEGORICAL_FEATURES
    y_reg = df["Mental_Health_Score"]
    y_clf = (df["Stress_Level"].map(STRESS_MAP) >= 2).astype(int)

    # --- Regression artifact verification, evaluation, and global SHAP ---
    regression_sha: str | None = None
    reg_metrics: dict[str, float | None] = {"r2": None, "rmse": None, "mae": None}
    global_importance: dict[str, float] = {}
    fig_shap: go.Figure

    if reg_status == "verified":
        try:
            reg_artifact = joblib.load(reg_path)
            reg_preprocessor, reg_estimator, reg_cols = _extract_pipeline_parts(
                reg_artifact, fallback_features
            )
            X_reg = df[reg_cols]
            X_reg_train, X_reg_test, _, y_reg_test = train_test_split(
                X_reg, y_reg, test_size=0.2, random_state=42
            )
            y_reg_pred = reg_artifact.predict(X_reg_test)
            reg_metrics = get_regression_metrics(y_reg_test, y_reg_pred)
            regression_sha = reg_actual_sha

            pipeline = create_explainability_pipeline(
                reg_preprocessor,
                reg_estimator,
                random_state=42,
                training_data=X_reg_train,
                require_training_data=True,
            )
            global_importance = pipeline.compute_global_importance()
            top_features = list(global_importance.items())[:10]
            fig_shap = go.Figure(
                data=[
                    go.Bar(
                        y=[f[0] for f in top_features],
                        x=[f[1] for f in top_features],
                        orientation="h",
                        marker_color="#2D3748",
                    )
                ]
            )
            fig_shap.update_layout(
                title="<b>Top 10 Global SHAP Feature Importance (ExtraTreesRegressor)</b>",
                xaxis_title="Mean |SHAP value|",
                yaxis_title="Feature",
                font=dict(family="Inter, sans-serif", size=11),
                margin=dict(l=40, r=40, t=40, b=40),
                height=500,
            )
        except Exception as exc:
            reg_status = "unavailable"
            regression_sha = None
            reg_metrics = {"r2": None, "rmse": None, "mae": None}
            global_importance = {}
            fig_shap = _unavailable_shap_figure(
                f"Verified regression artifact evaluation failed: {exc}"
            )
    else:
        detail = f" {provision_note}" if provision_note else ""
        fig_shap = _unavailable_shap_figure(
            f"Verified regression model unavailable (status: {reg_status}).{detail} {PROVISIONING_HINT}"
        )

    # --- Classification artifact verification, evaluation, and demographic fairness ---
    classification_sha: str | None = None
    clf_metrics: dict[str, float | None] = {
        "accuracy": None,
        "f1_weighted": None,
        "f1_macro": None,
    }
    fairness: dict[str, dict] = {"gender": {}, "academic_level": {}, "country": {}}

    if clf_status == "verified":
        try:
            clf_artifact = joblib.load(clf_path)
            clf_preprocessor, clf_estimator, clf_cols = _extract_pipeline_parts(
                clf_artifact, fallback_features
            )
            X_clf = df[clf_cols]
            X_clf_train, X_clf_test, _, y_clf_test = train_test_split(
                X_clf, y_clf, test_size=0.2, random_state=42, stratify=y_clf
            )
            y_clf_pred = clf_artifact.predict(X_clf_test)
            clf_metrics = get_classification_metrics(y_clf_test, y_clf_pred)
            classification_sha = clf_actual_sha

            clf_pipeline = create_explainability_pipeline(
                clf_preprocessor,
                clf_estimator,
                random_state=42,
                training_data=X_clf_train,
                require_training_data=True,
            )
            fairness = clf_pipeline.compute_demographic_fairness(df)
        except Exception:
            clf_status = "unavailable"
            classification_sha = None
            clf_metrics = {"accuracy": None, "f1_weighted": None, "f1_macro": None}
            fairness = {"gender": {}, "academic_level": {}, "country": {}}

    disclaimer = (
        "CampusPulse AI provides aggregate, research-grade insights only. "
        "It does not constitute a clinical diagnosis, must not be used to "
        "rank individual students, and all model outputs are for research "
        "purposes exclusively. See docs/governance/RESPONSIBLE_AI.md."
    )

    shap_config = {
        "explainer": "TreeExplainer",
        "feature_perturbation": "interventional",
        "model_output": "raw",
        "background_samples": 20,
        "explanation_samples": 200,
        "random_seed": 42,
        "aggregate_only": True,
        "no_individual_shap": True,
        "feature_interactions_supported": False,
    }

    all_verified = reg_status == "verified" and clf_status == "verified"
    artifact_status = {
        "regression": reg_status,
        "classification": clf_status,
        "manifest_trusted": trust.trusted,
        "signature_enforced": require_signature,
        "status_message": (
            "Verified pre-trained artifacts loaded."
            if all_verified
            else (
                f"Artifacts not fully verified (regression={reg_status}, classification={clf_status})."
                f"{(' ' + provision_note) if provision_note else ''} {PROVISIONING_HINT}"
            )
        ),
    }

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
        "artifact_status": artifact_status,
        "min_cohort_size": MIN_COHORT_SIZE,
    }
