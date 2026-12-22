"""Tab layouts: each view turns metric tables into Panel components for one dashboard tab."""

import pandas as pd
import panel as pn
import plotly.express as px
import plotly.graph_objects as go

from workforce.analytics import plan_headcount, retention_cohorts, segments, stage_durations
from workforce.dashboard.components import (
    Kpi,
    card,
    chart,
    data_table,
    format_value,
    kpi_row,
    section_heading,
)
from workforce.dashboard.theme import (
    ATTRITION_COLOR,
    HEATMAP_HEIGHT,
    PALETTE,
    RECRUITMENT_CHART_HEIGHT,
    SCENARIO_CHART_HEIGHT,
)
from workforce.metrics import (
    WorkforceMetrics,
    monthly_workforce,
    previous_period,
    recruitment_metrics,
    workforce_metrics,
)
from workforce.reporting import ReportScope

SCORECARD_SUBTITLE = "Compare workforce and hiring outcomes by selected dimension."
RETENTION_NOTE = (
    "Retention uses only hires observed through the selected horizon, as of the period end. "
    "The cohorts may include hires before the selected period."
)
RETENTION_COLORSCALE = "Teal"


def build_tabs(
    employees: pd.DataFrame,
    applications: pd.DataFrame,
    scope: ReportScope,
    scenario_controls: pn.Row,
) -> pn.Tabs:
    """All dashboard tabs for already-filtered employee and application frames."""
    current = workforce_metrics(employees, scope.start, scope.end)
    return pn.Tabs(
        ("Overview", overview_view(employees, applications, scope, current)),
        ("Retention", retention_view(employees, scope)),
        ("Recruitment", recruitment_view(applications, scope)),
        ("Scenario planning", scenario_view(current, scope, scenario_controls)),
        dynamic=False,
    )


def overview_view(
    employees: pd.DataFrame,
    applications: pd.DataFrame,
    scope: ReportScope,
    current: WorkforceMetrics,
) -> pn.Column:
    """Headline KPIs against the previous period, monthly trends and the segment scorecard."""
    previous = workforce_metrics(employees, *previous_period(scope.start, scope.end))
    monthly = monthly_workforce(employees, scope.start, scope.end)
    _, recruiting = recruitment_metrics(applications, scope.start, scope.end)
    scorecard = segments(employees, applications, scope.start, scope.end, scope.segment_by)

    period_label = f"{scope.start:%d %b %Y} – {scope.end:%d %b %Y}"
    subtitle = f"{period_label} · synthetic workforce and recruiting cohorts"
    headcount_change = current.closing - previous.closing
    prior_attrition = format_value(previous.attrition_pct, "%")
    offers = recruiting["offers"]
    kpis = [
        Kpi(
            "Closing headcount",
            f"{current.closing:,}",
            f"{headcount_change:+,} vs previous period end",
        ),
        Kpi(
            "Net movement",
            f"{current.net_movement:+,}",
            f"{current.hires} hires · {current.exits} exits",
        ),
        Kpi(
            "Period attrition",
            format_value(current.attrition_pct, "%"),
            f"Prior period: {prior_attrition}",
        ),
        Kpi(
            "Offer acceptance",
            format_value(recruiting["offer_acceptance_pct"], "%"),
            f"{offers} offers in cohort",
        ),
    ]

    headcount_trend = px.line(
        monthly,
        x="Month",
        y="Headcount",
        markers=True,
        title="Headcount trajectory",
        color_discrete_sequence=PALETTE,
    )
    movement = px.bar(
        monthly,
        x="Month",
        y=["Hires", "Exits"],
        barmode="group",
        title="Workforce movement",
        color_discrete_sequence=PALETTE,
    )
    segment_headcount = px.bar(
        scorecard,
        x="Headcount",
        y="Segment",
        orientation="h",
        title="Headcount by segment",
        color_discrete_sequence=PALETTE,
    )
    segment_attrition = px.bar(
        scorecard,
        x="Segment",
        y="Attrition (%)",
        title="Attrition by segment",
        color_discrete_sequence=[ATTRITION_COLOR],
    )
    return pn.Column(
        section_heading("Executive overview", subtitle),
        kpi_row(kpis),
        pn.Row(card(chart(headcount_trend)), card(chart(movement))),
        pn.Row(card(chart(segment_headcount)), card(chart(segment_attrition))),
        card(
            section_heading("Segment scorecard", SCORECARD_SUBTITLE),
            data_table(scorecard),
        ),
    )


def retention_heatmap(retention: pd.DataFrame) -> go.Figure:
    """Cohort-by-horizon retention heatmap; gaps mark horizons not yet observable."""
    if retention.empty:
        return go.Figure().update_layout(title="No observed retention cohorts")
    pivot = retention.pivot(index="Cohort", columns="Months", values="Retention (%)")
    heatmap = go.Heatmap(
        z=pivot.values,
        x=[f"{months}m" for months in pivot.columns],
        y=pivot.index,
        colorscale=RETENTION_COLORSCALE,
        zmin=0,
        zmax=100,
        colorbar={"title": "% retained"},
        hoverongaps=False,
    )
    figure = go.Figure(heatmap)
    figure.update_layout(title="Hire-cohort retention at fixed horizons")
    return figure


def retention_view(employees: pd.DataFrame, scope: ReportScope) -> pn.Column:
    """Hire-cohort retention with eligible (fully observed) denominators."""
    retention = retention_cohorts(employees, scope.end)
    return pn.Column(
        section_heading(
            "Retention & workforce mix",
            "Eligible denominators exclude immature hire cohorts.",
        ),
        card(chart(retention_heatmap(retention), height=HEATMAP_HEIGHT)),
        card(data_table(retention)),
        pn.pane.Markdown(RETENTION_NOTE),
    )


def recruitment_view(applications: pd.DataFrame, scope: ReportScope) -> pn.Column:
    """Application-cohort funnel, conversion and completed stage cycle times."""
    funnel, summary = recruitment_metrics(applications, scope.start, scope.end)
    durations = stage_durations(applications, scope.start, scope.end)
    kpis = [
        Kpi("Applications", str(summary["applications"]), "Submitted in range"),
        Kpi("Hired", str(summary["hired"]), "Observed by end date"),
        Kpi(
            "Time to hire",
            format_value(summary["median_time_to_hire_days"], "d"),
            "Median among completed hires",
        ),
        Kpi("Accepted", str(summary["accepted"]), "Observed offers accepted"),
    ]
    funnel_chart = px.funnel(
        funnel,
        x="Count",
        y="Stage",
        title="Recruitment funnel",
        color_discrete_sequence=PALETTE,
    )
    cycle_time_chart = px.bar(
        durations,
        x=["Median days", "P90 days"],
        y="Stage",
        barmode="group",
        orientation="h",
        title="Completed stage cycle times",
        color_discrete_sequence=PALETTE,
    )
    return pn.Column(
        section_heading(
            "Talent acquisition",
            "Application cohorts are censored at the selected end date.",
        ),
        kpi_row(kpis),
        pn.Row(
            card(chart(funnel_chart, height=RECRUITMENT_CHART_HEIGHT)),
            card(chart(cycle_time_chart, height=RECRUITMENT_CHART_HEIGHT)),
        ),
        card(data_table(funnel)),
        card(data_table(durations)),
    )


def scenario_view(
    current: WorkforceMetrics,
    scope: ReportScope,
    controls: pn.Row,
) -> pn.Column:
    """12-month headcount projection from the closing headcount under user assumptions."""
    plan = plan_headcount(current.closing, scope.scenario_hires, scope.scenario_exit_pct)
    projection = px.line(
        plan,
        x="Month",
        y="Headcount",
        markers=True,
        title="Projected headcount under selected assumptions",
        color_discrete_sequence=PALETTE,
    )
    return pn.Column(
        section_heading(
            "Headcount planning",
            "Illustrative 12-month scenario. Not a forecast or recommendation.",
        ),
        controls,
        card(chart(projection, height=SCENARIO_CHART_HEIGHT)),
        card(data_table(plan)),
    )
