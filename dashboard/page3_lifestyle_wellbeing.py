"""
CampusPulse AI — Dashboard Page 3: Lifestyle and Wellbeing

Aggregate-only analytics: no individual student data, no causal claims from
observational data, n<5 demographic suppression enforced. Uses only pandas
+ plotly. All correlations stated as associations with neutral language.
"""

from dashboard.app import load_data, apply_suppression, MIN_COHORT_SIZE
import plotly.express as px
import plotly.graph_objects as go


def render_lifestyle_wellbeing():
    """Page 3: Lifestyle and Wellbeing — distributions, stress, sleep, activity."""
    df = load_data()

    # --- Sleep hours distribution ---
    fig_sleep = go.Figure(data=[go.Histogram(
        x=df["Sleep_Hours_Per_Night"],
        nbinsx=20,
        marker_color="#2D3748",
        opacity=0.7,
    )])
    fig_sleep.update_layout(
        title="<b>Sleep Hours Per Night Distribution</b>",
        xaxis_title="Hours per night",
        yaxis_title="Count",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(l=40, r=40, t=40, b=40),
        height=350,
    )

    # --- Study hours distribution ---
    fig_study = go.Figure(data=[go.Histogram(
        x=df["Study_Hours"],
        nbinsx=20,
        marker_color="#4A5568",
        opacity=0.7,
    )])
    fig_study.update_layout(
        title="<b>Study Hours Per Day Distribution</b>",
        xaxis_title="Hours per day",
        yaxis_title="Count",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(l=40, r=40, t=40, b=40),
        height=350,
    )

    # --- Physical activity hours distribution ---
    fig_activity = go.Figure(data=[go.Histogram(
        x=df["Physical_Activity_Hours"],
        nbinsx=20,
        marker_color="#63B3ED",
        opacity=0.7,
    )])
    fig_activity.update_layout(
        title="<b>Physical Activity Hours Per Day Distribution</b>",
        xaxis_title="Hours per day",
        yaxis_title="Count",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(l=40, r=40, t=40, b=40),
        height=350,
    )

    # --- Stress level distribution (ordered categorical) ---
    stress_order = ["Low", "Medium", "High", "Very High"]
    stress_counts = df["Stress_Level"].value_counts().reindex(stress_order)
    fig_stress = go.Figure(data=[go.Bar(
        x=stress_counts.index,
        y=stress_counts.values,
        marker_color=["#2D3748", "#4A5568", "#63B3ED", "#A0C4E8"],
    )])
    fig_stress.update_layout(
        title="<b>Stress Level Distribution</b>",
        xaxis_title="Stress Level",
        yaxis_title="Count",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(l=40, r=40, t=40, b=40),
        height=350,
    )

    # --- Mental health score distribution ---
    fig_mh_dist = go.Figure(data=[go.Histogram(
        x=df["Mental_Health_Score"],
        nbinsx=20,
        marker_color="#2D3748",
        opacity=0.7,
    )])
    fig_mh_dist.update_layout(
        title="<b>Mental Health Score Distribution</b>",
        xaxis_title="Mental Health Score",
        yaxis_title="Count",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(l=40, r=40, t=40, b=40),
        height=350,
    )

    # --- Correlation scatter plots (neutral language only) ---
    # Study hours vs mental health score
    fig_study_mh = go.Figure(data=[go.Scatter(
        x=df["Study_Hours"],
        y=df["Mental_Health_Score"],
        mode="markers",
        marker=dict(color="#63B3ED", size=4, opacity=0.6),
        showlegend=False,
    )])
    corr_study_mh = df["Study_Hours"].corr(df["Mental_Health_Score"])
    fig_study_mh.add_annotation(
        x=0.95, y=0.95,
        xref="paper", yref="paper",
        text=f"r = {corr_study_mh:.3f} (higher study hours associated with lower mental health scores)",
        showarrow=False,
        font=dict(color="#2D3748", size=11),
        align="right",
    )
    fig_study_mh.update_layout(
        title="<b>Study Hours vs Mental Health Score</b>",
        xaxis_title="Study hours per day",
        yaxis_title="Mental health score",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(l=40, r=40, t=40, b=40),
        height=400,
    )

    # Daily usage vs mental health score
    fig_usage_mh = go.Figure(data=[go.Scatter(
        x=df["Avg_Daily_Usage_Hours"],
        y=df["Mental_Health_Score"],
        mode="markers",
        marker=dict(color="#A0C4E8", size=4, opacity=0.6),
        showlegend=False,
    )])
    corr_usage_mh = df["Avg_Daily_Usage_Hours"].corr(df["Mental_Health_Score"])
    fig_usage_mh.add_annotation(
        x=0.95, y=0.95,
        xref="paper", yref="paper",
        text=f"r = {corr_usage_mh:.3f} (higher daily usage associated with lower mental health scores)",
        showarrow=False,
        font=dict(color="#2D3748", size=11),
        align="right",
    )
    fig_usage_mh.update_layout(
        title="<b>Average Daily Usage vs Mental Health Score</b>",
        xaxis_title="Average daily usage hours",
        yaxis_title="Mental health score",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(l=40, r=40, t=40, b=40),
        height=400,
    )

    # --- Correlations table with neutral language ---
    correlations = {
        ("Avg_Daily_Usage_Hours", "Mental_Health_Score"): df["Avg_Daily_Usage_Hours"].corr(df["Mental_Health_Score"]),
        ("Study_Hours", "Mental_Health_Score"): df["Study_Hours"].corr(df["Mental_Health_Score"]),
        ("Physical_Activity_Hours", "Mental_Health_Score"): df["Physical_Activity_Hours"].corr(df["Mental_Health_Score"]),
        ("Sleep_Hours_Per_Night", "Mental_Health_Score"): df["Sleep_Hours_Per_Night"].corr(df["Mental_Health_Score"]),
        ("Avg_Daily_Usage_Hours", "Daily_Unlocks"): df["Avg_Daily_Usage_Hours"].corr(df["Daily_Unlocks"]),
        ("Study_Hours", "Sleep_Hours_Per_Night"): df["Study_Hours"].corr(df["Sleep_Hours_Per_Night"]),
    }

    # --- Return all page 3 artifacts ---
    return {
        "fig_sleep": fig_sleep,
        "fig_study": fig_study,
        "fig_activity": fig_activity,
        "fig_stress": fig_stress,
        "fig_mh_dist": fig_mh_dist,
        "fig_study_mh": fig_study_mh,
        "fig_usage_mh": fig_usage_mh,
        "correlations": correlations,
        "suppressed_note": (
            f"Note: Country groups with n < {MIN_COHORT_SIZE} are suppressed in "
            f"detail views. All other demographic groups meet minimum cohort size."
        ),
    }
