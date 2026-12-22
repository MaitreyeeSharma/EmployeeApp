# Workforce Intelligence | Human Capital Analytics
![CI](https://github.com/MaitreyeeSharma/EmployeeApp/actions/workflows/ci.yml/badge.svg)

A Python/SQL executive analytics portfolio project for workforce and recruitment decision support. The dataset is entirely synthetic: 600 employment records, 1,500 independent application records, four departments, three geographies and three years.

## Business problem
A leadership team needs a consistent view of workforce movement, retention, recruiting conversion and headcount planning. This application translates a reusable metric layer into an interactive, filtered management dashboard and a seven-sheet Excel export.

## Application preview

![Running application preview on fictional demonstration data](docs/dashboard.png)

## Application
| View | Analytics |
|---|---|
| Executive overview | Headcount comparison, net movement, attrition vs prior period, offer acceptance, trends and segment scorecard |
| Retention | Quarterly hiring cohorts; retention at 3, 6, 12, 18 and 24 months with eligible denominators |
| Recruitment | Cohort funnel, stage conversion, median and P90 cycle times, time to hire |
| Scenario planning | Interactive 12-month headcount sensitivity to hires and monthly exit assumptions |
| Export | Summary, trend, funnel, segments, retention, cycle times, scenario sheets |

All views support date, department and geography scope; scorecards toggle department/geography. Retention uses all scoped hires observed by the end date.

## Architecture
```mermaid
flowchart LR
 A[Deterministic synthetic data] --> B[(SQLite star schema)]
 B --> C[Parameterized repository]
 C --> D[Metric and cohort layer]
 D --> E[Panel / Plotly views]
 D --> F[Excel workbook]
```

| Component | Responsibility |
|---|---|
| workforce/warehouse.py | Demo data, dimensional schema, SQL parameterized query layer |
| workforce/metrics.py | Headcount, attrition and cohort funnel |
| workforce/analytics.py | Segments, retention, cycle times and scenario mathematics |
| app.py | Reactive dashboard, filters and Excel exports |
| sql/sqlserver_schema.sql | Illustrative SQL Server schema adaptation |
| tests/ | Unit tests; CI also checks dashboard construction and export |

## Quick start
Python 3.11+.
```bash
python -m venv .venv
# Activate the environment.
pip install -r requirements.txt
panel serve app.py --show
```

## KPI dictionary
| Measure | Definition |
|---|---|
| Headcount | Hired by snapshot date and not exited by that date |
| Net movement | Hires minus exits in period; reconciles opening to closing headcount |
| Attrition | Exits / average opening and closing headcount; non-annualized; undefined at zero denominator |
| Offer acceptance | Accepted offers / offers observed by end date in application cohort |
| Retention | Retained at hire-date-plus-horizon / employees observed through horizon |
| Cycle time | Median/P90 days between consecutive completed stages by end date |
| Planning | Opening headcount minus assumed exits plus assumed hires each month |

## Validation
```bash
python -m unittest discover -s tests -v
```
Tests cover date boundaries, reconciliation, cohort censoring, SQL filtering, eligible retention denominators, stage timing and planning arithmetic.

## Limitations
Not a production HR system, prediction model or individual employment decision tool. Recent recruiting cohorts may be incomplete. Synthetic employment and application tables are independently generated and are not joined at a person level. The SQL Server schema is illustrative; runtime uses SQLite.
