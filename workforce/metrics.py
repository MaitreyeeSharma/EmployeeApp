from dataclasses import dataclass
import pandas as pd

STAGES = ["applied_on", "screened_on", "interviewed_on", "offered_on", "accepted_on", "hired_on"]


def headcount(employees, when):
    when = pd.Timestamp(when)
    return int(((employees.hired_on <= when) & (employees.exited_on.isna() | (employees.exited_on > when))).sum())


@dataclass(frozen=True)
class WorkforceMetrics:
    opening: int
    closing: int
    hires: int
    exits: int
    attrition_pct: float | None


def workforce_metrics(employees, start, end):
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if start > end:
        raise ValueError("Start date must be before end date.")
    opening, closing = headcount(employees, start - pd.Timedelta(days=1)), headcount(employees, end)
    hires = int(employees.hired_on.between(start, end).sum())
    exits = int(employees.exited_on.between(start, end).sum())
    denominator = (opening + closing) / 2
    return WorkforceMetrics(opening, closing, hires, exits, 100 * exits / denominator if denominator else None)


def monthly_workforce(employees, start, end):
    periods = pd.period_range(pd.Timestamp(start).to_period("M"), pd.Timestamp(end).to_period("M"), freq="M")
    rows = []
    for period in periods:
        first = max(period.start_time.normalize(), pd.Timestamp(start))
        last = min(period.end_time.normalize(), pd.Timestamp(end))
        result = workforce_metrics(employees, first, last)
        rows.append({"Month": last, "Headcount": result.closing, "Hires": result.hires, "Exits": result.exits, "Attrition (%)": result.attrition_pct})
    return pd.DataFrame(rows)


def recruitment_metrics(applications, start, end):
    """Application cohort within the period, stages reached by end date."""
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if start > end:
        raise ValueError("Start date must be before end date.")
    cohort = applications.loc[applications.applied_on.between(start, end)]
    counts = [int((cohort[s].notna() & (cohort[s] <= end)).sum()) for s in STAGES]
    funnel = pd.DataFrame({"Stage": ["Applied", "Screened", "Interviewed", "Offered", "Accepted", "Hired"], "Count": counts})
    funnel["Conversion from previous (%)"] = funnel.Count.div(funnel.Count.shift().replace(0, float("nan"))) * 100
    completed = cohort.loc[cohort.hired_on.notna() & (cohort.hired_on <= end)]
    days = (completed.hired_on - completed.applied_on).dt.days
    return funnel, {"applications": counts[0], "offers": counts[3], "accepted": counts[4], "hired": counts[5],
                    "offer_acceptance_pct": counts[4] / counts[3] * 100 if counts[3] else None,
                    "median_time_to_hire_days": float(days.median()) if not days.empty else None}
