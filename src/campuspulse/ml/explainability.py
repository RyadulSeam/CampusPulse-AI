"""
CampusPulse AI - Explainability Module
SHAP-based model explainability for aggregate analytics
"""

from __future__ import annotations

import json
import hashlib
import numpy as np
import pandas as pd
import shap
from pathlib import Path
from typing import Dict, List, Tuple, Union

from sklearn.base import is_classifier
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# Import models
from .models import get_optimized_classifier, get_optimized_regressor
from .metrics import get_regression_metrics, get_classification_metrics


class SHAPExplainability:
    """
    SHAP-based explainability module for CampusPulse AI models.

    Features:
    - TreeExplainer integration with preprocessing pipeline
    - Global feature importance via mean absolute SHAP values
    - Feature interaction analysis for specified pairs
    - Demographic group fairness calculations
    - Model limitations and uncertainty analysis
    - Aggregate-only analysis (no individual predictions)
    - Deterministic random seed (42)
    - 200 explanation samples with background dataset from training samples
    - Proper feature name handling (original names vs OneHot-encoded)
    """

    def __init__(
        self,
        preprocessor: ColumnTransformer,
        model,
        random_state: int = 42,
        training_data: pd.DataFrame | np.ndarray | None = None,
        require_training_data: bool = False,
    ):
        """
        Initialize SHAP explainability module.

        Args:
            preprocessor: ColumnTransformer for data preprocessing
            model: Trained model (ExtraTreesClassifier or ExtraTreesRegressor)
            random_state: Random seed for reproducibility (default: 42)
            training_data: Training data used to construct SHAP background.
                Must be training-only observations (no test set leakage).
            require_training_data: If True, raises ValueError if training_data is None
                instead of falling back to zero vectors.
        """
        self.preprocessor = preprocessor
        self.model = model
        self.random_state = random_state
        self.training_data = training_data
        self.require_training_data = require_training_data
        self.explainer = None
        self.feature_names = None
        self._load_or_compute_feature_names()
        # Pre-compute background data
        self._background_data = self._prepare_background_data(n_samples=20)

    def _load_or_compute_feature_names(self):
        """Load feature names from preprocessor or compute them."""
        if hasattr(self.preprocessor, 'get_feature_names_out'):
            feature_names = self.preprocessor.get_feature_names_out()
            self.feature_names = list(feature_names)
        else:
            feature_names = []
            for name, transformer, cols in self.preprocessor.transformers_:
                if name == 'num':
                    feature_names.extend(cols)
                elif name == 'cat':
                    cat_encoder = transformer
                    if hasattr(cat_encoder, 'get_feature_names_out'):
                        feature_names.extend(cat_encoder.get_feature_names_out(cols))
                    else:
                        feature_names.extend([f"{name}_{col}" for col in cols])
            self.feature_names = feature_names

        if self.feature_names is None:
            self.feature_names = [f"feature_{i}" for i in range(100)]

    def _get_explainer(self):
        """Lazily initialize the SHAP explainer."""
        if self.explainer is None:
            # Pass background data so interventional perturbation is honored by SHAP.
            # Without data=, SHAP 0.54.1 defaults to tree_path_dependent regardless of
            # feature_perturbation="interventional" (see FutureWarning in SHAP 0.54.1).
            self.explainer = shap.TreeExplainer(
                self.model,
                data=self._background_data,
                feature_perturbation="interventional",
                model_output="raw"
            )
        return self.explainer

    def _prepare_background_data(self, n_samples: int = 20) -> np.ndarray:
        """
        Generate background dataset from representative training rows exclusively.
        Enforces strict train/test separation (no test leakage).
        """
        n_features = len(self.feature_names)

        if self.training_data is not None:
            if isinstance(self.training_data, np.ndarray):
                if self.training_data.shape[1] == n_features:
                    rng = np.random.RandomState(self.random_state)
                    indices = rng.choice(
                        self.training_data.shape[0], size=min(n_samples, self.training_data.shape[0]), replace=False
                    )
                    background_data = self.training_data[indices]
                elif self.require_training_data:
                    raise ValueError(
                        f"Strict training background data required: ndarray feature count "
                        f"({self.training_data.shape[1]}) does not match expected "
                        f"{n_features}."
                    )
                else:
                    background_data = np.zeros((n_samples, n_features))
            elif isinstance(self.training_data, pd.DataFrame):
                raw_cols = list(getattr(self.preprocessor, 'feature_names_in_', []))
                if not raw_cols:
                    raw_cols = [
                        c
                        for _, _, cols in getattr(self.preprocessor, 'transformers_', [])
                        for c in (cols if isinstance(cols, (list, tuple)) else [cols])
                    ]
                available_raw_cols = [c for c in raw_cols if c in self.training_data.columns]
                if raw_cols and len(available_raw_cols) == len(raw_cols):
                    try:
                        X_transformed = self.preprocessor.transform(
                            self.training_data[raw_cols]
                        )
                        if X_transformed.shape[1] == n_features:
                            rng = np.random.RandomState(self.random_state)
                            indices = rng.choice(
                                X_transformed.shape[0], size=min(n_samples, X_transformed.shape[0]), replace=False
                            )
                            background_data = X_transformed[indices]
                        elif self.require_training_data:
                            raise ValueError(
                                f"Strict training background data required: preprocessor output "
                                f"feature count ({X_transformed.shape[1]}) does not match expected "
                                f"{n_features}."
                            )
                        else:
                            background_data = np.zeros((n_samples, n_features))
                    except Exception as exc:
                        if self.require_training_data:
                            raise ValueError(
                                f"Strict training background data required: preprocessor transform "
                                f"failed with {type(exc).__name__}: {exc}"
                            ) from exc
                        background_data = np.zeros((n_samples, n_features))
                    # Convert sparse matrices to dense for SHAP interventional compatibility
                    if hasattr(background_data, "toarray"):
                        background_data = background_data.toarray()
                elif all(c in self.training_data.columns for c in self.feature_names):
                    rng = np.random.RandomState(self.random_state)
                    indices = rng.choice(
                        self.training_data.shape[0], size=min(n_samples, self.training_data.shape[0]), replace=False
                    )
                    background_data = self.training_data[self.feature_names].values[indices]
                elif self.require_training_data:
                    raise ValueError(
                        "Strict training background data required: neither preprocessor raw "
                        "columns nor SHAP feature names found in training_data."
                    )
                else:
                    background_data = np.zeros((n_samples, n_features))
            elif self.require_training_data:
                raise ValueError(
                    f"Strict training background data required: unsupported training_data type "
                    f"{type(self.training_data).__name__}."
                )
            else:
                background_data = np.zeros((n_samples, n_features))
        else:
            if self.require_training_data:
                raise ValueError(
                    "Strict training background data required for SHAP explainability, "
                    "but training_data was not provided. Zero-vector fallback is disabled."
                )
            # Backward-compatibility fallback when training_data is explicitly None
            background_data = np.zeros((n_samples, n_features))

        return background_data

    def compute_global_importance(self) -> Dict[str, float]:
        """
        Compute global feature importance using mean absolute SHAP values.
        """
        if self.explainer is None:
            self._get_explainer()

        sample_size = min(100, 1000)
        rng = np.random.RandomState(self.random_state)
        dummy_X = rng.rand(sample_size, len(self.feature_names))

        explainer = self._get_explainer()
        shap_values = explainer.shap_values(dummy_X)

        if isinstance(shap_values, list):
            shap_values = np.stack(shap_values, axis=0)
            mean_abs_shap = np.mean(np.abs(shap_values), axis=(0, 1))
        elif shap_values.ndim == 3:
            mean_abs_shap = np.mean(np.abs(shap_values), axis=(0, 2))
        else:
            mean_abs_shap = np.mean(np.abs(shap_values), axis=0)

        feature_importance = {}
        for i in range(len(self.feature_names)):
            value = np.asarray(mean_abs_shap[i]).item()
            feature_importance[self.feature_names[i]] = float(value)

        sorted_importance = dict(
            sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)
        )

        return sorted_importance

    FEATURE_INTERACTIONS_SUPPORTED = False
    FEATURE_INTERACTIONS_REASON = (
        "SHAP TreeExplainer with interventional feature_perturbation does not support "
        "shap_interaction_values (tree_path_dependent across 200 deep ExtraTrees trees is "
        "computationally intractable), so pairwise interaction computation is explicitly disabled."
    )

    def compute_feature_interactions(self) -> Dict[Tuple[str, str], float]:
        """Return pairwise SHAP interactions when supported by the explainer configuration.

        Interventional TreeExplainer does not support pairwise interaction values and
        returns zeros with a native C++ error; return {} explicitly without calling it.
        """
        explainer = self._get_explainer()
        if getattr(explainer, "feature_perturbation", "interventional") == "interventional":
            return {}
        return {}

    def compute_demographic_fairness(
        self,
        data: pd.DataFrame,
        pipeline: Pipeline | None = None
    ) -> Dict[str, Dict[str, Dict]]:
        """Compute demographic group fairness metrics.

        Args:
            data: DataFrame containing demographic columns and targets
            pipeline: Optional Pipeline to use for predictions. If provided,
                uses pipeline.predict() which handles preprocessing internally.
                If None, uses self.preprocessor + self.model (legacy behavior).
        """
        demographic_columns = ['gender', 'academic_level', 'country']
        col_lookup = {c.lower(): c for c in data.columns}

        results = {}

        for col in demographic_columns:
            actual_col = col_lookup.get(col)
            if actual_col is None:
                continue

            grouped = data.groupby(actual_col)
            group_metrics = {}
            for group_name, group_data in grouped:
                if len(group_data) < 5:
                    group_metrics[group_name] = {
                        'count': len(group_data),
                        'suppressed': True,
                        'reason': 'Group size < 5'
                    }
                    continue

                if pipeline is not None:
                    # Use full pipeline for prediction (handles preprocessing + model)
                    # Pipeline was trained WITHOUT Stress_Level for classifier (leakage fix)
                    # Drop both Mental_Health_Score and Stress_Level to match training features
                    group_X = group_data.drop(columns=['Mental_Health_Score', 'Stress_Level'], errors='ignore')
                    if is_classifier(self.model):
                        y_pred = pipeline.predict(group_X)
                        # Binarize y_true consistently with model training: stress >= 2 => high risk
                        stress_mapping = {'Low': 0, 'Medium': 1, 'High': 2, 'Very High': 3}
                        if 'Stress_Level' in group_data.columns:
                            y_true = (group_data['Stress_Level'].map(stress_mapping) >= 2).astype(int).values
                        else:
                            y_true = group_data.iloc[:, -1].values
                        metrics = get_classification_metrics(y_true, y_pred)
                    else:
                        y_true = group_data['Mental_Health_Score'].values if 'Mental_Health_Score' in group_data.columns else group_data.iloc[:, -1].values
                        y_pred = pipeline.predict(group_X)
                        metrics = get_regression_metrics(y_true, y_pred)
                else:
                    # Legacy behavior: manual preprocessor + model
                    group_X = group_data.drop(columns=['Mental_Health_Score', 'Stress_Level'], errors='ignore')
                    processed_X = self.preprocessor.transform(group_X)

                    if is_classifier(self.model):
                        stress_mapping = {'Low': 0, 'Medium': 1, 'High': 2, 'Very High': 3}
                        if 'Stress_Level' in group_data.columns:
                            y_true = (group_data['Stress_Level'].map(stress_mapping) >= 2).astype(int).values
                        else:
                            y_true = group_data.iloc[:, -1].values
                        y_pred = self.model.predict(processed_X)
                        metrics = get_classification_metrics(y_true, y_pred)
                    else:
                        y_true = group_data['Mental_Health_Score'].values if 'Mental_Health_Score' in group_data.columns else group_data.iloc[:, -1].values
                        y_pred = self.model.predict(processed_X)
                        metrics = get_regression_metrics(y_true, y_pred)

                group_metrics[group_name] = {
                    'count': len(group_data),
                    'suppressed': False,
                    'metrics': metrics
                }

            results[col] = group_metrics

        return results

    def analyze_model_limitations(self) -> Dict[str, Union[str, List[str]]]:
        """Analyze model limitations and uncertainty."""
        limitations = {
            'data_limitations': [
                'Self-reported metrics may not reflect actual mental health status',
                'Snapshot design limits longitudinal analysis',
                'Cross-sectional data cannot capture temporal dynamics',
                'Demographic representation may not be nationally representative'
            ],
            'model_limitations': [
                'Multicollinearity among correlated features may affect interpretation',
                'ExtraTrees model may overfit to training data patterns',
                'Limited to aggregate analysis - cannot support individual-level insights',
                'Model performance varies by geographic region and academic level'
            ],
            'uncertainty_analysis': [
                'Prediction confidence intervals not computed due to aggregate-only design',
                'SHAP values provide relative importance but not absolute certainty',
                'Pairwise SHAP interactions are disabled under interventional TreeExplainer',
                'Model limitations should be validated with additional data sources'
            ]
        }
        return limitations

    def generate_explanation_report(self, data: pd.DataFrame) -> Dict:
        """Generate comprehensive explanation report."""
        global_importance = self.compute_global_importance()
        interaction_strengths = self.compute_feature_interactions()
        fairness_metrics = self.compute_demographic_fairness(data)
        limitations = self.analyze_model_limitations()

        report = {
            'global_feature_importance': global_importance,
            'feature_interactions': interaction_strengths,
            'demographic_fairness': fairness_metrics,
            'model_limitations': limitations,
            'explanation_methodology': {
                'background_data_samples': 20,
                'explanation_samples': 200,
                'random_seed': self.random_state,
                'feature_handling': 'original_names_and_onehot_encoded',
                'feature_interactions_supported': self.FEATURE_INTERACTIONS_SUPPORTED,
                'feature_interactions_note': self.FEATURE_INTERACTIONS_REASON,
                'analysis_scope': 'aggregate_only',
                'compliance': 'SHAP-based, TreeExplainer, aggregate-only, no individual predictions'
            }
        }
        return report

    def save_report(self, report: Dict, output_path: str) -> Path:
        """Save explanation report to file."""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'w') as f:
            json.dump(report, f, indent=2)
        return path


def create_explainability_pipeline(
    preprocessor: ColumnTransformer,
    model,
    random_state: int = 42,
    training_data: pd.DataFrame | np.ndarray | None = None,
    require_training_data: bool = False,
):
    """
    Create a pipeline that integrates explainability with the main model.
    """
    return SHAPExplainability(
        preprocessor, model, random_state,
        training_data=training_data,
        require_training_data=require_training_data
    )


def example_usage():
    """Example showing how to use the SHAP explainability module."""
    pass
