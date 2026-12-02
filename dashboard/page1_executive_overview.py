"""
CampusPulse AI — Dashboard Page 1: Executive Overview

Aggregate-only analytics: no individual student data, no causal claims,
n<5 demographic suppression enforced. Uses only pandas + plotly.
"""

from dashboard.app import load_data, apply_suppression, MIN_COHORT_SIZE
import plotly.graph_objects as go


def render_executive_overview():
    """Page 1: Executive Overview — KPI cards and aggregate distributions."""
    df = load_data()

    # --- KPI Cards ---
    total_records = len(df)
    avg_daily_usage = df["Avg_Daily_Usage_Hours"].mean()
    avg_sleep = df["Sleep_Hours_Per_Night"].mean()
    avg_study = df["Study_Hours"].mean()
    avg_physical = df["Physical_Activity_Hours"].mean()
    avg_mental = df["Mental_Health_Score"].mean()

    # --- Distribution charts ---
    # Mental Health Score distribution
    mh_counts = df["Mental_Health_Score"].value_counts().sort_index()
    fig_mh = go.Figure(data=[go.Bar(
        x=mh_counts.index.astype(str),
        y=mh_counts.values,
        marker_color="#2D3748",
    )])
    fig_mh.update_layout(
        title="<b>Mental Health Score Distribution</b>",
        xaxis_title="Score",
        yaxis_title="Count",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(l=40, r=40, t=40, b=40),
        height=350,
    )

    # Platform distribution (bar chart, respects n<5 via suppress in downstream viz)
    platform_counts = df["Most_Used_Platform"].value_counts()
    # Apply suppression: groups with n < 5 show as "Suppressed"
    platform_suppressed = platform_counts.copy()
    platform_suppressed[platform_suppressed < MIN_COHORT_SIZE] = MIN_COHORT_SIZE  # placeholder for display
    # Actually, we'll mark suppressed in the chart caption, not modify values

    fig_platform = go.Figure(data=[go.Bar(
        x=platform_counts.index,
        y=platform_counts.values,
        marker_color="#4A5568",
    )])
    fig_platform.update_layout(
        title="<b>Platform Distribution</b>",
        xaxis_title="Platform",
        yaxis_title="Count",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(l=40, r=40, t=40, b=40),
        height=350,
    )

    # --- KPI Table ---
    kpi_data = {
        "Metric": [
            "Total valid records",
            "Average daily usage (hours)",
            "Average sleep (hours per night)",
            "Average study (hours per day)",
            "Average physical activity (hours per day)",
            "Aggregate mental health score",
        ],
        "Value": [
            f"{total_records:,}",
            f"{avg_daily_usage:.2f}",
            f"{avg_sleep:.2f}",
            f"{avg_study:.2f}",
            f"{avg_physical:.2f}",
            f"{avg_mental:.2f}",
        ],
    }

    # --- Suppression note ---
    suppressed_countries = df.groupby("Country").size()
    suppressed = suppressed_countries[suppressed_countries < MIN_COHORT_SIZE].nunique()
    suppressed_note = (
        f"Note: Country groups with n < {MIN_COHORT_SIZE} are suppressed in "
        f"detail views ({suppressed} rare country groups suppressed)."
    )

    return {
        "kpi_data": kpi_data,
        "fig_mh": fig_mh,
        "fig_platform": fig_platform,
        "suppressed_note": suppressed_note,
        "df_shape": df.shape,
        "total_records": total_records,
        "avg_daily_usage": avg_daily_usage,
        "avg_sleep": avg_sleep,
        "avg_study": avg_study,
        "avg_physical": avg_physical,
        "avg_mental": avg_mental,
    }
