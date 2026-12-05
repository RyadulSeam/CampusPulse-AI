import pathlib

import numpy as np
import pandas as pd
import pytest
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

from campuspulse.ml.metrics import get_classification_metrics, get_regression_metrics
from campuspulse.ml.models import get_optimized_classifier, get_optimized_regressor
from campuspulse.ml.preprocessing import create_pipeline, get_preprocessor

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
    return pd.read_csv(DATA_PATH).head(100)

@pytest.fixture
def feature_cols(sample_data):
    return [c for c in sample_data.columns if c not in ['Mental_Health_Score', 'Stress_Level']]

def test_preprocessor_structure(feature_cols, sample_data):
    """Test that preprocessor is correctly structured."""
    numeric_features = sample_data[feature_cols].select_dtypes(include=['int64', 'float64']).columns.tolist()
    categorical_features = _categorical_columns(sample_data[feature_cols])

    preprocessor = get_preprocessor(numeric_features, categorical_features)
    assert isinstance(preprocessor, ColumnTransformer)
    assert len(preprocessor.transformers) == 2
    assert preprocessor.transformers[0][0] == 'num'
    assert preprocessor.transformers[1][0] == 'cat'

def test_pipeline_leakage_prevention(feature_cols, sample_data):
    """Verify preprocessor is part of a pipeline and Stress_Level is excluded from classifier features."""
    assert 'Stress_Level' not in feature_cols
    assert 'Mental_Health_Score' not in feature_cols

    numeric_features = sample_data[feature_cols].select_dtypes(include=['int64', 'float64']).columns.tolist()
    categorical_features_clf = _categorical_columns(sample_data[feature_cols])
    categorical_features_reg = categorical_features_clf + ['Stress_Level']

    assert 'Stress_Level' not in categorical_features_clf
    assert 'Stress_Level' in categorical_features_reg

    reg_preprocessor = get_preprocessor(numeric_features, categorical_features_reg)
    clf_preprocessor = get_preprocessor(numeric_features, categorical_features_clf)
    assert reg_preprocessor is not clf_preprocessor

    reg_pipeline = create_pipeline(reg_preprocessor, get_optimized_regressor())
    clf_pipeline = create_pipeline(clf_preprocessor, get_optimized_classifier())

    assert isinstance(reg_pipeline, Pipeline)
    assert reg_pipeline.steps[0][0] == 'preprocessor'
    assert reg_pipeline.steps[1][0] == 'model'

    stress_mapping = {'Low': 0, 'Medium': 1, 'High': 2, 'Very High': 3}
    y_clf = (sample_data['Stress_Level'].map(stress_mapping) >= 2).astype(int)
    assert set(y_clf.unique()).issubset({0, 1})

    X_clf = sample_data[feature_cols]
    clf_pipeline.fit(X_clf, y_clf)
    assert 'Stress_Level' not in list(clf_pipeline.feature_names_in_)
    assert not any('Stress_Level' in name for name in clf_pipeline.named_steps['preprocessor'].get_feature_names_out())

def test_reproducibility():
    """Verify models are reproducible with fixed random seeds."""
    model1 = get_optimized_regressor(random_state=42)
    model2 = get_optimized_regressor(random_state=42)
    assert model1.get_params()['random_state'] == model2.get_params()['random_state']

    model3 = get_optimized_classifier(random_state=42)
    model4 = get_optimized_classifier(random_state=42)
    assert model3.get_params()['random_state'] == model4.get_params()['random_state']

def test_metrics_calculation():
    """Test metrics utility functions."""
    y_true = np.array([5.0, 6.0, 7.0])
    y_pred = np.array([5.1, 5.9, 7.2])

    reg_metrics = get_regression_metrics(y_true, y_pred)
    assert 'r2' in reg_metrics
    assert 'rmse' in reg_metrics
    assert reg_metrics['rmse'] > 0

    y_true_cls = np.array([0, 1, 2])
    y_pred_cls = np.array([0, 1, 0])
    cls_metrics = get_classification_metrics(y_true_cls, y_pred_cls)
    assert 'accuracy' in cls_metrics
    assert cls_metrics['accuracy'] == pytest.approx(0.666, 0.01)

def test_pipeline_fit_predict(sample_data, feature_cols):
    """End-to-end small scale test of fitting and predicting."""
    X = sample_data[feature_cols]
    y = sample_data['Mental_Health_Score']

    numeric_features = X.select_dtypes(include=['int64', 'float64']).columns.tolist()
    categorical_features = _categorical_columns(X)

    preprocessor = get_preprocessor(numeric_features, categorical_features)
    model = get_optimized_regressor()
    pipeline = create_pipeline(preprocessor, model)

    pipeline.fit(X, y)
    preds = pipeline.predict(X)
    assert len(preds) == len(y)
    assert not np.isnan(preds).any()

def test_missing_column_handling(sample_data, feature_cols):
    """Test that pipeline fails gracefully if columns are missing."""
    X = sample_data[feature_cols].drop(columns=[feature_cols[0]])
    y = sample_data['Mental_Health_Score']

    numeric_features = sample_data[feature_cols].select_dtypes(include=['int64', 'float64']).columns.tolist()
    categorical_features = _categorical_columns(sample_data[feature_cols])

    preprocessor = get_preprocessor(numeric_features, categorical_features)
    model = get_optimized_regressor()
    pipeline = create_pipeline(preprocessor, model)

    with pytest.raises(ValueError):
        pipeline.fit(X, y)


def test_dataset_duplicates_and_regression_scale():
    """Verify full dataset label consistency across duplicate features and 1-10 target scale."""
    df = pd.read_csv(DATA_PATH)
    feature_cols = [c for c in df.columns if c not in ["Mental_Health_Score", "Stress_Level"]]
    stress_mapping = {"Low": 0, "Medium": 1, "High": 2, "Very High": 3}

    # Identical 11-feature profiles must have zero conflicting Stress_Level labels
    grouped = df.groupby(feature_cols, sort=False)["Stress_Level"]
    assert int((grouped.nunique() > 1).sum()) == 0
    assert df["Stress_Level"].isin(stress_mapping.keys()).all()

    # Mental_Health_Score is on the raw 1-10 scale (observed 3.6-9.4), not 0-100
    assert 1.0 <= float(df["Mental_Health_Score"].min()) < float(df["Mental_Health_Score"].max()) <= 10.0
