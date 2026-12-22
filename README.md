# Workforce & Recruitment Analytics Platform

An executive Human Capital analytics portfolio application built in Python, Panel and SQL. It demonstrates both reusable analytical logic and a code-driven, interactive dashboard, without using any real employee or applicant data.

## Dashboard preview

![Actual running dashboard on demo data](docs/dashboard.png)

## Run

Python 3.11+.

```bash
python -m venv .venv
# Activate the virtual environment.
python -m pip install -r requirements.txt
panel serve app.py --show
```

The application creates an in-memory SQLite warehouse containing 600 synthetic employment records and 1,500 synthetic applications across four fictional departments and three geographies (2023–2025). Employment and recruitment cohorts are independently generated demonstration datasets; they are not linked at a person level.

## Capabilities

- As-of-date headcount, hires, exits and period attrition.
- Monthly movement trends and departmental headcount.
- Recruitment funnel and stage conversion, offer acceptance and median time to hire.
- Date, department and geography filters.
- Excel management report using the selected scope.

## Warehouse model

```text
                 DimTeam (department, geography)
                      /                 \
          FactEmployment              FactApplication
          employment interval         stage milestone dates
```

The database repository uses parameterized filters and separates data access from calculations. SQLite is used for a zero-configuration demo; `sql/sqlserver_schema.sql` contains a dimensional-model adaptation for Microsoft SQL Server, which has not been live-tested or connected to the application.

## KPI definitions

| KPI | Definition |
| --- | --- |
| Closing headcount | Hired on/before period end, with no exit or exit after period end |
| Opening headcount | Active on the day before period start |
| Hires / exits | Employment start / exit date within selected period |
| Period attrition | Exits / average of opening and closing headcount; undefined at zero denominator, not annualized |
| Recruitment funnel | Applications submitted within period; stage counts observed by period end |
| Offer acceptance | Accepted offers / offers extended in selected cohort, observed by period end |
| Time to hire | Median days from application to hire for completed hires in cohort |

Recent cohorts may not have completed all stages and conversions should not be treated as unconditional final conversion rates.

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests verify employment movements, headcount boundaries, attrition denominators, period slicing, recruitment censoring and warehouse query filtering. CI includes dashboard and Excel-export smoke checks.

This is a fictional analytics demonstration, not a deployed HR system. It does not predict or recommend individual employment outcomes and has not been validated against real HR data.
