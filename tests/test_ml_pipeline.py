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

@pytest.fixture
def sample_data():
    return pd.read_csv(DATA_PATH).head(100)

@pytest.fixture
def feature_cols(sample_data):
    return [c for c in sample_data.columns if c not in ['Mental_Health_Score', 'Stress_Level']]

def test_preprocessor_structure(feature_cols, sample_data):
    """Test that preprocessor is correctly structured."""
    numeric_features = sample_data[feature_cols].select_dtypes(include=['int64', 'float64']).columns.tolist()
    categorical_features = sample_data[feature_cols].select_dtypes(include=['object']).columns.tolist()

    preprocessor = get_preprocessor(numeric_features, categorical_features)
    assert isinstance(preprocessor, ColumnTransformer)
    assert len(preprocessor.transformers) == 2
    assert preprocessor.transformers[0][0] == 'num'
    assert preprocessor.transformers[1][0] == 'cat'

def test_pipeline_leakage_prevention(feature_cols, sample_data):
    """Verify preprocessor is part of a pipeline (preventing leakage)."""
    numeric_features = sample_data[feature_cols].select_dtypes(include=['int64', 'float64']).columns.tolist()
    categorical_features = sample_data[feature_cols].select_dtypes(include=['object']).columns.tolist()

    preprocessor = get_preprocessor(numeric_features, categorical_features)
    model = get_optimized_regressor()
    pipeline = create_pipeline(preprocessor, model)

    assert isinstance(pipeline, Pipeline)
    assert pipeline.steps[0][0] == 'preprocessor'
    assert pipeline.steps[1][0] == 'model'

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
    categorical_features = X.select_dtypes(include=['object']).columns.tolist()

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
    categorical_features = sample_data[feature_cols].select_dtypes(include=['object']).columns.tolist()

    preprocessor = get_preprocessor(numeric_features, categorical_features)
    model = get_optimized_regressor()
    pipeline = create_pipeline(preprocessor, model)

    with pytest.raises(ValueError):
        pipeline.fit(X, y)
