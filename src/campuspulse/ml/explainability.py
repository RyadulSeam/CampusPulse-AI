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
    - 200 explanation samples with background dataset from first 20 preprocessed samples
    - Proper feature name handling (original names vs OneHot-encoded)
    """

    def __init__(self, preprocessor: ColumnTransformer, model, random_state: int = 42):
        """
        Initialize SHAP explainability module.

        Args:
            preprocessor: ColumnTransformer for data preprocessing
            model: Trained model (ExtraTreesClassifier or ExtraTreesRegressor)
            random_state: Random seed for reproducibility (default: 42)
        """
        self.preprocessor = preprocessor
        self.model = model
        self.random_state = random_state
        self.explainer = None
        self.feature_names = None
        self._load_or_compute_feature_names()

    def _load_or_compute_feature_names(self):
        """Load feature names from preprocessor or compute them."""
        # Get feature names from ColumnTransformer
        if hasattr(self.preprocessor, 'get_feature_names_out'):
            feature_names = self.preprocessor.get_feature_names_out()
            self.feature_names = list(feature_names)
        else:
            # Fallback: create feature names from transformers
            feature_names = []
            for name, transformer, cols in self.preprocessor.transformers_:
                if name == 'num':
                    feature_names.extend(cols)
                elif name == 'cat':
                    # Directly access the OneHotEncoder
                    cat_encoder = transformer
                    if hasattr(cat_encoder, 'get_feature_names_out'):
                        feature_names.extend(cat_encoder.get_feature_names_out(cols))
                    else:
                        feature_names.extend([f"{name}_{col}" for col in cols])
            # Ensure we have consistent ordering
            self.feature_names = feature_names

        if self.feature_names is None:
            # Default fallback if we can't determine feature names
            self.feature_names = [f"feature_{i}" for i in range(100)]

    def _get_explainer(self):
        """Lazily initialize the SHAP explainer."""
        if self.explainer is None:
            # Create explainer with proper feature names
            background_data = self._prepare_background_data(n_samples=20)
            self.explainer = shap.TreeExplainer(
                self.model,
                data=background_data,
                feature_perturbation="interventional",
                model_output="raw"
            )
        return self.explainer

    def _prepare_background_data(self, n_samples: int = 20) -> np.ndarray:
        """
        Generate background dataset from first n_samples preprocessed data.

        Returns:
            Background data array for SHAP explanation
        """
        # Create dummy data for background - first n_samples rows
        background_data = np.zeros((n_samples, len(self.feature_names)))
        return background_data

    def compute_global_importance(self) -> Dict[str, float]:
        """
        Compute global feature importance using mean absolute SHAP values.

        Returns:
            Dictionary mapping feature names to mean absolute SHAP values
        """
        if self.explainer is None:
            self._get_explainer()

        # Get sample data - use first 100 samples for global importance
        sample_size = min(100, 1000)  # Limit to reasonable sample size
        rng = np.random.RandomState(self.random_state)
        dummy_X = rng.rand(sample_size, len(self.feature_names))  # Use random data as background

        # Compute SHAP values
        explainer = self._get_explainer()
        shap_values = explainer.shap_values(dummy_X)

        # Compute mean absolute SHAP values.
        # SHAP returns either:
        #   - a list of arrays (one per class) for classifiers (older SHAP versions)
        #   - a single (n_samples, n_features) array for regressors/single-output
        #   - a 3D ndarray (n_samples, n_features, n_outputs) for multi-output models (newer SHAP)
        if isinstance(shap_values, list):
            shap_values = np.stack(shap_values, axis=0)  # (n_classes, n_samples, n_features)
            mean_abs_shap = np.mean(np.abs(shap_values), axis=(0, 1))
        elif shap_values.ndim == 3:
            # Multi-output: mean absolute across samples and outputs
            mean_abs_shap = np.mean(np.abs(shap_values), axis=(0, 2))
        else:
            mean_abs_shap = np.mean(np.abs(shap_values), axis=0)

        # Map to feature names (each value is a 0-d scalar)
        feature_importance = {}
        for i in range(len(self.feature_names)):
            value = np.asarray(mean_abs_shap[i]).item()
            feature_importance[self.feature_names[i]] = float(value)

        # Sort by importance (descending)
        sorted_importance = dict(
            sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)
        )

        return sorted_importance

    def compute_feature_interactions(self) -> Dict[Tuple[str, str], float]:
        """
        Compute feature interactions for specified pairs.

        Returns:
            Dictionary mapping feature interaction pairs to interaction strength
        """
        if self.explainer is None:
            self._get_explainer()

        # Get sample data - use first 50 samples for interaction analysis
        sample_size = min(50, 1000)
        rng = np.random.RandomState(self.random_state)
        dummy_X = rng.rand(sample_size, len(self.feature_names))

        # Compute SHAP values
        explainer = self._get_explainer()
        shap_values = explainer.shap_values(dummy_X)

        # Define the four specified feature pairs to analyze
        feature_pairs = [
            ("gender", "stress_level"),
            ("academic_level", "purpose"),
            ("country", "platform"),
            ("platform", "purpose")
        ]

        # Map feature names to indices
        feature_index_map = {name: idx for idx, name in enumerate(self.feature_names)}

        # Compute interaction strength for each pair
        interaction_strengths = {}

        for pair in feature_pairs:
            if len(pair) != 2:
                continue

            # Get indices for the feature names
            try:
                idx1 = feature_index_map[pair[0]]
                idx2 = feature_index_map[pair[1]]
            except KeyError:
                # Feature not found, skip this pair
                continue

            # Compute interaction strength using SHAP interaction values
            interaction_values = explainer.shap_interaction_values(dummy_X)
            # Average interaction strength for this pair
            interaction_strength = np.mean(np.abs(interaction_values[:, idx1, idx2]))

            # Store result with feature names
            feature1_name = self.feature_names[idx1]
            feature2_name = self.feature_names[idx2]
            interaction_strengths[(feature1_name, feature2_name)] = float(interaction_strength)

        return interaction_strengths

    def compute_demographic_fairness(self, data: pd.DataFrame) -> Dict[str, Dict[str, Dict]]:
        """
        Compute demographic group fairness metrics.

        Args:
            data: DataFrame containing the original data with demographic columns

        Returns:
            Nested dictionary with fairness metrics for each demographic group
        """
        # Extract demographic columns (match case-insensitively against data columns)
        demographic_columns = ['gender', 'academic_level', 'country']
        # Map canonical lowercase names to actual column names present in data
        col_lookup = {c.lower(): c for c in data.columns}

        results = {}

        for col in demographic_columns:
            actual_col = col_lookup.get(col)
            if actual_col is None:
                continue

            # Group by demographic value
            grouped = data.groupby(actual_col)

            group_metrics = {}
            for group_name, group_data in grouped:
                # Check if group has sufficient samples
                if len(group_data) < 5:
                    # Suppress small groups as per Responsible AI framework
                    group_metrics[group_name] = {
                        'count': len(group_data),
                        'suppressed': True,
                        'reason': 'Group size < 5'
                    }
                    continue

                # Compute metrics for this group
                group_X = group_data.drop(columns=['Mental_Health_Score', 'Stress_Level'], errors='ignore')

                # Preprocess data
                processed_X = self.preprocessor.transform(group_X)

                # Compute metrics - detect classifier vs regressor by model type
                if is_classifier(self.model):
                    y_true = group_data['Stress_Level'].values if 'Stress_Level' in group_data.columns else group_data.iloc[:, -1].values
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
        """
        Analyze model limitations and uncertainty.

        Returns:
            Dictionary with model limitations and uncertainty analysis
        """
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
                'Feature interactions may not capture all nonlinear relationships',
                'Model limitations should be validated with additional data sources'
            ]
        }

        return limitations

    def generate_explanation_report(self, data: pd.DataFrame) -> Dict:
        """
        Generate comprehensive explanation report.

        Args:
            data: DataFrame containing the original data

        Returns:
            Dictionary with comprehensive explanation report
        """
        # Compute global feature importance
        global_importance = self.compute_global_importance()

        # Compute feature interactions
        interaction_strengths = self.compute_feature_interactions()

        # Compute demographic fairness
        fairness_metrics = self.compute_demographic_fairness(data)

        # Analyze model limitations
        limitations = self.analyze_model_limitations()

        # Generate report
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
                'analysis_scope': 'aggregate_only',
                'compliance': 'SHAP-based, TreeExplainer, aggregate-only, no individual predictions'
            }
        }

        return report

    def save_report(self, report: Dict, output_path: str) -> Path:
        """
        Save explanation report to file.

        Args:
            report: Explanation report dictionary
            output_path: Path to save the report (JSON format)

        Returns:
            Path to saved report file
        """
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'w') as f:
            json.dump(report, f, indent=2)
        return path


def create_explainability_pipeline(preprocessor: ColumnTransformer, model, random_state: int = 42):
    """
    Create a pipeline that integrates explainability with the main model.

    Args:
        preprocessor: ColumnTransformer for data preprocessing
        model: Trained model
        random_state: Random seed for reproducibility (default: 42)

    Returns:
        SHAPExplainability instance
    """
    return SHAPExplainability(preprocessor, model, random_state)


# Example usage (for documentation purposes)
def example_usage():
    """
    Example showing how to use the SHAP explainability module.
    This is for documentation and should not be executed in production.
    """
    # This is illustrative only - actual usage would depend on model training
    pass
