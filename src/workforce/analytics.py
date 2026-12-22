"""Segment, cohort, cycle-time and planning analytics built on the core metrics."""

from collections.abc import Sequence
from itertools import pairwise
from typing import Final, Literal, get_args

import pandas as pd

from workforce.metrics import STAGE_COLUMNS, DateLike, recruitment_metrics, workforce_metrics

SegmentDimension = Literal["department", "geography"]
SEGMENT_DIMENSIONS: Final = get_args(SegmentDimension)

SEGMENT_COLUMNS: Final = [
    "Segment",
    "Opening",
    "Headcount",
    "Hires",
    "Exits",
    "Attrition (%)",
    "Applications",
    "Accepted",
    "Hired",
    "Offer acceptance (%)",
    "Median time to hire",
]
RETENTION_HORIZONS_MONTHS: Final = (3, 6, 12, 18, 24)
RETENTION_COLUMNS: Final = ["Cohort", "Months", "Eligible", "Retained", "Retention (%)"]
STAGE_TRANSITION_LABELS: Final = (
    "Apply to screen",
    "Screen to interview",
    "Interview to offer",
    "Offer to accept",
    "Accept to hire",
)
DURATION_COLUMNS: Final = ["Stage", "Completed", "Median days", "P90 days"]
P90_QUANTILE: Final = 0.9
PLANNING_HORIZON_MONTHS: Final = 12
PLAN_COLUMNS: Final = ["Month", "Headcount", "Hires", "Expected exits"]


def segments(
    employees: pd.DataFrame,
    applications: pd.DataFrame,
    start: DateLike,
    end: DateLike,
    by: SegmentDimension = "department",
) -> pd.DataFrame:
    """Workforce and recruiting KPIs per department or geography.

    Segments partition the population, so segment headcounts, hires and exits sum to the
    unsegmented totals.
    """
    if by not in SEGMENT_DIMENSIONS:
        raise ValueError(f"Cannot segment by {by!r}; expected one of {SEGMENT_DIMENSIONS}.")
    values = sorted(set(employees[by]) | set(applications[by]))
    rows: list[dict[str, object]] = []
    for value in values:
        workforce = workforce_metrics(employees[employees[by] == value], start, end)
        _, recruiting = recruitment_metrics(applications[applications[by] == value], start, end)
        row = {
            "Segment": value,
            "Opening": workforce.opening,
            "Headcount": workforce.closing,
            "Hires": workforce.hires,
            "Exits": workforce.exits,
            "Attrition (%)": workforce.attrition_pct,
            "Applications": recruiting["applications"],
            "Accepted": recruiting["accepted"],
            "Hired": recruiting["hired"],
            "Offer acceptance (%)": recruiting["offer_acceptance_pct"],
            "Median time to hire": recruiting["median_time_to_hire_days"],
        }
        rows.append(row)
    return pd.DataFrame(rows, columns=SEGMENT_COLUMNS)


def retention_cohorts(
    employees: pd.DataFrame,
    end: DateLike,
    months: Sequence[int] = RETENTION_HORIZONS_MONTHS,
) -> pd.DataFrame:
    """Quarterly hire-cohort retention at fixed tenure horizons, as of ``end``.

    An employee enters a horizon's denominator only once ``hired_on + horizon`` is on or
    before ``end``; immature hires are excluded rather than counted as retained.
    """
    end_ts = pd.Timestamp(end)
    hired = employees[employees["hired_on"] <= end_ts].copy()
    hired["Cohort"] = hired["hired_on"].dt.to_period("Q").astype(str)
    rows: list[tuple[object, ...]] = []
    for cohort, members in hired.groupby("Cohort"):
        for horizon_months in months:
            horizon = members["hired_on"] + pd.DateOffset(months=horizon_months)
            eligible = horizon <= end_ts
            stayed = members["exited_on"].isna() | (members["exited_on"] > horizon)
            eligible_count = int(eligible.sum())
            retained_count = int((eligible & stayed).sum())
            retention_pct = 100 * retained_count / eligible_count if eligible_count else None
            rows.append((cohort, horizon_months, eligible_count, retained_count, retention_pct))
    return pd.DataFrame(rows, columns=RETENTION_COLUMNS)


def stage_durations(applications: pd.DataFrame, start: DateLike, end: DateLike) -> pd.DataFrame:
    """Median and P90 days between consecutive stages, for transitions completed by ``end``."""
    start_ts, end_ts = pd.Timestamp(start), pd.Timestamp(end)
    cohort = applications[applications["applied_on"].between(start_ts, end_ts)]
    transitions = zip(STAGE_TRANSITION_LABELS, pairwise(STAGE_COLUMNS), strict=True)
    rows: list[tuple[object, ...]] = []
    for label, (from_column, to_column) in transitions:
        reached = cohort[from_column].notna() & cohort[to_column].notna()
        completed = cohort[reached & (cohort[to_column] <= end_ts)]
        days = (completed[to_column] - completed[from_column]).dt.days
        median_days = days.median() if len(days) else None
        p90_days = days.quantile(P90_QUANTILE) if len(days) else None
        rows.append((label, len(days), median_days, p90_days))
    return pd.DataFrame(rows, columns=DURATION_COLUMNS)


def plan_headcount(
    opening: float,
    monthly_hires: float,
    monthly_exit_pct: float,
    months: int = PLANNING_HORIZON_MONTHS,
) -> pd.DataFrame:
    """Illustrative headcount scenario; not a forecast.

    Each month, ``monthly_exit_pct`` percent of that month's opening headcount leaves and
    ``monthly_hires`` people join.
    """
    if opening < 0:
        raise ValueError("Opening headcount cannot be negative.")
    if monthly_hires < 0:
        raise ValueError("Monthly hires cannot be negative.")
    if not 0 <= monthly_exit_pct <= 100:
        raise ValueError("Monthly exit rate must be between 0 and 100 percent.")
    if months < 1:
        raise ValueError("Planning horizon must be at least one month.")

    projected = float(opening)
    rows: list[tuple[int, float, float, float]] = []
    for month in range(1, months + 1):
        expected_exits = projected * monthly_exit_pct / 100
        projected = projected - expected_exits + monthly_hires
        rows.append((month, projected, monthly_hires, expected_exits))
    return pd.DataFrame(rows, columns=PLAN_COLUMNS)
