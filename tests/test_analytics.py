import pandas as pd
import pytest

from workforce.analytics import (
    PLANNING_HORIZON_MONTHS,
    RETENTION_COLUMNS,
    SEGMENT_COLUMNS,
    plan_headcount,
    retention_cohorts,
    segments,
    stage_durations,
)
from workforce.metrics import recruitment_metrics, workforce_metrics

START, END = "2025-01-01", "2025-12-31"


@pytest.mark.parametrize("dimension", ["department", "geography"])
def test_segments_reconcile_to_totals(
    demo_employees: pd.DataFrame,
    demo_applications: pd.DataFrame,
    dimension: str,
) -> None:
    table = segments(demo_employees, demo_applications, START, END, dimension)
    totals = workforce_metrics(demo_employees, START, END)
    _, recruiting = recruitment_metrics(demo_applications, START, END)

    assert table.columns.tolist() == SEGMENT_COLUMNS
    assert table["Segment"].is_monotonic_increasing
    assert table["Headcount"].sum() == totals.closing
    assert table["Opening"].sum() == totals.opening
    assert table["Hires"].sum() == totals.hires
    assert table["Exits"].sum() == totals.exits
    assert table["Applications"].sum() == recruiting["applications"]


def test_segments_cover_every_value(
    demo_employees: pd.DataFrame,
    demo_applications: pd.DataFrame,
) -> None:
    table = segments(demo_employees, demo_applications, START, END, "geography")

    assert table["Segment"].tolist() == ["Europe", "India", "North America"]


def test_segments_reject_unknown_dimension(
    demo_employees: pd.DataFrame,
    demo_applications: pd.DataFrame,
) -> None:
    with pytest.raises(ValueError, match="Cannot segment by"):
        segments(demo_employees, demo_applications, START, END, "team")


def test_retention_censoring() -> None:
    employees = pd.DataFrame(
        {
            "hired_on": pd.to_datetime(["2025-01-01", "2025-03-01"]),
            "exited_on": pd.to_datetime(["2025-02-01", None]),
        }
    )
    retention = retention_cohorts(employees, "2025-04-01", months=[3])

    assert retention["Eligible"].iloc[0] == 1
    assert retention["Retained"].iloc[0] == 0


def test_retention_is_undefined_without_eligible_hires() -> None:
    employees = pd.DataFrame(
        {
            "hired_on": pd.to_datetime(["2025-01-15", "2025-03-01"]),
            "exited_on": pd.to_datetime([None, None]),
        }
    )
    retention = retention_cohorts(employees, "2025-02-01", months=[3])

    assert retention[["Cohort", "Eligible", "Retained"]].values.tolist() == [["2025Q1", 0, 0]]
    assert pd.isna(retention["Retention (%)"].iloc[0])


def test_retention_with_no_hires_returns_empty_frame(employees: pd.DataFrame) -> None:
    retention = retention_cohorts(employees, "2022-12-31")

    assert retention.empty
    assert retention.columns.tolist() == RETENTION_COLUMNS


def test_retention_rates_are_percentages(demo_employees: pd.DataFrame) -> None:
    rates = retention_cohorts(demo_employees, END)["Retention (%)"].dropna()

    assert not rates.empty
    assert rates.between(0, 100).all()


def test_stage_durations_on_demo_data(demo_applications: pd.DataFrame) -> None:
    durations = stage_durations(demo_applications, START, END)

    assert (durations["P90 days"] >= durations["Median days"]).all()


def test_stage_durations_ignore_transitions_after_end(applications: pd.DataFrame) -> None:
    durations = stage_durations(applications, "2024-01-01", "2024-01-31")

    assert durations["Completed"].tolist() == [2, 1, 1, 1, 0]
    assert durations["Median days"].iloc[0] == 1
    assert pd.isna(durations["Median days"].iloc[-1])


def test_scenario() -> None:
    assert plan_headcount(100, 10, 5, 2)["Headcount"].iloc[1] == pytest.approx(109.75)


def test_scenario_without_exits_is_linear() -> None:
    plan = plan_headcount(100, 10, 0)

    assert len(plan) == PLANNING_HORIZON_MONTHS
    assert plan["Headcount"].tolist()[:3] == [110.0, 120.0, 130.0]
    assert plan["Expected exits"].eq(0).all()


@pytest.mark.parametrize(
    ("opening", "hires", "exit_pct", "months", "message"),
    [
        (-1, 10, 5, 12, "Opening headcount"),
        (100, -1, 5, 12, "Monthly hires"),
        (100, 10, -0.5, 12, "Monthly exit rate"),
        (100, 10, 100.5, 12, "Monthly exit rate"),
        (100, 10, float("nan"), 12, "Monthly exit rate"),
        (100, 10, 5, 0, "Planning horizon"),
    ],
)
def test_scenario_rejects_invalid_inputs(
    opening: float,
    hires: float,
    exit_pct: float,
    months: int,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        plan_headcount(opening, hires, exit_pct, months)
