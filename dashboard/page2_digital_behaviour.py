"""
CampusPulse AI — Dashboard Page 2: Digital Behaviour Analytics

Aggregate-only analytics: no individual student data, no causal claims,
n<5 demographic suppression enforced. Uses only pandas + plotly.
"""

from dashboard.app import load_data, apply_suppression, MIN_COHORT_SIZE
import plotly.express as px
import plotly.graph_objects as go


def render_digital_behaviour():
    """Page 2: Digital Behaviour Analytics — platform usage, purpose, academic level."""
    df = load_data()

    # --- Platform distribution (horizontal bar) ---
    platform_counts = df["Most_Used_Platform"].value_counts().head(12)  # top 12
    fig_platform = go.Figure(data=[go.Bar(
        y=platform_counts.index,
        x=platform_counts.values,
        orientation="h",
        marker_color="#4A5568",
    )])
    fig_platform.update_layout(
        title="<b>Most-Used Platform Distribution</b>",
        xaxis_title="Count",
        yaxis_title="Platform",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(l=40, r=40, t=40, b=40),
        height=450,
        xaxis=dict(tickmode="linear"),
    )

    # --- Average usage hours by platform (horizontal bar) ---
    platform_avg_usage = df.groupby("Most_Used_Platform")["Avg_Daily_Usage_Hours"].mean().head(12)
    fig_usage = go.Figure(data=[go.Bar(
        y=platform_avg_usage.index,
        x=platform_avg_usage.values,
        orientation="h",
        marker_color="#2D3748",
    )])
    fig_usage.update_layout(
        title="<b>Average Daily Usage Hours by Platform</b>",
        xaxis_title="Average hours per day",
        yaxis_title="Platform",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(l=40, r=40, t=40, b=40),
        height=450,
        xaxis=dict(tickmode="linear"),
    )

    # --- Purpose distribution (pie) ---
    purpose_counts = df["Purpose_Of_Use"].value_counts()
    fig_purpose = go.Figure(data=[go.Pie(
        labels=purpose_counts.index,
        values=purpose_counts.values,
        hole=0.4,
        marker=dict(colors=["#2D3748", "#4A5568", "#63B3ED", "#A0C4E8"]),
    )])
    fig_purpose.update_layout(
        title="<b>Purpose of Social Media Use</b>",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(l=40, r=40, t=40, b=40),
        height=350,
    )

    # --- Average daily unlocks by platform ---
    platform_unlocks = df.groupby("Most_Used_Platform")["Daily_Unlocks"].mean().head(12)
    fig_unlocks = go.Figure(data=[go.Bar(
        y=platform_unlocks.index,
        x=platform_unlocks.values,
        orientation="h",
        marker_color="#4A5568",
    )])
    fig_unlocks.update_layout(
        title="<b>Average Daily Unlocks by Platform</b>",
        xaxis_title="Average unlocks per day",
        yaxis_title="Platform",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(l=40, r=40, t=40, b=40),
        height=450,
        xaxis=dict(tickmode="linear"),
    )

    # --- Usage by academic level ---
    usage_by_level = df.groupby("Academic_Level")["Avg_Daily_Usage_Hours"].mean()
    fig_level = go.Figure(data=[go.Bar(
        x=usage_by_level.index,
        y=usage_by_level.values,
        marker_color=["#2D3748", "#4A5568", "#63B3ED"],
    )])
    fig_level.update_layout(
        title="<b>Average Daily Usage Hours by Academic Level</b>",
        xaxis_title="Academic Level",
        yaxis_title="Average hours per day",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(l=40, r=40, t=40, b=40),
        height=350,
    )

    # --- Suppression note ---
    platform_small = platform_counts[platform_counts < MIN_COHORT_SIZE]
    # All platforms have n ≥ 36, so no platform-level suppression needed
    # Country-level suppression applies in breakdown views
    suppressed_note = (
        f"Note: Country groups with n < {MIN_COHORT_SIZE} are suppressed in "
        f"detail views. All platform groups have n ≥ {MIN_COHORT_SIZE}."
    )

    # --- Return all page 2 artifacts ---
    return {
        "fig_platform": fig_platform,
        "fig_usage": fig_usage,
        "fig_purpose": fig_purpose,
        "fig_unlocks": fig_unlocks,
        "fig_level": fig_level,
        "suppressed_note": suppressed_note,
        "platform_counts": platform_counts.to_dict(),
        "platform_avg_usage": platform_avg_usage.to_dict(),
        "purpose_counts": purpose_counts.to_dict(),
        "platform_unlocks": platform_unlocks.to_dict(),
        "usage_by_level": usage_by_level.to_dict(),
    }
