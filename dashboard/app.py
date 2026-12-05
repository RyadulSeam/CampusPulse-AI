import sys
from pathlib import Path
# Ensure project root is on sys.path for Streamlit Community Cloud and local runs
_PROJECT_ROOT = str(Path(__file__).resolve().parents[1])
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import math

import streamlit as st
import pandas as pd
import numpy as np
from pathlib import Path

# Constants for suppression
MIN_COHORT_SIZE = 5


def apply_suppression(df, group_col, target_col):
    """Suppression logic: if count of demographic group < 5, suppress.
    Returns the modified DataFrame with suppressed values set to NaN.
    """
    counts = df.groupby(group_col).size()
    suppressed_groups = counts[counts < MIN_COHORT_SIZE].index
    df_plot = df.copy()
    df_plot.loc[df_plot[group_col].isin(suppressed_groups), target_col] = np.nan
    return df_plot


# Page configuration mapping page names to module and render function names
PAGE_CONFIG = {
    "Executive Overview": {
        "module": "dashboard.page1_executive_overview",
        "render_func": "render_executive_overview",
    },
    "Digital Behaviour Analytics": {
        "module": "dashboard.page2_digital_behaviour",
        "render_func": "render_digital_behaviour",
    },
    "Lifestyle & Wellbeing": {
        "module": "dashboard.page3_lifestyle_wellbeing",
        "render_func": "render_lifestyle_wellbeing",
    },
    "Explainability & Responsible AI": {
        "module": "dashboard.page4_explainability",
        "render_func": "render_explainability",
    },
}


def load_data():
    """Load and validate the dataset."""
    data_path = Path("data/raw/Student Social Media And Mental Health Impact.csv")
    if not data_path.exists():
        st.error("Dataset not found at: data/raw/Student Social Media And Mental Health Impact.csv")
        st.stop()
    df = pd.read_csv(data_path)
    if len(df) != 5000:
        st.error(f"Data integrity check failed: expected 5000 records, got {len(df)}")
        st.stop()
    return df


# ---------------------------------------------------------------------------
# Shared, type-aware rendering layer (reused by all four pages)
# ---------------------------------------------------------------------------
#
# The previous implementation dispatched on *key substrings* (e.g. 'count',
# 'usage') and called pd.DataFrame.from_dict with an orientation guessed from
# those substrings. That heuristic crashed for scalar-valued dicts routed to
# orient='columns' ("If using all scalar values, you must pass an index"),
# which is exactly what happened for page 2's `platform_unlocks` and page 3's
# `correlations`. The renderer below dispatches on the *runtime type* of each
# value instead, so orientation is always chosen correctly and no page-specific
# workaround is needed.

# Scalar types used for type dispatch (bool is a subclass of int, listed for clarity).
# Strings are included so that dicts of strings (e.g. shap_config) render as
# a single-row table rather than falling through to pd.DataFrame(value), which
# raises "If using all scalar values, you must pass an index".
_SCALAR_TYPES = (int, float, complex, bool, str)


def _is_plotly_figure(obj):
    """Return True if obj is a Plotly figure (Figure or dict figure spec).

    Plotly ``go.Figure`` objects expose ``to_html``/``write_html``; a raw
    figure ``dict`` spec carries a ``data`` (and usually ``layout``) key.
    """
    if hasattr(obj, "to_html") or hasattr(obj, "write_html"):
        return True
    if isinstance(obj, dict):
        return "data" in obj and "layout" in obj
    return False


def _format_scalar(value):
    """Format a scalar for display, handling None/NaN/inf gracefully."""
    if value is None:
        return "N/A"
    if isinstance(value, float):
        if math.isnan(value):
            return "N/A (suppressed)"
        if math.isinf(value):
            return "∞" if value > 0 else "-∞"
    return value


def _dict_to_dataframe(value):
    """Convert a dict to a DataFrame with the correct orientation.

    - dict of scalars  -> one-row DataFrame (columns = keys)
    - dict of lists    -> columns = keys (one column per key)
    - dict of dicts    -> rows = outer keys, columns = inner keys
    - empty dict       -> empty DataFrame
    - tuple keys       -> stringified to avoid pandas ambiguity
    """
    if not value:
        return pd.DataFrame()

    # Normalise non-string keys (e.g. tuple correlation keys) to strings.
    if any(not isinstance(k, str) for k in value.keys()):
        value = {str(k): v for k, v in value.items()}

    first_val = next(iter(value.values()))

    # dict of scalars -> single-row frame
    if isinstance(first_val, _SCALAR_TYPES) or first_val is None:
        return pd.DataFrame([value])

    # dict of lists / arrays -> column-oriented
    if isinstance(first_val, (list, tuple, np.ndarray, pd.Series)):
        return pd.DataFrame(value)

    # dict of dicts -> row-oriented (outer keys become the index)
    if isinstance(first_val, dict):
        return pd.DataFrame.from_dict(value, orient="index")

    # Fallback: let pandas decide (should rarely be reached)
    return pd.DataFrame(value)


def _render_scalar_dict(value):
    """Render a flat {label: scalar} dict as a one-row table (privacy-safe)."""
    df_display = _dict_to_dataframe(value)
    st.dataframe(df_display, use_container_width=True, hide_index=True)


def _render_nested_dict(value):
    """Render nested dicts preserving hierarchy (used for fairness-style data)."""
    for outer_key, inner in value.items():
        st.write(f"**{str(outer_key).title()}**")
        if isinstance(inner, dict):
            for inner_key, metrics in inner.items():
                col1, col2 = st.columns([3, 1])
                with col1:
                    if isinstance(metrics, dict):
                        count = metrics.get("count", "N/A")
                        st.write(f"  • {inner_key}: count={count}")
                    else:
                        st.write(f"  • {inner_key}: {metrics}")
                with col2:
                    suppressed = metrics.get("suppressed", False) if isinstance(metrics, dict) else False
                    if suppressed:
                        st.error("Suppressed")
                    else:
                        st.success("Active")
        else:
            st.write(f"  • {inner_key}: {inner}")


def render_value(key, value):
    """Type-aware renderer for a single page-result value.

    Dispatches on the *runtime type* of ``value`` so that every supported
    shape renders correctly without crashing and without exposing suppressed
    values:

    - Plotly figure            -> st.plotly_chart
    - pandas DataFrame         -> st.dataframe (rendered directly)
    - dict of scalars          -> one-row DataFrame
    - dict of lists            -> column DataFrame
    - nested dict              -> hierarchy-preserving layout
    - list / list-of-dicts     -> st.write / st.dataframe
    - str                      -> st.info / st.code / st.write by key
    - scalar (int/float/bool)  -> st.write
    - None / empty             -> graceful placeholder
    - unsupported              -> clear warning (never a crash)

    The function never inspects dictionary *keys* to guess orientation, so
    keys such as 'count'/'usage'/'unlocks' are treated uniformly.
    """
    # --- Empty / null ---
    if value is None:
        st.caption(f"{key}: (no data)")
        return
    if isinstance(value, (dict, list, tuple)) and len(value) == 0:
        st.caption(f"{key}: (empty)")
        return

    # --- Plotly figures (by key convention or by runtime type) ---
    if key.startswith("fig_"):
        if _is_plotly_figure(value):
            st.plotly_chart(value, use_container_width=True, key=key)
        else:
            st.warning(f"Unsupported figure type for '{key}': {type(value).__name__}")
        return
    if _is_plotly_figure(value):
        st.plotly_chart(value, use_container_width=True, key=key)
        return

    # --- Existing DataFrames rendered directly (no conversion) ---
    if isinstance(value, pd.DataFrame):
        st.dataframe(value, use_container_width=True)
        return

    # --- Dicts ---
    if isinstance(value, dict):
        first_val = next(iter(value.values()))
        if isinstance(first_val, dict):
            # Nested dict -> preserve hierarchy
            if key == "fairness":
                st.subheader("Fairness Metrics with n<5 Suppression")
            _render_nested_dict(value)
        else:
            # Flat scalar/list dict -> table
            _render_scalar_dict(value)
        return

    # --- Lists / list-of-dicts ---
    if isinstance(value, list):
        if value and isinstance(value[0], dict):
            st.dataframe(pd.DataFrame(value), use_container_width=True)
        else:
            st.write(value)
        return

    # --- Strings (key-specific handling) ---
    if isinstance(value, str):
        if key in ("suppressed_note", "disclaimer"):
            st.info(value)
        elif key in ("regression_sha", "classification_sha"):
            st.code(value, language="text")
        else:
            st.write(f"**{key}**: {value}")
        return

    # --- Numeric / bool scalars ---
    if isinstance(value, _SCALAR_TYPES):
        st.write(f"**{key}**: {_format_scalar(value)}")
        return

    # --- Tuples and other unsupported types: warn, never crash ---
    st.warning(f"Unsupported result type for '{key}': {type(value).__name__}")


def render_page_result(result):
    """Render a full page result dict using the shared type-aware renderer."""
    for key, value in result.items():
        render_value(key, value)


def main():
    """Main Streamlit application entry point."""
    st.set_page_config(
        page_title="CampusPulse AI — Enterprise Aggregate Analytics Dashboard",
        page_icon="🧠",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # App header
    st.title("🧠 CampusPulse AI")
    st.markdown("### Enterprise-Grade Aggregate Analytics Dashboard")
    st.markdown("---")

    # Load data once
    df = load_data()

    # Sidebar navigation
    st.sidebar.title("Navigation")
    page = st.sidebar.radio(
        "Select a page:",
        options=list(PAGE_CONFIG.keys()),
        index=0,
    )

    st.sidebar.markdown("---")
    st.sidebar.caption(f"Total records: {len(df):,}")
    st.sidebar.caption(f"Min cohort size: {MIN_COHORT_SIZE}")

    # Render the selected page
    st.markdown(f"# {page}")

    try:
        config = PAGE_CONFIG[page]
        module = __import__(config["module"], fromlist=[config["render_func"]])
        render_func = getattr(module, config["render_func"])
        result = render_func()

        # Render via the shared type-aware renderer (reused by all four pages).
        if isinstance(result, dict):
            render_page_result(result)
        else:
            # Non-dict page results are unexpected but rendered safely.
            render_value("result", result)

    except Exception as e:
        st.error(f"Error rendering page {page}: {str(e)}")
        st.exception(e)

    # Footer with Responsible AI disclaimer
    st.markdown("---")
    st.caption("""
    **CampusPulse AI provides aggregate, research-grade insights only.**
    It does not constitute a clinical diagnosis, must not be used to rank individual students,
    and all model outputs are for research purposes exclusively.
    All associations are correlations stated with neutral language — no causal claims.
    Country groups with n < 5 are suppressed in detail views per MIN_COHORT_SIZE=5 policy.
    """)


if __name__ == "__main__":
    main()
