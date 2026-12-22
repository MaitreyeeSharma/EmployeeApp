# Workforce & Recruitment Analytics

[![CI](https://github.com/MaitreyeeSharma/EmployeeApp/actions/workflows/ci.yml/badge.svg)](https://github.com/MaitreyeeSharma/EmployeeApp/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Checked with mypy](https://img.shields.io/badge/types-mypy-blue)](https://mypy-lang.org/)

An interactive HR analytics dashboard built with Python, Panel, Plotly and SQL. A seeded generator
loads 600 synthetic employee records and 1,500 job applications into a small SQLite star schema; a
tested metric layer turns them into headcount, attrition, retention, recruiting-funnel and
headcount-planning views, filterable by period, department and geography, with a seven-sheet
Excel export. All data is fictional.

![Dashboard overview on synthetic data](docs/dashboard.png)

## Features

| View | What it shows |
|---|---|
| Executive overview | Closing headcount and net movement against the previous period, attrition, offer acceptance, monthly trends and a department/geography scorecard |
| Retention | Quarterly hire cohorts retained at 3, 6, 12, 18 and 24 months, using only employees observed for the full horizon |
| Recruitment | Application-cohort funnel with stage conversion, time to hire, and median/P90 stage cycle times |
| Scenario planning | 12-month headcount projection driven by monthly hires and exit-rate sliders |
| Excel export | Summary, Trend, Funnel, Segments, Retention, Cycle times and Scenario sheets for the current filters |

## Architecture

```mermaid
flowchart LR
    env[WORKFORCE_* env vars] --> settings[config.Settings]
    settings --> repo
    gen[Seeded synthetic generator] --> db[(SQLite star schema)]
    db --> repo[WorkforceRepository<br/>parameterized SQL]
    repo --> metrics[metrics / analytics<br/>pure pandas functions]
    metrics --> reporting[reporting<br/>scope + Excel export]
    metrics --> views[dashboard views<br/>Panel + Plotly]
    reporting --> views
```

The metric layer has no UI dependencies: every KPI is a function of DataFrames and dates, which
keeps it straightforward to unit test. The dashboard only wires widgets to those functions.

## Project structure

```text
.
├── app.py                      # `panel serve app.py` entry point
├── src/workforce/
│   ├── config.py               # env-driven Settings, logging setup
│   ├── warehouse.py            # schema, synthetic data generator, repository
│   ├── metrics.py              # headcount, attrition, recruitment funnel
│   ├── analytics.py            # segments, retention cohorts, cycle times, planning
│   ├── reporting.py            # report scope and Excel workbook export
│   └── dashboard/
│       ├── app.py              # per-session widgets, export callback, page template
│       ├── views.py            # one function per tab
│       ├── components.py       # KPI cards, chart and table wrappers
│       ├── theme.py            # colours and Plotly defaults
│       └── server.py           # `workforce-dashboard` console script
├── tests/                      # pytest suite (unit + dashboard smoke tests)
├── sql/sqlserver_schema.sql    # equivalent schema for SQL Server (not used at runtime)
├── scripts/capture_preview.py  # regenerates docs/dashboard.png with Playwright
├── Dockerfile, docker-compose.yml
└── pyproject.toml              # packaging and tool configuration
```

## Quick start

Requires Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
panel serve app.py --show        # or: workforce-dashboard --show
```

The app is served at <http://localhost:5006/app>.

### Docker

```bash
docker compose up --build
```

The image runs as a non-root user, stores the SQLite warehouse in the `workforce-data` volume and
exposes a health check at `/liveness`. When serving under a different host name, set
`ALLOWED_WEBSOCKET_ORIGIN` to the `host:port` used in the browser.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `WORKFORCE_DB_PATH` | `:memory:` | SQLite database. A new file is created and seeded on first start; an existing one is reused as-is. |
| `WORKFORCE_SEED` | `42` | Random seed for the synthetic dataset |
| `WORKFORCE_DATA_START` | `2023-01-01` | First date of generated data and of the period slider |
| `WORKFORCE_DATA_END` | `2025-12-31` | Last date of generated data; the default view is this date's calendar year |
| `WORKFORCE_LOG_LEVEL` | `INFO` | Log level for the `workforce` package |
| `ALLOWED_WEBSOCKET_ORIGIN` | `localhost:5006` | Docker only: origin passed to `panel serve --allow-websocket-origin` |

Seed and date range only apply when a database is created; delete the file (or volume) to
regenerate.

## KPI definitions

| Measure | Definition |
|---|---|
| Headcount | Hired on or before the snapshot date and not exited by that date (the exit date itself is not counted) |
| Net movement | Hires minus exits in the period; reconciles opening to closing headcount |
| Attrition | Exits / average of opening and closing headcount. Not annualised; undefined when the average is zero |
| Offer acceptance | Accepted / offered, for applications submitted in the period and stages reached by the end date |
| Time to hire | Median days from application to hire, among applications hired by the end date |
| Retention | Retained at hire date + horizon / employees whose horizon has fully elapsed by the end date |
| Cycle time | Median and P90 days between consecutive stages, for transitions completed by the end date |
| Scenario | Each month: headcount − (headcount × exit rate) + hires, starting from closing headcount |

## Testing and quality

```bash
make check        # ruff lint + format check, mypy, pytest with coverage
make smoke        # build the dashboard and export a workbook, no coverage gate
```

Or individually:

```bash
ruff check . && ruff format --check .
mypy
pytest                  # fails below 85% coverage of the non-UI package
pytest -m smoke --no-cov
```

The tests cover date boundaries, period reconciliation, cohort censoring, segment totals,
eligible retention denominators, stage timing, scenario validation, repository filters
(including an SQL-injection attempt), file-backed databases, settings parsing and the workbook
export. CI runs lint, type checking, the test matrix on Python 3.11 and 3.12, the dashboard smoke
test and a Docker build with a liveness probe. `pre-commit install` enables the same checks
locally.

## Design decisions

- **Censoring over projection.** Funnel stages, hires and retention horizons count only events
  observed by the selected end date. Recent cohorts look incomplete rather than optimistically
  extrapolated.
- **Eligible denominators for retention.** An employee enters a horizon's denominator only once
  that horizon has passed, so young cohorts cannot inflate retention.
- **Pure metric functions.** Metrics take DataFrames and dates and return DataFrames or small
  dataclasses; the dashboard and the Excel export reuse exactly the same code.
- **Parameterized SQL only.** Filter values are always bound parameters; table names come from a
  fixed allow-list.
- **SQLite for the demo.** Zero setup, and a file path makes the data persistent. The schema maps
  directly to the SQL Server version in `sql/`.

## Limitations

- All data is synthetic. Employees and applications are generated independently and are not linked
  at the person level, so figures are illustrative only.
- Attrition is not annualised, and the scenario planner is simple arithmetic, not a forecast.
- The repository targets SQLite; `sql/sqlserver_schema.sql` is a reference schema and is not
  wired to a SQL Server connection.
- There is no authentication; do not expose the container publicly as-is.
