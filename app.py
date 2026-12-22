from datetime import date
from io import BytesIO
from dataclasses import asdict
import sqlite3
import pandas as pd
import panel as pn
import plotly.express as px
import plotly.graph_objects as go
from workforce.warehouse import WorkforceRepository, create_demo_database
from workforce.metrics import workforce_metrics, monthly_workforce, recruitment_metrics
from workforce.analytics import segments, retention_cohorts, stage_durations, plan_headcount

pn.extension("plotly","tabulator",sizing_mode="stretch_width")
connection=sqlite3.connect(":memory:",check_same_thread=False)
create_demo_database(connection)
repo=WorkforceRepository(connection); teams=repo.teams()
departments=pn.widgets.MultiChoice(name="Department",options=sorted(teams.department.unique().tolist()))
geographies=pn.widgets.MultiChoice(name="Geography",options=sorted(teams.geography.unique().tolist()))
period=pn.widgets.DateRangeSlider(name="Reporting period",start=date(2023,1,1),end=date(2025,12,31),value=(date(2025,1,1),date(2025,12,31)))
group=pn.widgets.RadioButtonGroup(name="Segment by",options=["Department","Geography"],value="Department",button_type="primary")
hires=pn.widgets.IntSlider(name="Monthly hires (scenario)",start=0,end=50,value=12)
exit_rate=pn.widgets.FloatSlider(name="Monthly exit rate (%)",start=0,end=8,step=.25,value=1.5)
PALETTE=["#147D82","#E6A23C","#6476BC","#BD5D6A"]
def selected():
    start,end=(pd.Timestamp(x).normalize() for x in period.value)
    return repo.employees(departments.value,geographies.value),repo.applications(departments.value,geographies.value),start,end
def fmt(v,suffix=""):
    return "N/A" if v is None or pd.isna(v) else f"{v:,.1f}{suffix}"
def cards(items):
    return pn.Row(*[pn.pane.HTML(f'<div style="background:#fff;border:1px solid #dce5e9;border-radius:12px;padding:16px 18px;min-height:112px"><div style="color:#546576;font-size:13px;font-weight:600">{label}</div><div style="font-size:30px;font-weight:700;color:#183649;margin:8px 0">{value}</div><div style="font-size:12px;color:#627485">{note}</div></div>',sizing_mode="stretch_width") for label,value,note in items])
def fig(chart,height=310):
    chart.update_layout(template="plotly_white",font=dict(family="Arial",color="#244256",size=12),paper_bgcolor="#fff",plot_bgcolor="#fff",margin=dict(l=36,r=22,t=58,b=40),legend=dict(orientation="h",y=-.22),height=height)
    return pn.pane.Plotly(chart,height=height,config={"displayModeBar":False},sizing_mode="stretch_width")
def table(frame):
    return pn.widgets.Tabulator(frame.round(2),disabled=True,show_index=False,pagination="local",page_size=8,layout="fit_data_stretch")
def heading(title,sub):
    return pn.pane.Markdown(f"## {title}\n{sub}",margin=(5,8,0,8))
def panel(*items):
    return pn.Column(*items,styles={"background":"#ffffff","border":"1px solid #dce5e9","border-radius":"12px","padding":"10px"})

@pn.depends(period.param.value,departments.param.value,geographies.param.value,group.param.value,hires.param.value,exit_rate.param.value)
def dashboard(*_):
    e,a,start,end=selected(); w=workforce_metrics(e,start,end); m=monthly_workforce(e,start,end)
    f,r=recruitment_metrics(a,start,end); s=segments(e,a,start,end,group.value.lower())
    prev_end=start-pd.Timedelta(days=1); prev_start=prev_end-(end-start)
    prev=workforce_metrics(e,prev_start,prev_end)
    retention=retention_cohorts(e,end); durations=stage_durations(a,start,end)
    change=w.closing-prev.closing
    overview=pn.Column(heading("Executive overview",f"{start:%d %b %Y} – {end:%d %b %Y} • synthetic workforce and recruiting cohorts"),
       cards([("Closing headcount",f"{w.closing:,}",f"{change:+,} vs previous period end"),("Net movement",f"{w.hires-w.exits:+,}",f"{w.hires} hires · {w.exits} exits"),("Period attrition",fmt(w.attrition_pct,"%"),f"Prior period: {fmt(prev.attrition_pct,'%')}"),("Offer acceptance",fmt(r["offer_acceptance_pct"],"%"),f'{r["offers"]} offers in cohort')]),
       pn.Row(panel(fig(px.line(m,x="Month",y="Headcount",markers=True,title="Headcount trajectory",color_discrete_sequence=PALETTE))),panel(fig(px.bar(m,x="Month",y=["Hires","Exits"],barmode="group",title="Workforce movement",color_discrete_sequence=PALETTE)))),
       pn.Row(panel(fig(px.bar(s,y="Segment",x="Headcount",orientation="h",title="Headcount by segment",color_discrete_sequence=PALETTE))),panel(fig(px.bar(s,x="Segment",y="Attrition (%)",title="Attrition by segment",color_discrete_sequence=["#BD5D6A"])))),
       panel(heading("Segment scorecard","Compare workforce and hiring outcomes by selected dimension."),table(s)))
    if retention.empty: heat=go.Figure().update_layout(title="No observed retention cohorts")
    else:
        pivot=retention.pivot(index="Cohort",columns="Months",values="Retention (%)")
        heat=go.Figure(go.Heatmap(z=pivot.values,x=[f"{v}m" for v in pivot.columns],y=pivot.index,colorscale="Teal",zmin=0,zmax=100,colorbar=dict(title="% retained"),hoverongaps=False))
        heat.update_layout(title="Hire-cohort retention at fixed horizons")
    talent=pn.Column(heading("Retention & workforce mix","Eligible denominators exclude immature hire cohorts."),
       panel(fig(heat,390)),panel(table(retention)),pn.pane.Markdown("Retention uses only hires observed through the selected horizon, as of the period end. The cohorts may include hires before the selected period."))
    recruit=pn.Column(heading("Talent acquisition","Application cohorts are censored at the selected end date."),
       cards([("Applications",r["applications"],"Submitted in range"),("Hired",r["hired"],"Observed by end date"),("Time to hire",fmt(r["median_time_to_hire_days"],"d"),"Median among completed hires"),("Accepted",r["accepted"],"Observed offers accepted")]),
       pn.Row(panel(fig(px.funnel(f,x="Count",y="Stage",title="Recruitment funnel",color_discrete_sequence=PALETTE),380)),
              panel(fig(px.bar(durations,y="Stage",x=["Median days","P90 days"],barmode="group",orientation="h",title="Completed stage cycle times",color_discrete_sequence=PALETTE),380))),
       panel(table(f)),panel(table(durations)))
    scenarios=pn.Column(heading("Headcount planning","Illustrative 12-month scenario. Not a forecast or recommendation."),
        pn.Row(hires,exit_rate),panel(fig(px.line(plan_headcount(w.closing,hires.value,exit_rate.value),x="Month",y="Headcount",markers=True,title="Projected headcount under selected assumptions",color_discrete_sequence=PALETTE),360)),
        panel(table(plan_headcount(w.closing,hires.value,exit_rate.value))))
    return pn.Tabs(("Overview",overview),("Retention",talent),("Recruitment",recruit),("Scenario planning",scenarios),dynamic=False)

def export_report():
    e,a,start,end=selected(); w=workforce_metrics(e,start,end); f,r=recruitment_metrics(a,start,end)
    b=BytesIO()
    with pd.ExcelWriter(b,engine="openpyxl") as writer:
        for name,data in {"Summary":pd.DataFrame([{**asdict(w),**r,"start":start,"end":end}]),"Trend":monthly_workforce(e,start,end),"Funnel":f,"Segments":segments(e,a,start,end,group.value.lower()),"Retention":retention_cohorts(e,end),"Cycle times":stage_durations(a,start,end),"Scenario":plan_headcount(w.closing,hires.value,exit_rate.value)}.items():
            data.to_excel(writer,sheet_name=name,index=False)
    b.seek(0);return b
pn.template.FastListTemplate(title="Workforce Intelligence",header_background="#173847",accent_base_color="#147D82",sidebar=[pn.pane.Markdown("### Reporting scope"),period,departments,geographies,group,pn.widgets.FileDownload(callback=export_report,filename="workforce_intelligence.xlsx",label="Export workbook",button_type="primary"),pn.pane.Markdown("Demo data · No real employees or applicants.")],main=[dashboard]).servable()
