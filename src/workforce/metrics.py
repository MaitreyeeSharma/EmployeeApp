"""Headcount, attrition and recruitment-funnel metrics.

Employee frames carry ``hired_on`` and ``exited_on`` datetime columns. Application frames carry
one datetime column per recruiting stage (see ``STAGE_COLUMNS``). Missing dates are ``NaT``.
"""

from dataclasses import dataclass
from datetime import date
from typing import Final, TypedDict

import pandas as pd

DateLike = str | date

STAGE_COLUMNS: Final = (
    "applied_on",
    "screened_on",
    "interviewed_on",
    "offered_on",
    "accepted_on",
    "hired_on",
)
STAGE_LABELS: Final = ("Applied", "Screened", "Interviewed", "Offered", "Accepted", "Hired")
CONVERSION_COLUMN: Final = "Conversion from previous (%)"


@dataclass(frozen=True)
class WorkforceMetrics:
    """Headcount movement over a reporting period."""

    opening: int
    closing: int
    hires: int
    exits: int
    attrition_pct: float | None

    @property
    def net_movement(self) -> int:
        """Hires minus exits; reconciles opening to closing headcount."""
        return self.hires - self.exits


class RecruitmentSummary(TypedDict):
    """Headline recruiting figures for an application cohort."""

    applications: int
    offers: int
    accepted: int
    hired: int
    offer_acceptance_pct: float | None
    median_time_to_hire_days: float | None


def period_bounds(start: DateLike, end: DateLike) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Coerce a reporting period to timestamps, rejecting inverted ranges."""
    start_ts, end_ts = pd.Timestamp(start), pd.Timestamp(end)
    if start_ts > end_ts:
        raise ValueError("Start date must be before end date.")
    return start_ts, end_ts


def previous_period(start: DateLike, end: DateLike) -> tuple[pd.Timestamp, pd.Timestamp]:
    """The window of equal length that ends the day before ``start``."""
    start_ts, end_ts = period_bounds(start, end)
    previous_end = start_ts - pd.Timedelta(days=1)
    return previous_end - (end_ts - start_ts), previous_end


def headcount(employees: pd.DataFrame, when: DateLike) -> int:
    """Employees hired on or before ``when`` who had not exited by that date.

    An employee is no longer counted on their exit date.
    """
    snapshot = pd.Timestamp(when)
    hired = employees["hired_on"] <= snapshot
    still_employed = employees["exited_on"].isna() | (employees["exited_on"] > snapshot)
    return int((hired & still_employed).sum())


def workforce_metrics(
    employees: pd.DataFrame,
    start: DateLike,
    end: DateLike,
) -> WorkforceMetrics:
    """Opening/closing headcount, movements and attrition for an inclusive period.

    Attrition is exits over average headcount, not annualised, and ``None`` when the average
    headcount is zero.
    """
    start_ts, end_ts = period_bounds(start, end)
    opening = headcount(employees, start_ts - pd.Timedelta(days=1))
    closing = headcount(employees, end_ts)
    hires = int(employees["hired_on"].between(start_ts, end_ts).sum())
    exits = int(employees["exited_on"].between(start_ts, end_ts).sum())
    average_headcount = (opening + closing) / 2
    attrition_pct = 100 * exits / average_headcount if average_headcount else None
    return WorkforceMetrics(opening, closing, hires, exits, attrition_pct)


def monthly_workforce(employees: pd.DataFrame, start: DateLike, end: DateLike) -> pd.DataFrame:
    """Month-by-month workforce metrics; the first and last months are clipped to the period."""
    start_ts, end_ts = pd.Timestamp(start), pd.Timestamp(end)
    months = pd.period_range(start_ts.to_period("M"), end_ts.to_period("M"), freq="M")
    rows: list[dict[str, object]] = []
    for month in months:
        month_start = month.start_time.normalize()
        month_end = month.end_time.normalize()
        first_day = month_start if month_start > start_ts else start_ts
        last_day = month_end if month_end < end_ts else end_ts
        result = workforce_metrics(employees, first_day, last_day)
        rows.append(
            {
                "Month": last_day,
                "Headcount": result.closing,
                "Hires": result.hires,
                "Exits": result.exits,
                "Attrition (%)": result.attrition_pct,
            }
        )
    return pd.DataFrame(rows)


def recruitment_metrics(
    applications: pd.DataFrame,
    start: DateLike,
    end: DateLike,
) -> tuple[pd.DataFrame, RecruitmentSummary]:
    """Funnel and summary for applications submitted within the period.

    Stages are counted only if reached by ``end``; later dates are treated as not yet observed,
    so recent cohorts are right-censored rather than projected.
    """
    start_ts, end_ts = period_bounds(start, end)
    cohort = applications[applications["applied_on"].between(start_ts, end_ts)]
    counts = {
        column: int((cohort[column].notna() & (cohort[column] <= end_ts)).sum())
        for column in STAGE_COLUMNS
    }

    funnel = pd.DataFrame({"Stage": list(STAGE_LABELS), "Count": list(counts.values())})
    previous_count = funnel["Count"].shift().replace(0, float("nan"))
    funnel[CONVERSION_COLUMN] = funnel["Count"].div(previous_count) * 100

    hired = cohort[cohort["hired_on"].notna() & (cohort["hired_on"] <= end_ts)]
    days_to_hire = (hired["hired_on"] - hired["applied_on"]).dt.days
    median_days = float(days_to_hire.median()) if not days_to_hire.empty else None
    offers = counts["offered_on"]
    accepted = counts["accepted_on"]
    summary: RecruitmentSummary = {
        "applications": counts["applied_on"],
        "offers": offers,
        "accepted": accepted,
        "hired": counts["hired_on"],
        "offer_acceptance_pct": accepted / offers * 100 if offers else None,
        "median_time_to_hire_days": median_days,
    }
    return funnel, summary
