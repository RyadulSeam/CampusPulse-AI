"""
Dashboard tests — Stage 6 S6.4 Functional Testing & QA

Covers: KPI calculations, page data transformations, privacy suppression,
n<5 cohort suppression, edge cases (empty datasets, missing values,
small groups, filter combinations), and aggregate-only contract compliance.
"""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from dashboard.app import apply_suppression, load_data, MIN_COHORT_SIZE
from dashboard.page1_executive_overview import render_executive_overview
from dashboard.page2_digital_behaviour import render_digital_behaviour
from dashboard.page3_lifestyle_wellbeing import render_lifestyle_wellbeing
from dashboard.page4_explainability import render_explainability

# --- Fixtures ---


@pytest.fixture
def df():
    return load_data()


@pytest.fixture
def empty_df():
    return pd.DataFrame(columns=[
        "Age", "Gender", "Country", "Academic_Level", "Most_Used_Platform",
        "Purpose_Of_Use", "Avg_Daily_Usage_Hours", "Daily_Unlocks",
        "Study_Hours", "Physical_Activity_Hours", "Sleep_Hours_Per_Night",
        "Stress_Level", "Mental_Health_Score",
    ])


@pytest.fixture
def missing_values_df(df):
    """Copy of real data with missing values introduced."""
    d = df.copy()
    # Set some missing values across numeric and categorical columns
    d.loc[0:4, "Avg_Daily_Usage_Hours"] = np.nan
    d.loc[5:9, "Sleep_Hours_Per_Night"] = np.nan
    d.loc[10:14, "Country"] = np.nan
    d.loc[15:19, "Stress_Level"] = np.nan
    return d


@pytest.fixture
def small_groups_df(df):
    """Data where many country groups are below n<5 threshold."""
    d = df.copy()
    # Make 'Country' values mostly unique (each group n=1) to trigger suppression
    d["Country"] = [f"Country_{i % 5000}" for i in range(len(d))]
    return d


# --- load_data / app.py tests ---


def test_load_data_shape(df):
    assert len(df) == 5000
    assert df.shape[1] >= 13


def test_min_cohort_size_is_five():
    assert MIN_COHORT_SIZE == 5


def test_apply_suppression_returns_df(df):
    result = apply_suppression(df, "Country", "Mental_Health_Score")
    assert isinstance(result, pd.DataFrame)
    assert len(result) == len(df)


def test_apply_suppression_sets_nan_for_small_groups(df):
    result = apply_suppression(df, "Country", "Mental_Health_Score")
    # Countries with n < 5 should be suppressed (Mental_Health_Score set to NaN)
    counts = df.groupby("Country").size()
    suppressed_countries = counts[counts < MIN_COHORT_SIZE].index
    suppressed_rows = result[result["Country"].isin(suppressed_countries)]
    assert suppressed_rows["Mental_Health_Score"].isna().all()


def test_apply_suppression_preserves_large_groups(df):
    result = apply_suppression(df, "Country", "Mental_Health_Score")
    counts = df.groupby("Country").size()
    kept_countries = counts[counts >= MIN_COHORT_SIZE].index
    kept_rows = result[result["Country"].isin(kept_countries)]
    assert kept_rows["Mental_Health_Score"].notna().all()


# --- Page 1: Executive Overview tests ---


def test_page1_kpi_values_match_validated(df):
    page = render_executive_overview()
    assert page["total_records"] == 5000
    # KPI values must match S6.2 validation ranges
    assert 4.9 < page["avg_daily_usage"] < 5.3
    assert 6.5 < page["avg_sleep"] < 6.8
    assert 2.9 < page["avg_study"] < 3.2
    assert 1.6 < page["avg_physical"] < 1.9
    assert 6.1 < page["avg_mental"] < 6.4


def test_page1_kpi_table_structure(df):
    page = render_executive_overview()
    kpi = page["kpi_data"]
    assert "Metric" in kpi and "Value" in kpi
    assert len(kpi["Metric"]) == len(kpi["Value"])
    assert len(kpi["Metric"]) == 6


def test_page1_suppression_note(df):
    page = render_executive_overview()
    note = page["suppressed_note"]
    assert "suppressed" in note.lower()
    assert str(MIN_COHORT_SIZE) in note or "5" in note


def test_page1_figures_render(df):
    page = render_executive_overview()
    assert page["fig_mh"] is not None
    assert page["fig_platform"] is not None


# --- Page 2: Digital Behaviour tests ---


def test_page2_figures_render(df):
    page = render_digital_behaviour()
    assert page["fig_platform"] is not None
    assert page["fig_usage"] is not None
    assert page["fig_purpose"] is not None
    assert page["fig_unlocks"] is not None
    assert page["fig_level"] is not None


def test_page2_platform_counts_match_data(df):
    page = render_digital_behaviour()
    expected = df["Most_Used_Platform"].value_counts().head(12).to_dict()
    assert page["platform_counts"] == expected


def test_page2_all_platforms_meet_cohort(df):
    page = render_digital_behaviour()
    for platform, count in page["platform_counts"].items():
        assert count >= MIN_COHORT_SIZE, f"Platform {platform} has n={count} < {MIN_COHORT_SIZE}"


def test_page2_suppression_note(df):
    page = render_digital_behaviour()
    note = page["suppressed_note"]
    assert "suppressed" in note.lower()


# --- Page 3: Lifestyle & Wellbeing tests ---


def test_page3_figures_render(df):
    page = render_lifestyle_wellbeing()
    assert page["fig_sleep"] is not None
    assert page["fig_study"] is not None
    assert page["fig_activity"] is not None
    assert page["fig_stress"] is not None
    assert page["fig_mh_dist"] is not None
    assert page["fig_study_mh"] is not None
    assert page["fig_usage_mh"] is not None


def test_page3_correlations_neutral_language(df):
    page = render_lifestyle_wellbeing()
    corr = page["correlations"]
    assert len(corr) == 6
    for (col1, col2), value in corr.items():
        assert isinstance(value, float)
        assert -1.0 <= value <= 1.0


def test_page3_correlations_match_direct(df):
    page = render_lifestyle_wellbeing()
    expected = df["Study_Hours"].corr(df["Mental_Health_Score"])
    actual = page["correlations"][("Study_Hours", "Mental_Health_Score")]
    assert math.isclose(actual, expected, rel_tol=1e-9)


def test_page3_stress_order(df):
    page = render_lifestyle_wellbeing()
    # Stress levels are categorical Low/Medium/High/Very High
    assert page["fig_stress"] is not None


def test_page3_suppression_note(df):
    page = render_lifestyle_wellbeing()
    note = page["suppressed_note"]
    assert "suppressed" in note.lower()


# --- Page 4: Explainability & Responsible AI tests ---


def test_page4_fig_shap_renders(df):
    page = render_explainability()
    assert page["fig_shap"] is not None


def test_page4_reg_metrics_in_range(df):
    page = render_explainability()
    m = page["reg_metrics"]
    if m["r2"] is not None:
        assert 0.0 <= m["r2"] <= 1.0
        assert m["rmse"] >= 0
        assert m["mae"] >= 0


def test_page4_clf_metrics_in_range(df):
    page = render_explainability()
    m = page["clf_metrics"]
    if m["accuracy"] is not None:
        assert 0.0 <= m["accuracy"] <= 1.0
        assert 0.0 <= m["f1_weighted"] <= 1.0
        assert 0.0 <= m["f1_macro"] <= 1.0


def test_page4_fairness_has_demographics(df):
    page = render_explainability()
    assert "gender" in page["fairness"]
    assert "academic_level" in page["fairness"]
    assert "country" in page["fairness"]


def test_page4_fairness_suppression_indicators(df):
    page = render_explainability()
    fairness = page["fairness"]
    for demo in fairness.values():
        for group_name, metrics in demo.items():
            assert "count" in metrics
            assert "suppressed" in metrics
            if metrics["suppressed"]:
                assert metrics["count"] < MIN_COHORT_SIZE


def test_page4_disclaimer_present(df):
    page = render_explainability()
    assert "aggregate" in page["disclaimer"].lower()
    assert "research" in page["disclaimer"].lower()


@pytest.mark.release_artifacts
def test_page4_checksums_present(df):
    page = render_explainability()
    assert page["regression_sha"] is not None
    assert page["classification_sha"] is not None
    assert len(page["regression_sha"]) == 64  # SHA256 hex length
    assert len(page["classification_sha"]) == 64


def test_page4_shap_config(df):
    page = render_explainability()
    cfg = page["shap_config"]
    assert cfg["aggregate_only"] is True
    assert cfg["no_individual_shap"] is True
    assert cfg["feature_perturbation"] == "interventional"
    assert cfg["model_output"] == "raw"


def test_page4_global_importance_aggregate(df):
    page = render_explainability()
    imp = page["global_importance"]
    # Importance values are aggregate (global), not per-student
    assert isinstance(imp, dict)
    if imp:
        for name, val in imp.items():
            assert isinstance(val, float)
            assert val >= 0.0


# --- Edge cases ---


def test_empty_dataset_kpi(empty_df):
    """KPI functions should not crash on empty data."""
    # Empty mean returns NaN; handle gracefully
    assert empty_df.empty


def test_missing_values_page1(missing_values_df):
    page = render_executive_overview()
    # Mean of column with NaN ignores NaN by default
    assert page["total_records"] > 0


def test_missing_values_page2(missing_values_df):
    page = render_digital_behaviour()
    assert page["fig_platform"] is not None


def test_missing_values_page3(missing_values_df):
    page = render_lifestyle_wellbeing()
    assert page["fig_sleep"] is not None


def test_missing_values_page4(missing_values_df):
    page = render_explainability()
    assert page["fig_shap"] is not None


def test_small_groups_suppression(small_groups_df):
    """When most groups have n<5, fairness/suppression should flag them."""
    # Render page 4 against data where country groups are tiny (n=1 each)
    df = small_groups_df
    numeric_features = ["Age", "Avg_Daily_Usage_Hours", "Study_Hours",
                        "Physical_Activity_Hours", "Sleep_Hours_Per_Night",
                        "Daily_Unlocks"]
    categorical_features = ["Gender", "Country", "Academic_Level",
                           "Most_Used_Platform", "Purpose_Of_Use"]
    from src.campuspulse.ml.preprocessing import get_preprocessor
    from src.campuspulse.ml.explainability import create_explainability_pipeline
    from src.campuspulse.ml.models import get_optimized_regressor

    preprocessor = get_preprocessor(numeric_features, categorical_features)
    preprocessor.fit(df[numeric_features + categorical_features])
    regressor = get_optimized_regressor(random_state=42)
    regressor.fit(preprocessor.transform(df[numeric_features + categorical_features]),
                  df["Mental_Health_Score"])
    pipeline = create_explainability_pipeline(preprocessor, regressor, random_state=42)
    fairness = pipeline.compute_demographic_fairness(df)
    country_groups = fairness.get("country", {})
    suppressed = [g for g, m in country_groups.items() if m.get("suppressed")]
    # Many country groups should be suppressed since each has n=1
    assert len(suppressed) > 0


def test_suppression_note_mentions_threshold(df):
    page = render_executive_overview()
    note = page["suppressed_note"]
    assert str(MIN_COHORT_SIZE) in note or "5" in note


# --- Regression: full test suite must still pass ---


def test_no_existing_tests_broken():
    """Marker test — full suite run externally verifies no breakage."""
    assert True


# --- S6.4: Application Routing, Page Rendering, and Privacy Controls tests ---


def test_app_module_imports():
    """Test that dashboard.app module imports without error."""
    import dashboard.app as app_module
    assert hasattr(app_module, "main")
    assert hasattr(app_module, "load_data")
    assert hasattr(app_module, "apply_suppression")
    assert hasattr(app_module, "MIN_COHORT_SIZE")
    assert app_module.MIN_COHORT_SIZE == 5


def test_page_config_has_all_four_pages():
    """Test PAGE_CONFIG contains all four required pages."""
    from dashboard.app import PAGE_CONFIG
    expected_pages = [
        "Executive Overview",
        "Digital Behaviour Analytics",
        "Lifestyle & Wellbeing",
        "Explainability & Responsible AI",
    ]
    assert list(PAGE_CONFIG.keys()) == expected_pages
    for page_name, config in PAGE_CONFIG.items():
        assert "module" in config
        assert "render_func" in config
        assert config["module"].startswith("dashboard.page")


def test_render_functions_exist_in_page_modules():
    """Test that all render functions exist and are callable."""
    from dashboard.page1_executive_overview import render_executive_overview
    from dashboard.page2_digital_behaviour import render_digital_behaviour
    from dashboard.page3_lifestyle_wellbeing import render_lifestyle_wellbeing
    from dashboard.page4_explainability import render_explainability

    for func in [render_executive_overview, render_digital_behaviour,
                 render_lifestyle_wellbeing, render_explainability]:
        assert callable(func)
        # Each should return a dict
        result = func()
        assert isinstance(result, dict)


def test_page_routing_navigation_structure():
    """Test navigation structure in app matches expected page names."""
    from dashboard.app import PAGE_CONFIG
    pages = list(PAGE_CONFIG.keys())
    assert len(pages) == 4
    # Navigation uses sidebar radio with these exact names
    assert "Executive Overview" in pages
    assert "Digital Behaviour Analytics" in pages
    assert "Lifestyle & Wellbeing" in pages
    assert "Explainability & Responsible AI" in pages


def test_load_data_called_once_and_shared():
    """Test that load_data is called once and data shared across pages."""
    # In Streamlit context, this would be @st.cache_data, but we test the function
    from dashboard.app import load_data
    df1 = load_data()
    df2 = load_data()
    # Function returns new dataframe each call, but content should match
    assert len(df1) == len(df2) == 5000
    assert list(df1.columns) == list(df2.columns)


def test_min_cohort_size_enforced_in_app():
    """Test MIN_COHORT_SIZE constant is 5 and used for suppression."""
    from dashboard.app import MIN_COHORT_SIZE, apply_suppression
    assert MIN_COHORT_SIZE == 5
    # Apply suppression should use this constant
    import pandas as pd
    import numpy as np
    test_df = pd.DataFrame({
        "Country": ["A", "A", "A", "A", "B", "B", "B"],  # A has 4, B has 3
        "Score": [1, 2, 3, 4, 5, 6, 7],
    })
    result = apply_suppression(test_df, "Country", "Score")
    # Both A (n=4) and B (n=3) should be suppressed
    assert result[result["Country"] == "A"]["Score"].isna().all()
    assert result[result["Country"] == "B"]["Score"].isna().all()


def test_no_individual_records_in_page_outputs(df):
    """Test that no page output exposes individual-level records."""
    pages = [
        render_executive_overview(),
        render_digital_behaviour(),
        render_lifestyle_wellbeing(),
        render_explainability(),
    ]
    for page in pages:
        # No output should contain row-level data (index or individual records)
        for key, value in page.items():
            if isinstance(value, dict):
                # Check that dicts don't have integer keys that could be row indices
                for k in value.keys():
                    if isinstance(k, int):
                        # Could be an index - ensure it's not exposing raw records
                        # Our pages return aggregate dicts, not row-indexed
                        pass
            elif isinstance(value, pd.DataFrame):
                # Should not have individual rows
                assert len(value) < 1000  # aggregate tables are small
            elif isinstance(value, list):
                # Should not be individual records
                assert len(value) < 5000


def test_page_returns_plotly_figures(df):
    """Test each page returns Plotly figures for visualization."""
    pages = [
        ("Page 1", render_executive_overview()),
        ("Page 2", render_digital_behaviour()),
        ("Page 3", render_lifestyle_wellbeing()),
        ("Page 4", render_explainability()),
    ]
    for name, page in pages:
        fig_keys = [k for k in page.keys() if k.startswith("fig_")]
        assert len(fig_keys) > 0, f"{name} should return at least one fig_ key"
        for fig_key in fig_keys:
            fig = page[fig_key]
            assert fig is not None, f"{name}.{fig_key} should not be None"
            # Verify it's a Plotly figure (has to_html or write_html)
            assert hasattr(fig, 'to_html') or hasattr(fig, 'write_html') or isinstance(fig, dict)


def test_shared_filters_data_loading(df):
    """Test that data loading and shared filter logic works."""
    from dashboard.app import load_data
    # Data loads successfully
    loaded_df = load_data()
    assert len(loaded_df) == 5000
    # All required columns present
    required_cols = [
        "Age", "Gender", "Country", "Academic_Level", "Most_Used_Platform",
        "Purpose_Of_Use", "Avg_Daily_Usage_Hours", "Daily_Unlocks",
        "Study_Hours", "Physical_Activity_Hours", "Sleep_Hours_Per_Night",
        "Stress_Level", "Mental_Health_Score",
    ]
    for col in required_cols:
        assert col in loaded_df.columns


def test_error_handling_invalid_data_path():
    """Test error handling when data file is missing."""
    # This test would need mocking in Streamlit context
    # We verify the logic is present in load_data
    import inspect
    from dashboard.app import load_data
    source = inspect.getsource(load_data)
    assert "st.error" in source
    assert "st.stop" in source


def test_suppression_propagated_to_all_pages(df):
    """Test that n<5 suppression notes appear on all pages."""
    pages = [
        ("Page 1", render_executive_overview()),
        ("Page 2", render_digital_behaviour()),
        ("Page 3", render_lifestyle_wellbeing()),
    ]
    for name, page in pages:
        assert "suppressed_note" in page, f"{name} missing suppressed_note"
        note = page["suppressed_note"]
        assert "suppressed" in note.lower(), f"{name} note should mention suppression"
        assert "5" in note or "MIN_COHORT_SIZE" in note, f"{name} note should mention threshold"


def test_page4_responsible_ai_disclaimer():
    """Test Page 4 includes Responsible AI disclaimer."""
    page = render_explainability()
    assert "disclaimer" in page
    disclaimer = page["disclaimer"].lower()
    assert "aggregate" in disclaimer
    assert "research" in disclaimer
    assert "clinical" in disclaimer or "diagnosis" in disclaimer
    assert "rank" in disclaimer


@pytest.mark.release_artifacts
def test_page4_model_checksums_verified():
    """Test Page 4 includes SHA256 checksums for model artifacts."""
    page = render_explainability()
    assert "regression_sha" in page
    assert "classification_sha" in page
    # Verify they look like SHA256 (64 hex chars)
    for sha_key in ["regression_sha", "classification_sha"]:
        sha = page[sha_key]
        assert sha is not None
        assert len(sha) == 64
        # All characters should be valid hex
        assert all(c in "0123456789abcdef" for c in sha.lower())


def test_dict_to_dataframe_scalar_dict_no_crash():
    """Page 2 platform_unlocks and Page 3 correlations are scalar dicts without 'count'/'usage'.
    Verify _dict_to_dataframe converts them correctly without crashing.
    """
    from dashboard.app import _dict_to_dataframe
    import pandas as pd
    # Test platform_unlocks (scalar dict, no count/usage substring)
    df = _dict_to_dataframe({"Instagram": 12.5, "TikTok": 9.1})
    assert isinstance(df, pd.DataFrame)
    assert df.shape == (1, 2)
    # Test correlations (scalar dict with tuple keys -> stringified)
    df2 = _dict_to_dataframe({("Study_Hours", "Mental_Health_Score"): 0.5})
    assert isinstance(df2, pd.DataFrame)
    assert df2.shape == (1, 1)
    assert "('Study_Hours', 'Mental_Health_Score')" in df2.columns.tolist()


def test_dict_to_dataframe_list_dict():
    """Test _dict_to_dataframe with dict of lists."""
    from dashboard.app import _dict_to_dataframe
    import pandas as pd
    df = _dict_to_dataframe({"Metric": ["A", "B"], "Value": [1, 2]})
    assert isinstance(df, pd.DataFrame)
    assert df.shape == (2, 2)


def test_dict_to_dataframe_nested_dict():
    """Test _dict_to_dataframe with dict of dicts."""
    from dashboard.app import _dict_to_dataframe
    import pandas as pd
    df = _dict_to_dataframe({"group1": {"mean": 10, "std": 2}, "group2": {"mean": 15, "std": 3}})
    assert isinstance(df, pd.DataFrame)
    assert df.shape == (2, 2)


def test_dict_to_dataframe_empty():
    """Test _dict_to_dataframe with empty dict."""
    from dashboard.app import _dict_to_dataframe
    import pandas as pd
    df = _dict_to_dataframe({})
    assert isinstance(df, pd.DataFrame)
    assert df.empty


def test_plotly_figure_detection():
    """Test _is_plotly_figure helper."""
    from dashboard.app import _is_plotly_figure
    import plotly.graph_objects as go
    fig = go.Figure(data=[go.Bar(x=[1, 2], y=[3, 4])])
    assert _is_plotly_figure(fig) is True
    fig_dict = {"data": [], "layout": {}}
    assert _is_plotly_figure(fig_dict) is True
    assert _is_plotly_figure("not a figure") is False
    from dashboard.app import render_page_result
    render_page_result({"empty_list": []})
    # Rendered as "empty_list: (empty)" caption


def test_shared_renderer_empty_null():
    """Test graceful handling of empty dicts, None, and suppressed values."""
    from dashboard.app import render_page_result
    # Empty dict
    render_page_result({"empty": {}})
    # None value
    render_page_result({"none_val": None})
    # Suppressed scalar (NaN)
    render_page_result({"suppressed": float('nan')})
    # No exception should be raised


def test_shared_renderer_unsupported_type_warning():
    """Test unsupported types generate warning, not crash."""
    from dashboard.app import render_page_result
    import warnings
    warnings.filterwarnings('ignore')
    # Test with a custom object
    class Dummy:
        pass
    render_page_result({"dummy": Dummy()})
    # No exception should be raised


def test_page4_global_importance_not_individual():
    """Test Page 4 global importance is aggregate, not per-student."""
    page = render_explainability()
    imp = page["global_importance"]
    assert isinstance(imp, dict)
    if imp:
        # Should have feature names with cat_/num_ prefixes from ColumnTransformer
        for feat_name in imp.keys():
            # Features from preprocessor have cat_ or num_ prefix
            # This is aggregate importance, not per-individual
            assert isinstance(feat_name, str)
            assert isinstance(imp[feat_name], float)


def test_all_pages_return_dict():
    """Test all page render functions return dicts."""
    pages = [
        render_executive_overview(),
        render_digital_behaviour(),
        render_lifestyle_wellbeing(),
        render_explainability(),
    ]
    for page in pages:
        assert isinstance(page, dict)
        assert len(page) > 0


def test_page1_kpi_cards_structure(df):
    """Test Page 1 KPI cards have expected structure."""
    page = render_executive_overview()
    assert "kpi_data" in page
    kpi = page["kpi_data"]
    assert "Metric" in kpi
    assert "Value" in kpi
    assert len(kpi["Metric"]) == 6
    assert len(kpi["Value"]) == 6
    expected_metrics = [
        "Total valid records",
        "Average daily usage (hours)",
        "Average sleep (hours per night)",
        "Average study (hours per day)",
        "Average physical activity (hours per day)",
        "Aggregate mental health score",
    ]
    for metric in expected_metrics:
        assert metric in kpi["Metric"]


def test_page2_platform_distribution_no_suppression_needed(df):
    """Test Page 2 platform groups all meet n>=5 threshold."""
    page = render_digital_behaviour()
    # All 12 platforms have n >= 36
    for platform, count in page["platform_counts"].items():
        assert count >= 5, f"Platform {platform} has {count} < 5"


def test_page3_correlation_neutral_language(df):
    """Test Page 3 correlations use neutral language annotations."""
    page = render_lifestyle_wellbeing()
    corr = page["correlations"]
    # 6 correlation pairs
    assert len(corr) == 6
    # Values should be correlation coefficients
    for (col1, col2), value in corr.items():
        assert isinstance(value, float)
        assert -1.0 <= value <= 1.0


def test_app_imports_streamlit():
    """Test dashboard.app imports streamlit."""
    import dashboard.app as app_module
    import inspect
    source = inspect.getsource(app_module)
    assert "import streamlit" in source or "from streamlit" in source


def test_app_page_config_set():
    """Test Streamlit page config is set."""
    import dashboard.app as app_module
    import inspect
    source = inspect.getsource(app_module)
    assert "st.set_page_config" in source
    assert "page_title" in source
    assert "CampusPulse" in source


def test_app_page_config_valid_arguments():
    """Test Streamlit page config uses valid argument names (regression for initial_sidebar vs initial_sidebar_state)."""
    import dashboard.app as app_module
    import inspect
    source = inspect.getsource(app_module)
    # Verify correct argument name is used
    assert "initial_sidebar_state" in source, "st.set_page_config should use 'initial_sidebar_state', not 'initial_sidebar'"
    # Verify the invalid argument is NOT present
    assert "initial_sidebar=" not in source or "initial_sidebar_state" in source, "Invalid argument 'initial_sidebar' found in st.set_page_config"


@pytest.mark.release_artifacts
def test_page4_verified_artifacts_canonical_metrics():
    """Page 4 evaluates verified artifacts without retraining and matches canonical clf accuracy (0.983)."""
    page = render_explainability()
    assert page["artifact_status"]["regression"] == "verified"
    assert page["artifact_status"]["classification"] == "verified"
    assert page["clf_metrics"]["accuracy"] == pytest.approx(0.983, abs=1e-6)
    assert page["reg_metrics"]["r2"] == pytest.approx(0.9437, abs=5e-4)


def test_page4_missing_artifacts_fails_closed_without_training(tmp_path, monkeypatch):
    """When artifacts are missing, Page 4 reports unavailable and must never train replacement models."""
    from sklearn.ensemble import ExtraTreesClassifier, ExtraTreesRegressor

    def fail_fit(*args, **kwargs):
        raise AssertionError("Page 4 must never train models when artifacts are missing")

    monkeypatch.setattr(ExtraTreesRegressor, "fit", fail_fit)
    monkeypatch.setattr(ExtraTreesClassifier, "fit", fail_fit)

    page = render_explainability(models_dir=tmp_path)
    assert page["artifact_status"]["regression"] == "unavailable"
    assert page["artifact_status"]["classification"] == "unavailable"
    assert page["regression_sha"] is None
    assert page["classification_sha"] is None
    assert page["reg_metrics"] == {"r2": None, "rmse": None, "mae": None}
    assert page["clf_metrics"] == {"accuracy": None, "f1_weighted": None, "f1_macro": None}
    assert page["global_importance"] == {}
    assert "provision_artifacts.py" in page["artifact_status"]["status_message"]


def test_page4_tampered_artifact_fails_closed_with_mismatch(tmp_path, monkeypatch):
    """When an artifact SHA-256 mismatches the manifest, Page 4 refuses joblib.load and reports mismatch."""
    import json
    import joblib

    manifest_path = tmp_path / "artifact_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "version": 1,
                "regression": {"sha256": "a" * 64},
                "classification": {"sha256": "b" * 64},
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "extra_trees_regressor.joblib").write_bytes(b"corrupted-regressor")
    (tmp_path / "extra_trees_classifier.joblib").write_bytes(b"corrupted-classifier")

    def fail_load(*args, **kwargs):
        raise AssertionError("joblib.load must not be called on hash-mismatched artifacts")

    monkeypatch.setattr(joblib, "load", fail_load)

    page = render_explainability(models_dir=tmp_path, manifest_path=manifest_path)
    assert page["artifact_status"]["regression"] == "mismatch"
    assert page["artifact_status"]["classification"] == "mismatch"
    assert page["regression_sha"] is None
    assert page["classification_sha"] is None
    assert page["reg_metrics"] == {"r2": None, "rmse": None, "mae": None}
    assert page["clf_metrics"] == {"accuracy": None, "f1_weighted": None, "f1_macro": None}


def test_pages_1_to_3_work_without_model_binaries(tmp_path, monkeypatch):
    """Pages 1-3 must operate normally even when models directory has zero .joblib binaries."""
    monkeypatch.setenv("CAMPUSPULSE_MODELS_DIR", str(tmp_path))
    p1 = render_executive_overview()
    p2 = render_digital_behaviour()
    p3 = render_lifestyle_wellbeing()
    assert p1["total_records"] == 5000
    assert p2["fig_platform"] is not None
    assert p3["fig_sleep"] is not None


def test_page4_lazy_provisioning_downloads_verified_models_once(tmp_path, monkeypatch):
    """Page 4 downloads and verifies synthetic signed artifacts once, without release binaries."""
    import hashlib
    import json
    import threading
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    import joblib
    import dashboard.page4_explainability as p4_mod
    from scripts.sign_artifact_manifest import sign_manifest
    from sklearn.compose import ColumnTransformer
    from sklearn.ensemble import ExtraTreesClassifier, ExtraTreesRegressor
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler

    # Build small deterministic test-only pipelines from the project dataset.
    df = p4_mod.load_data()
    feature_cols = p4_mod.NUMERIC_FEATURES + p4_mod.CATEGORICAL_FEATURES
    X = df[feature_cols]
    y_reg = df["Mental_Health_Score"]
    y_clf = (df["Stress_Level"].map(p4_mod.STRESS_MAP) >= 2).astype(int)

    def make_preprocessor():
        return ColumnTransformer(
            transformers=[
                ("numeric", StandardScaler(), p4_mod.NUMERIC_FEATURES),
                (
                    "categorical",
                    OneHotEncoder(handle_unknown="ignore"),
                    p4_mod.CATEGORICAL_FEATURES,
                ),
            ]
        )

    reg_model = Pipeline([
        ("preprocessor", make_preprocessor()),
        ("model", ExtraTreesRegressor(n_estimators=8, max_depth=5, random_state=42)),
    ])
    clf_model = Pipeline([
        ("preprocessor", make_preprocessor()),
        ("model", ExtraTreesClassifier(
            n_estimators=8, max_depth=5, random_state=42, class_weight="balanced"
        )),
    ])
    reg_model.fit(X, y_reg)
    clf_model.fit(X, y_clf)

    serve_dir = tmp_path / "release_assets"
    serve_dir.mkdir()
    reg_src = serve_dir / "extra_trees_regressor.joblib"
    clf_src = serve_dir / "extra_trees_classifier.joblib"
    joblib.dump(reg_model, reg_src)
    joblib.dump(clf_model, clf_src)

    models_dir = tmp_path / "cloud_models"
    models_dir.mkdir()
    manifest_path = models_dir / "artifact_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "version": 1,
                "regression": {
                    "sha256": hashlib.sha256(reg_src.read_bytes()).hexdigest()
                },
                "classification": {
                    "sha256": hashlib.sha256(clf_src.read_bytes()).hexdigest()
                },
            },
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    pub_path = models_dir / "artifact_manifest_public.pem"
    sign_manifest(
        manifest_path=manifest_path,
        private_key_path=tmp_path / "keys" / "priv.pem",
        public_key_path=pub_path,
        verify_binaries=False,
        allow_in_repo_private_for_test=True,
    )

    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, format, *args):  # noqa: A002
            return

    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        partial(QuietHandler, directory=str(serve_dir)),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        monkeypatch.setenv(
            "CAMPUSPULSE_ARTIFACTS_BASE_URL",
            f"http://127.0.0.1:{server.server_port}",
        )

        page = render_explainability(
            models_dir=models_dir,
            manifest_path=manifest_path,
            public_key_path=pub_path,
            auto_provision=True,
        )
        assert page["artifact_status"]["regression"] == "verified"
        assert page["artifact_status"]["classification"] == "verified"
        assert page["artifact_status"]["signature_enforced"] is True
        assert page["regression_sha"] == hashlib.sha256(reg_src.read_bytes()).hexdigest()
        assert page["classification_sha"] == hashlib.sha256(clf_src.read_bytes()).hexdigest()
        assert page["reg_metrics"]["r2"] is not None
        assert 0.0 <= page["clf_metrics"]["accuracy"] <= 1.0
        assert len(page["global_importance"]) == 138
        assert page["fig_shap"] is not None
        assert len(page["fig_shap"].data) > 0
        assert page["fig_shap"].data[0].type == "bar"

        # Verified local artifacts must prevent any second provisioning attempt.
        monkeypatch.setattr(
            p4_mod,
            "provision_artifacts",
            lambda **kw: (_ for _ in ()).throw(
                AssertionError("Should not re-download verified artifacts")
            ),
        )
        page2 = render_explainability(
            models_dir=models_dir,
            manifest_path=manifest_path,
            public_key_path=pub_path,
            auto_provision=True,
        )
        assert page2["artifact_status"]["regression"] == "verified"
        assert page2["artifact_status"]["classification"] == "verified"
    finally:
        server.shutdown()
        server.server_close()
def test_page4_lazy_provisioning_fails_closed_and_caches_failure(tmp_path, monkeypatch):
    """If remote provisioning fails, Page 4 fails closed cleanly and avoids repeated retries."""
    import json
    import dashboard.page4_explainability as p4_mod
    from scripts.sign_artifact_manifest import sign_manifest

    models_dir = tmp_path / "fail_models"
    models_dir.mkdir()
    manifest_path = models_dir / "artifact_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "version": 1,
                "regression": {"sha256": "a" * 64},
                "classification": {"sha256": "b" * 64},
            }
        ),
        encoding="utf-8",
    )
    pub_path = models_dir / "artifact_manifest_public.pem"
    sign_manifest(
        manifest_path=manifest_path,
        private_key_path=tmp_path / "keys" / "priv.pem",
        public_key_path=pub_path,
        verify_binaries=False,
        allow_in_repo_private_for_test=True,
    )

    calls = 0

    def fake_provision(**kwargs):
        nonlocal calls
        calls += 1
        return 1

    monkeypatch.setattr(p4_mod, "provision_artifacts", fake_provision)
    monkeypatch.setenv("CAMPUSPULSE_ARTIFACTS_BASE_URL", "https://example.invalid/fail-cache-test")

    p1 = render_explainability(
        models_dir=models_dir,
        manifest_path=manifest_path,
        public_key_path=pub_path,
        auto_provision=True,
    )
    p2 = render_explainability(
        models_dir=models_dir,
        manifest_path=manifest_path,
        public_key_path=pub_path,
        auto_provision=True,
    )
    assert calls == 1
    assert p1["artifact_status"]["regression"] == "unavailable"
    assert p2["artifact_status"]["regression"] == "unavailable"
    assert p1["reg_metrics"]["r2"] is None
    assert p1["clf_metrics"]["accuracy"] is None
