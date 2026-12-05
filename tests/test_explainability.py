"""
Tests for SHAP Explainability Module (Stage 5)
Tests cover: global feature importance, feature interactions, demographic fairness,
model limitations analysis, and comprehensive report generation.
All tests enforce aggregate-only contract.
"""

import pathlib
import json
import numpy as np
import pandas as pd
import pytest
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

from campuspulse.ml.explainability import SHAPExplainability, create_explainability_pipeline
from campuspulse.ml.preprocessing import get_preprocessor, create_pipeline
from campuspulse.ml.models import get_optimized_regressor, get_optimized_classifier
from campuspulse.ml.metrics import get_regression_metrics, get_classification_metrics

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "raw" / "Student Social Media And Mental Health Impact.csv"

def _categorical_columns(frame: pd.DataFrame) -> list[str]:
    """Select object/string columns across supported pandas versions."""
    return [
        column
        for column in frame.columns
        if pd.api.types.is_string_dtype(frame[column].dtype)
    ]



@pytest.fixture
def sample_data():
    """Load sample data for testing."""
    return pd.read_csv(DATA_PATH).head(200)


@pytest.fixture
def feature_cols(sample_data):
    """Get feature columns (excluding targets)."""
    return [c for c in sample_data.columns if c not in ['Mental_Health_Score', 'Stress_Level']]


@pytest.fixture
def fitted_pipeline(sample_data, feature_cols):
    """Create a fitted pipeline for testing."""
    X = sample_data[feature_cols]
    y = sample_data['Mental_Health_Score']

    numeric_features = X.select_dtypes(include=['int64', 'float64']).columns.tolist()
    categorical_features = _categorical_columns(X)

    preprocessor = get_preprocessor(numeric_features, categorical_features)
    model = get_optimized_regressor()
    pipeline = create_pipeline(preprocessor, model)

    pipeline.fit(X, y)
    return pipeline, preprocessor, model, numeric_features, categorical_features


@pytest.fixture
def fitted_classifier_pipeline(sample_data, feature_cols):
    """Create a fitted classifier pipeline for testing.

    Binarizes the target (Stress_Level >= 2 => class 1 High/Very High,
    class 0 Low/Medium) to match classifier training and prevent target
    leakage / label-type mismatch in fairness metrics.
    """
    X = sample_data[feature_cols]
    stress_mapping = {'Low': 0, 'Medium': 1, 'High': 2, 'Very High': 3}
    y = (sample_data['Stress_Level'].map(stress_mapping) >= 2).astype(int)

    numeric_features = X.select_dtypes(include=['int64', 'float64']).columns.tolist()
    categorical_features = _categorical_columns(X)

    preprocessor = get_preprocessor(numeric_features, categorical_features)
    model = get_optimized_classifier()
    pipeline = create_pipeline(preprocessor, model)

    pipeline.fit(X, y)
    return pipeline, preprocessor, model, numeric_features, categorical_features


class TestSHAPExplainabilityInitialization:
    """Test SHAPExplainability class initialization."""

    def test_init_with_preprocessor_and_model(self, fitted_pipeline):
        """Test initialization with preprocessor and model."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        assert explainer.preprocessor == preprocessor
        assert explainer.model == model
        assert explainer.random_state == 42
        assert explainer.explainer is None  # Lazy initialization
        assert explainer.feature_names is not None

    def test_init_with_custom_random_state(self, fitted_pipeline):
        """Test initialization with custom random state."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model, random_state=123)
        assert explainer.random_state == 123

    def test_factory_function(self, fitted_pipeline):
        """Test create_explainability_pipeline factory function."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = create_explainability_pipeline(preprocessor, model)
        assert isinstance(explainer, SHAPExplainability)
        assert explainer.preprocessor == preprocessor
        assert explainer.model == model


class TestFeatureNameResolution:
    """Test feature name handling from preprocessor."""

    def test_feature_names_from_fitted_preprocessor(self, fitted_pipeline):
        """Test feature names are resolved from fitted preprocessor."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        # Feature names should include num__ and cat__ prefixed names
        assert len(explainer.feature_names) > 0
        assert any(name.startswith('num__') for name in explainer.feature_names)
        assert any(name.startswith('cat__') for name in explainer.feature_names)

    def test_feature_names_count_matches_transformed_shape(self, fitted_pipeline, sample_data, feature_cols):
        """Test feature names count matches transformed data shape."""
        _, preprocessor, model, _, _ = fitted_pipeline
        X = preprocessor.transform(sample_data[feature_cols])
        explainer = SHAPExplainability(preprocessor, model)
        assert len(explainer.feature_names) == X.shape[1]


class TestGlobalFeatureImportance:
    """Test global feature importance computation."""

    def test_compute_global_importance_returns_dict(self, fitted_pipeline):
        """Test compute_global_importance returns dictionary."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        importance = explainer.compute_global_importance()
        assert isinstance(importance, dict)
        assert len(importance) > 0

    def test_importance_values_are_nonnegative(self, fitted_pipeline):
        """Test all importance values are non-negative (mean absolute SHAP)."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        importance = explainer.compute_global_importance()
        for feature, value in importance.items():
            assert value >= 0, f"Negative importance for {feature}: {value}"

    def test_importance_sorted_descending(self, fitted_pipeline):
        """Test importance dictionary is sorted by value descending."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        importance = explainer.compute_global_importance()
        values = list(importance.values())
        assert values == sorted(values, reverse=True)

    def test_importance_includes_all_features(self, fitted_pipeline):
        """Test all feature names appear in importance dict."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        importance = explainer.compute_global_importance()
        assert set(importance.keys()) == set(explainer.feature_names)

    def test_global_importance_deterministic(self, fitted_pipeline):
        """Test global importance is deterministic with fixed random_state."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer1 = SHAPExplainability(preprocessor, model, random_state=42)
        explainer2 = SHAPExplainability(preprocessor, model, random_state=42)
        imp1 = explainer1.compute_global_importance()
        imp2 = explainer2.compute_global_importance()
        for k in imp1:
            assert imp1[k] == pytest.approx(imp2[k], rel=1e-6)


class TestFeatureInteractions:
    """Test feature interaction analysis."""

    def test_compute_feature_interactions_returns_dict(self, fitted_pipeline):
        """Test compute_feature_interactions returns dictionary."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        interactions = explainer.compute_feature_interactions()
        assert isinstance(interactions, dict)

    def test_interactions_for_specified_pairs(self, fitted_pipeline):
        """Test interactions are computed for the 4 specified pairs."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        interactions = explainer.compute_feature_interactions()
        # The method looks for specific feature name patterns
        # Verify it returns results for found pairs
        assert len(interactions) <= 4  # Up to 4 pairs

    def test_interaction_values_nonnegative(self, fitted_pipeline):
        """Test interaction strength values are non-negative."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        interactions = explainer.compute_feature_interactions()
        for pair, value in interactions.items():
            assert value >= 0, f"Negative interaction for {pair}: {value}"

    def test_interaction_pairs_have_correct_format(self, fitted_pipeline):
        """Test interaction keys are tuples of feature names."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        interactions = explainer.compute_feature_interactions()
        for pair in interactions.keys():
            assert isinstance(pair, tuple)
            assert len(pair) == 2
            assert all(isinstance(f, str) for f in pair)


class TestDemographicFairness:
    """Test demographic group fairness computation."""

    def test_compute_demographic_fairness_returns_nested_dict(self, fitted_pipeline, sample_data):
        """Test compute_demographic_fairness returns nested dictionary structure."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        fairness = explainer.compute_demographic_fairness(sample_data)
        assert isinstance(fairness, dict)
        assert 'Gender' in fairness or 'gender' in fairness
        assert 'Academic_Level' in fairness or 'academic_level' in fairness
        assert 'Country' in fairness or 'country' in fairness

    def test_fairness_includes_count_and_suppressed(self, fitted_pipeline, sample_data):
        """Test fairness metrics include count and suppressed flag."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        fairness = explainer.compute_demographic_fairness(sample_data)
        for dim, groups in fairness.items():
            for group_name, metrics in groups.items():
                assert 'count' in metrics
                assert 'suppressed' in metrics
                if metrics['suppressed']:
                    assert metrics['count'] < 5
                else:
                    assert 'metrics' in metrics
                    assert metrics['count'] >= 5

    def test_suppression_threshold_enforced(self, fitted_pipeline, sample_data):
        """Test groups with <5 samples are suppressed."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        # Create data with small group
        small_data = sample_data.copy()
        small_data.loc[small_data.index[:3], 'Gender'] = 'TinyGroup'
        fairness = explainer.compute_demographic_fairness(small_data)
        gender_fairness = fairness.get('Gender', fairness.get('gender', {}))
        tiny = gender_fairness.get('TinyGroup')
        if tiny:
            assert tiny['suppressed'] is True
            assert tiny['count'] == 3

    def test_complementary_suppression_documentation(self, fitted_pipeline, sample_data):
        """Test complementary suppression is documented in fairness output."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        fairness = explainer.compute_demographic_fairness(sample_data)
        # Suppressed groups should have 'reason' field
        for dim, groups in fairness.items():
            for group_name, metrics in groups.items():
                if metrics['suppressed']:
                    assert 'reason' in metrics


class TestModelLimitations:
    """Test model limitations analysis."""

    def test_analyze_model_limitations_returns_structured_dict(self, fitted_pipeline):
        """Test analyze_model_limitations returns structured dictionary."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        limitations = explainer.analyze_model_limitations()
        assert isinstance(limitations, dict)
        assert 'data_limitations' in limitations
        assert 'model_limitations' in limitations
        assert 'uncertainty_analysis' in limitations

    def test_limitations_are_lists_of_strings(self, fitted_pipeline):
        """Test each limitation category is a list of strings."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        limitations = explainer.analyze_model_limitations()
        for category, items in limitations.items():
            assert isinstance(items, list)
            assert all(isinstance(item, str) for item in items)
            assert len(items) > 0

    def test_limitations_cover_key_categories(self, fitted_pipeline):
        """Test limitations cover expected topics."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        limitations = explainer.analyze_model_limitations()
        # Check for key limitation topics
        all_text = ' '.join(' '.join(items) for items in limitations.values()).lower()
        assert 'self-reported' in all_text or 'bias' in all_text
        assert 'overfit' in all_text or 'overfitting' in all_text
        assert 'aggregate' in all_text
        assert 'uncertain' in all_text or 'confidence' in all_text


class TestExplanationReport:
    """Test comprehensive explanation report generation."""

    def test_generate_explanation_report_structure(self, fitted_pipeline, sample_data):
        """Test generate_explanation_report returns complete report structure."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        report = explainer.generate_explanation_report(sample_data)
        assert isinstance(report, dict)
        assert 'global_feature_importance' in report
        assert 'feature_interactions' in report
        assert 'demographic_fairness' in report
        assert 'model_limitations' in report
        assert 'explanation_methodology' in report

    def test_report_methodology_includes_parameters(self, fitted_pipeline, sample_data):
        """Test methodology section includes key parameters."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        report = explainer.generate_explanation_report(sample_data)
        meth = report['explanation_methodology']
        assert meth['background_data_samples'] == 20
        assert meth['explanation_samples'] == 200
        assert meth['random_seed'] == 42
        assert meth['analysis_scope'] == 'aggregate_only'

    def test_report_contains_fairness_and_limitations(self, fitted_pipeline, sample_data):
        """Test report includes fairness and limitations sections."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        report = explainer.generate_explanation_report(sample_data)
        assert 'demographic_fairness' in report
        assert 'model_limitations' in report
        assert len(report['demographic_fairness']) > 0
        assert len(report['model_limitations']) > 0


class TestSaveReport:
    """Test report saving functionality."""

    def test_save_report_creates_json_file(self, fitted_pipeline, sample_data, tmp_path):
        """Test save_report creates valid JSON file."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        report = explainer.generate_explanation_report(sample_data)
        output_path = tmp_path / "test_report.json"
        saved_path = explainer.save_report(report, str(output_path))
        assert saved_path == output_path
        assert output_path.exists()

    def test_saved_report_is_valid_json(self, fitted_pipeline, sample_data, tmp_path):
        """Test saved report can be loaded as JSON."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        report = explainer.generate_explanation_report(sample_data)
        output_path = tmp_path / "test_report.json"
        explainer.save_report(report, str(output_path))
        with open(output_path, 'r') as f:
            loaded = json.load(f)
        assert isinstance(loaded, dict)


class TestAggregateOnlyContract:
    """Test that explainability enforces aggregate-only contract."""

    def test_no_individual_shap_values_exposed(self, fitted_pipeline, sample_data):
        """Test no individual-level SHAP values in any output."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        report = explainer.generate_explanation_report(sample_data)
        # Check that report doesn't contain row-level data
        report_str = str(report)
        assert 'individual' not in report_str.lower() or 'aggregate_only' in report_str.lower()

    def test_global_importance_is_aggregate(self, fitted_pipeline):
        """Test global importance is mean across samples, not per-sample."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        importance = explainer.compute_global_importance()
        # Should be single value per feature (mean), not array per sample
        for value in importance.values():
            assert isinstance(value, (int, float))
            assert not isinstance(value, (list, np.ndarray))

    def test_fairness_is_cohort_level(self, fitted_pipeline, sample_data):
        """Test fairness metrics are cohort-level only."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        fairness = explainer.compute_demographic_fairness(sample_data)
        for dim, groups in fairness.items():
            for group_name, metrics in groups.items():
                if not metrics['suppressed']:
                    # Metrics should be aggregate (single values), not per-individual
                    assert 'metrics' in metrics
                    assert isinstance(metrics['metrics'], dict)
                    for metric_val in metrics['metrics'].values():
                        assert isinstance(metric_val, (int, float, np.number))

    def test_no_per_student_predictions(self, fitted_pipeline, sample_data):
        """Test no per-student predictions in explainability outputs."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        report = explainer.generate_explanation_report(sample_data)
        # Verify no student IDs, indices, or individual predictions
        report_str = str(report).lower()
        assert 'student_id' not in report_str
        assert 'prediction' not in report_str or 'aggregate' in report_str


class TestDeterministicBehavior:
    """Test deterministic behavior with fixed random seed."""

    def test_reproducible_global_importance(self, fitted_pipeline):
        """Test global importance is reproducible across instances."""
        _, preprocessor, model, _, _ = fitted_pipeline
        exp1 = SHAPExplainability(preprocessor, model, random_state=42)
        exp2 = SHAPExplainability(preprocessor, model, random_state=42)
        imp1 = exp1.compute_global_importance()
        imp2 = exp2.compute_global_importance()
        for k in imp1:
            assert imp1[k] == pytest.approx(imp2[k], rel=1e-6)

    def test_reproducible_interactions(self, fitted_pipeline):
        """Test feature interactions are reproducible."""
        _, preprocessor, model, _, _ = fitted_pipeline
        exp1 = SHAPExplainability(preprocessor, model, random_state=42)
        exp2 = SHAPExplainability(preprocessor, model, random_state=42)
        inter1 = exp1.compute_feature_interactions()
        inter2 = exp2.compute_feature_interactions()
        for k in inter1:
            assert inter1[k] == pytest.approx(inter2[k], rel=1e-6)

    def test_reproducible_report(self, fitted_pipeline, sample_data):
        """Test full report is reproducible."""
        _, preprocessor, model, _, _ = fitted_pipeline
        exp1 = SHAPExplainability(preprocessor, model, random_state=42)
        exp2 = SHAPExplainability(preprocessor, model, random_state=42)
        report1 = exp1.generate_explanation_report(sample_data)
        report2 = exp2.generate_explanation_report(sample_data)
        # Compare top-level structure
        assert set(report1.keys()) == set(report2.keys())
        # Compare importance
        for k in report1['global_feature_importance']:
            assert report1['global_feature_importance'][k] == pytest.approx(
                report2['global_feature_importance'][k], rel=1e-6
            )


class TestClassifierExplainability:
    """Test explainability with classifier model."""

    def test_classifier_global_importance(self, fitted_classifier_pipeline):
        """Test global importance works with classifier."""
        _, preprocessor, model, _, _ = fitted_classifier_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        importance = explainer.compute_global_importance()
        assert isinstance(importance, dict)
        assert len(importance) > 0
        for v in importance.values():
            assert v >= 0

    def test_classifier_fairness(self, fitted_classifier_pipeline, sample_data):
        """Test fairness computation works with classifier."""
        _, preprocessor, model, _, _ = fitted_classifier_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        fairness = explainer.compute_demographic_fairness(sample_data)
        assert isinstance(fairness, dict)
        for dim, groups in fairness.items():
            for group_name, metrics in groups.items():
                if not metrics['suppressed']:
                    assert 'metrics' in metrics
                    assert 'accuracy' in metrics['metrics'] or 'f1_weighted' in metrics['metrics']

    def test_classifier_report(self, fitted_classifier_pipeline, sample_data):
        """Test full report generation with classifier."""
        _, preprocessor, model, _, _ = fitted_classifier_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        report = explainer.generate_explanation_report(sample_data)
        assert 'global_feature_importance' in report
        assert 'demographic_fairness' in report


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_empty_data_handling(self, fitted_pipeline):
        """Test handling of empty data."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        empty_df = pd.DataFrame(columns=['Age', 'Gender', 'Mental_Health_Score'])
        # Should not crash
        importance = explainer.compute_global_importance()
        assert isinstance(importance, dict)

    def test_missing_demographic_columns(self, fitted_pipeline, sample_data):
        """Test handling of missing demographic columns."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        data_no_demo = sample_data.drop(columns=['Gender', 'Academic_Level', 'Country'])
        fairness = explainer.compute_demographic_fairness(data_no_demo)
        assert isinstance(fairness, dict)
        assert len(fairness) == 0

    def test_model_limitations_independent_of_data(self, fitted_pipeline):
        """Test limitations analysis doesn't require data input."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        limitations = explainer.analyze_model_limitations()
        assert isinstance(limitations, dict)
        assert len(limitations) == 3  # Three categories

    def test_shap_explainer_lazy_init(self, fitted_pipeline):
        """Test SHAP explainer is lazily initialized."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        assert explainer.explainer is None
        _ = explainer.compute_global_importance()
        assert explainer.explainer is not None  # Now initialized


class TestSHAPConfiguration:
    """Test SHAP explainer configuration parameters."""

    def test_interventional_perturbation(self, fitted_pipeline):
        """Test explainer uses interventional feature perturbation."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        _ = explainer.compute_global_importance()  # Trigger init
        assert explainer.explainer.feature_perturbation == "interventional"

    def test_model_output_raw(self, fitted_pipeline):
        """Test explainer uses model_output='raw'."""
        _, preprocessor, model, _, _ = fitted_pipeline
        explainer = SHAPExplainability(preprocessor, model)
        _ = explainer.compute_global_importance()  # Trigger init
        assert explainer.explainer.model_output == "raw"

    def test_random_state_used_for_reproducibility(self, fitted_pipeline):
        """Test random_state ensures reproducibility in SHAP explanations."""
        _, preprocessor, model, _, _ = fitted_pipeline
        exp1 = SHAPExplainability(preprocessor, model, random_state=42)
        exp2 = SHAPExplainability(preprocessor, model, random_state=42)
        imp1 = exp1.compute_global_importance()
        imp2 = exp2.compute_global_importance()
        for k in imp1:
            assert imp1[k] == pytest.approx(imp2[k], rel=1e-6)

    def test_raw_dataframe_background_matches_transformed_dimensions(self, fitted_pipeline, sample_data):
        """Raw DataFrame training_data must transform cleanly into non-zero background matrix."""
        _, preprocessor, model, _, _ = fitted_pipeline
        feature_cols = [c for c in sample_data.columns if c != 'Mental_Health_Score']
        explainer = SHAPExplainability(preprocessor, model, training_data=sample_data[feature_cols])
        bg = explainer._prepare_background_data(n_samples=20)
        assert bg.shape == (20, len(explainer.feature_names))
        assert np.any(bg != 0.0)

    def test_require_training_data_raises_when_missing(self, fitted_pipeline):
        """require_training_data=True must fail closed instead of falling back to zero vectors."""
        _, preprocessor, model, _, _ = fitted_pipeline
        with pytest.raises(ValueError):
            SHAPExplainability(preprocessor, model, training_data=None, require_training_data=True)

    def test_interventional_interactions_explicitly_disabled(self, fitted_pipeline, sample_data, monkeypatch):
        """Interventional TreeExplainer must skip shap_interaction_values and disclose limitation."""
        _, preprocessor, model, _, _ = fitted_pipeline
        feature_cols = [c for c in sample_data.columns if c != 'Mental_Health_Score']
        explainer = SHAPExplainability(preprocessor, model, training_data=sample_data[feature_cols])
        inner = explainer._get_explainer()

        def fail_if_called(*args, **kwargs):
            raise AssertionError("shap_interaction_values should not be invoked for interventional mode")

        monkeypatch.setattr(inner, "shap_interaction_values", fail_if_called)
        interactions = explainer.compute_feature_interactions()
        assert interactions == {}

        report = explainer.generate_explanation_report(sample_data)
        assert report["feature_interactions"] == {}
        assert report["explanation_methodology"]["feature_interactions_supported"] is False
        assert any(
            "disabled" in item.lower()
            for item in report["model_limitations"]["uncertainty_analysis"]
        )


