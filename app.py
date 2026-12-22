from datetime import date
from io import BytesIO
import sqlite3

import pandas as pd
import panel as pn
import plotly.express as px

from workforce.warehouse import WorkforceRepository, create_demo_database
from workforce.metrics import headcount, workforce_metrics, monthly_workforce, recruitment_metrics

pn.extension("plotly", "tabulator", sizing_mode="stretch_width")
connection = sqlite3.connect(":memory:", check_same_thread=False)
create_demo_database(connection)
repo = WorkforceRepository(connection)
teams = repo.teams()
departments = pn.widgets.MultiChoice(name="Department", options=sorted(teams.department.unique().tolist()))
geographies = pn.widgets.MultiChoice(name="Geography", options=sorted(teams.geography.unique().tolist()))
period = pn.widgets.DateRangeSlider(name="Reporting period", start=date(2023, 1, 1), end=date(2025, 12, 31),
                                    value=(date(2025, 1, 1), date(2025, 12, 31)))


def selected():
    start, end = (pd.Timestamp(x).normalize() for x in period.value)
    employees = repo.employees(departments.value, geographies.value)
    applications = repo.applications(departments.value, geographies.value)
    return employees, applications, start, end


def fmt(value, suffix=""):
    return "N/A" if value is None else f"{value:,.1f}{suffix}"


def cards(items):
    return pn.Row(*[pn.Card(pn.pane.Markdown(f"## {v}"), title=k, collapsible=False) for k, v in items])


@pn.depends(period.param.value, departments.param.value, geographies.param.value)
def dashboard(*_):
    employees, applications, start, end = selected()
    w = workforce_metrics(employees, start, end)
    monthly = monthly_workforce(employees, start, end)
    funnel, r = recruitment_metrics(applications, start, end)
    breakdown = pd.DataFrame([{"Department": d, "Headcount": headcount(e, end)}
                              for d, e in employees.groupby("department")], columns=["Department", "Headcount"])
    return pn.Column(
        pn.pane.Markdown("### Workforce overview"),
        cards([("Closing headcount", f"{w.closing:,}"), ("Hires", w.hires), ("Exits", w.exits), ("Period attrition", fmt(w.attrition_pct, "%"))]),
        pn.pane.Plotly(px.line(monthly, x="Month", y="Headcount", markers=True, title="Headcount trend", template="plotly_white", color_discrete_sequence=["#176B87"]), height=310),
        pn.Row(pn.pane.Plotly(px.bar(monthly, x="Month", y=["Hires","Exits"], barmode="group", title="Monthly movements", template="plotly_white", color_discrete_sequence=["#176B87", "#E09F3E"], labels={"value": "Employees", "variable": "Movement"}), height=330),
               pn.pane.Plotly(px.bar(breakdown, x="Department", y="Headcount", title="Closing headcount by department", template="plotly_white", color_discrete_sequence=["#176B87"]), height=330)),
        pn.pane.Markdown("### Recruitment cohort"),
        cards([("Applications", r["applications"]), ("Offers", r["offers"]), ("Offer acceptance", fmt(r["offer_acceptance_pct"], "%")),
               ("Median time to hire", fmt(r["median_time_to_hire_days"], " days"))]),
        pn.pane.Plotly(px.funnel(funnel, x="Count", y="Stage", title="Stage conversion by period end", template="plotly_white", color_discrete_sequence=["#176B87"]), height=390),
        pn.widgets.Tabulator(funnel.round(2), disabled=True, show_index=False),
        pn.pane.Markdown("**Interpretation:** recruitment measures follow applications submitted in the selected period and only count stages reached by the period end. The most recent cohorts may be incomplete. Attrition is not annualized.")
    )


def export_report():
    e, a, start, end = selected()
    w, (funnel, r) = workforce_metrics(e, start, end), recruitment_metrics(a, start, end)
    from dataclasses import asdict
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        pd.DataFrame([{**asdict(w), **r, "start": start, "end": end}]).to_excel(writer, sheet_name="Summary", index=False)
        monthly_workforce(e, start, end).to_excel(writer, sheet_name="Workforce Trend", index=False)
        funnel.to_excel(writer, sheet_name="Recruitment Funnel", index=False)
    buffer.seek(0)
    return buffer


pn.template.FastListTemplate(
    title="Workforce Analytics", header_background="#16394A", accent_base_color="#176B87",
    sidebar=[pn.pane.Markdown("Fictional workforce data • select reporting scope"), period, departments, geographies,
             pn.widgets.FileDownload(callback=export_report, filename="workforce_report.xlsx", label="Export Excel report")],
    main=[pn.pane.Markdown("Executive analytics | Demonstration dataset, not real employee records"), dashboard],
).servable()
