"""Reusable segment, cohort and planning metrics for the executive dashboard."""
import pandas as pd
from .metrics import workforce_metrics, recruitment_metrics, STAGES

def segments(employees, applications, start, end, by="department"):
    cols = ["Segment", "Opening", "Headcount", "Hires", "Exits", "Attrition (%)", "Applications", "Accepted", "Hired", "Offer acceptance (%)", "Median time to hire"]
    values = sorted(set(employees[by]) | set(applications[by]))
    rows = []
    for value in values:
        w = workforce_metrics(employees[employees[by] == value], start, end)
        _, r = recruitment_metrics(applications[applications[by] == value], start, end)
        rows.append([value,w.opening,w.closing,w.hires,w.exits,w.attrition_pct,r["applications"],r["accepted"],r["hired"],r["offer_acceptance_pct"],r["median_time_to_hire_days"]])
    return pd.DataFrame(rows, columns=cols)

def retention_cohorts(employees, end, months=(3,6,12,18,24)):
    """Only employees with sufficient observation time enter each horizon denominator."""
    end = pd.Timestamp(end)
    rows = []
    frame = employees[employees.hired_on <= end].copy()
    frame["Cohort"] = frame.hired_on.dt.to_period("Q").astype(str)
    for cohort, g in frame.groupby("Cohort"):
        for m in months:
            horizon = g.hired_on + pd.DateOffset(months=m)
            eligible = horizon <= end
            n = int(eligible.sum())
            retained = int((eligible & (g.exited_on.isna() | (g.exited_on > horizon))).sum())
            rows.append((cohort,m,n,retained,100*retained/n if n else None))
    return pd.DataFrame(rows,columns=["Cohort","Months","Eligible","Retained","Retention (%)"])

def stage_durations(applications,start,end):
    cohort = applications[applications.applied_on.between(pd.Timestamp(start),pd.Timestamp(end))]
    labels = ["Apply to screen","Screen to interview","Interview to offer","Offer to accept","Accept to hire"]
    rows = []
    for label,a,b in zip(labels,STAGES,STAGES[1:]):
        valid = cohort[a].notna() & cohort[b].notna() & (cohort[b] <= pd.Timestamp(end))
        days = (cohort.loc[valid,b]-cohort.loc[valid,a]).dt.days
        rows.append([label,len(days),days.median() if len(days) else None,days.quantile(.9) if len(days) else None])
    return pd.DataFrame(rows,columns=["Stage","Completed","Median days","P90 days"])

def plan_headcount(opening, monthly_hires, monthly_exit_pct, months=12):
    """Scenario, not a prediction: exits apply to opening headcount each month."""
    if opening < 0 or monthly_hires < 0 or not 0 <= monthly_exit_pct <= 100 or months < 1:
        raise ValueError("Invalid scenario inputs")
    rows=[]; hc=float(opening)
    for month in range(1,months+1):
        exits=hc*monthly_exit_pct/100
        hc=hc-exits+monthly_hires
        rows.append([month,hc,monthly_hires,exits])
    return pd.DataFrame(rows,columns=["Month","Headcount","Hires","Expected exits"])
