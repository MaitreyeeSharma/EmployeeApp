# Workforce & Recruitment Analytics

## Problem

Recruiters need to see which hiring stages lose candidates. Aggregate headcount obscures differences between teams and recruiting cohorts.

See the [system architecture](#architecture) for the main pipeline.

## Hiring funnel review

Enter cumulative counts from a single cohort per row. Each stage must be a subset of the preceding stage. A dash marks an empty denominator.

![Hiring funnel review running locally with fictional input](review/preview.png)

Download the repository and open [review/index.html](review/index.html) locally. Expand **Edit input records**, change the example JSON and select **Apply changes**. Filter the table to export just the visible rows. This standalone tool processes up to 500 records in memory and has no live connection to the main application.

Run `node review/analysis.test.cjs` from the repository root to check the calculations and input validation with Node.js 22.

## Project overview

**An interactive HR KPI dashboard and Excel report, built with Python, Panel, Plotly and SQL on a synthetic HR warehouse.**

[![CI](https://github.com/MaitreyeeSharma/Workforce-Recruitment-Analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/MaitreyeeSharma/Workforce-Recruitment-Analytics/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Checked with mypy](https://img.shields.io/badge/types-mypy-blue)](https://mypy-lang.org/)

![Dashboard overview on synthetic data](docs/dashboard.png)

## Overview

HR teams often answer the same questions every month: how many people do we have, how many left, how well do new hires stay, and where do candidates drop out of the hiring process. This project answers those questions in one browser dashboard. A seeded generator loads 600 synthetic employee records and 1,500 job applications into a small SQLite star schema, and a tested metric layer turns them into headcount, attrition, retention, recruiting-funnel and headcount-planning views. Every view can be filtered by period, department and geography, and exported to a seven-sheet Excel workbook. All data is fictional.

**Highlights**

- **Four dashboard tabs:** overview, retention cohorts, recruitment funnel and scenario planning.
- **Clear KPI definitions:** every measure has a written definition, and events after the selected end date are never counted.
- **Excel reporting:** one click exports the current view to a seven-sheet workbook.
- **Tested metric layer:** 74 tests, with 100% coverage of the non-UI package (85% gate in CI).
- **Safe SQL:** all filters are bound parameters, checked by an SQL-injection test.
- **Production basics:** typed code, Docker image with health check, and a five-job CI pipeline.

## Table of contents

- [Tech stack](#tech-stack)
- [Architecture](#architecture)
- [Getting started](#getting-started)
- [Usage](#usage)
- [Configuration](#configuration)
- [Project structure](#project-structure)
- [Testing and quality](#testing-and-quality)
- [Design decisions](#design-decisions)
- [Limitations](#limitations)
- [Changelog](#changelog)

## Tech stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| Dashboard | Panel (FastListTemplate), Plotly, Tabulator |
| Data | SQLite star schema, SQL, pandas |
| Reporting | openpyxl (Excel export) |
| Quality | pytest, pytest-cov, Ruff, mypy, pre-commit |
| Delivery | Docker, Docker Compose, GitHub Actions |

## Architecture

```mermaid
flowchart LR
    env[WORKFORCE_* env vars] --> settings[config.Settings]
    gen[Seeded generator] --> db[(SQLite star schema)]
    settings --> repo[WorkforceRepository<br/>parameterized SQL]
    db --> repo
    repo --> metrics[metrics + analytics<br/>pure pandas]
    metrics --> views[Dashboard<br/>Panel + Plotly]
    metrics --> reporting[reporting<br/>Excel export]
    reporting --> views
```

**How it works**

1. `Settings` reads the `WORKFORCE_*` environment variables (database path, seed, date range, log level).
2. On first start, the generator creates the star schema (`dim_team`, `fact_employment`, `fact_application`) and loads a repeatable synthetic dataset.
3. `WorkforceRepository` returns employees and applications as DataFrames, filtered by department and geography with bound SQL parameters.
4. Pure functions in `metrics` and `analytics` compute every KPI from those DataFrames and the selected dates.
5. The Panel dashboard renders the results as tabs; `reporting` reuses the same functions to build the Excel workbook.

| Module | Responsibility |
|---|---|
| `workforce.config` | Environment-driven `Settings` and logging setup |
| `workforce.warehouse` | Schema, synthetic data generator, `WorkforceRepository` |
| `workforce.metrics` | Headcount, attrition, monthly trend, recruitment funnel |
| `workforce.analytics` | Segments, retention cohorts, stage cycle times, headcount planning |
| `workforce.reporting` | Validated `ReportScope` and the Excel workbook export |
| `workforce.dashboard` | Widgets, tabs, KPI cards, theme and the `workforce-dashboard` server |

## Getting started

### Prerequisites

- Python 3.11 or newer
- Git
- Docker (optional, for the container)

### Installation

```bash
git clone https://github.com/MaitreyeeSharma/Workforce-Recruitment-Analytics.git
cd EmployeeApp
python -m venv .venv
```

Activate the virtual environment:

```bash
# macOS / Linux
source .venv/bin/activate
```

```powershell
# Windows (PowerShell)
.venv\Scripts\activate
```

Install the package with development tools:

```bash
pip install -e ".[dev]"
```

### Run locally

```bash
panel serve app.py --show
```

Or use the console script, which accepts `--address`, `--port`, `--allow-websocket-origin` and `--show`:

```bash
workforce-dashboard --show
```

Open <http://localhost:5006/app>. With the default settings the data lives in memory and is regenerated on each start.

### Run with Docker

```bash
docker compose up --build
```

Then open <http://localhost:5006/app>. The image runs as a non-root user, stores the SQLite file in the `workforce-data` volume and exposes a health check at `/liveness`. If you serve it under another host name, set `ALLOWED_WEBSOCKET_ORIGIN` to the `host:port` used in the browser.

## Usage

Use the sidebar to set the **reporting period**, filter by **department** (Technology, Operations, Research, Corporate) and **geography** (India, Europe, North America), and choose whether segments are grouped by department or geography. Every tab updates immediately. The default period is the last calendar year of data.

| Tab | What it shows |
|---|---|
| Overview | Closing headcount and net movement against the previous period, attrition, offer acceptance, monthly trends and a department/geography scorecard |
| Retention | Quarterly hire cohorts retained at 3, 6, 12, 18 and 24 months, using only employees observed for the full horizon |
| Recruitment | Application-cohort funnel with stage conversion, time to hire, and median/P90 stage cycle times |
| Scenario planning | 12-month headcount projection driven by monthly hires (default 12) and monthly exit-rate (default 1.5%) sliders |

Click **Export workbook** to download `workforce_intelligence.xlsx` for the current filters:

| Sheet | Contents |
|---|---|
| Summary | Headline workforce and recruiting KPIs with the period start and end |
| Trend | Monthly headcount, hires, exits and attrition |
| Funnel | Applications reaching each stage and stage conversion |
| Segments | Scorecard by department or geography |
| Retention | Retention by hire cohort and horizon |
| Cycle times | Median and P90 days between stages |
| Scenario | 12-month headcount projection |

<details>
<summary><strong>KPI definitions</strong></summary>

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

</details>

## Configuration

All settings are optional environment variables.

| Variable | Default | Purpose |
|---|---|---|
| `WORKFORCE_DB_PATH` | `:memory:` | SQLite database. A new file is created and seeded on first start; an existing one is reused as-is |
| `WORKFORCE_SEED` | `42` | Random seed for the synthetic dataset |
| `WORKFORCE_DATA_START` | `2023-01-01` | First date of generated data and of the period slider |
| `WORKFORCE_DATA_END` | `2025-12-31` | Last date of generated data; the default view is this date's calendar year |
| `WORKFORCE_LOG_LEVEL` | `INFO` | Log level for the `workforce` package |
| `ALLOWED_WEBSOCKET_ORIGIN` | `localhost:5006` | Docker only: origin passed to `panel serve --allow-websocket-origin` |

The seed and date range only apply when a database is created. Delete the file (or the Docker volume) to regenerate the data. The Docker image sets `WORKFORCE_DB_PATH=/app/data/workforce.db`.

## Project structure

```text
.
├── app.py                      # entry point for `panel serve app.py`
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
├── sql/sqlserver_schema.sql    # equivalent SQL Server schema (reference only)
├── scripts/capture_preview.py  # regenerates docs/dashboard.png with Playwright
├── docs/dashboard.png          # README screenshot
├── Dockerfile                  # multi-stage, non-root image with health check
├── docker-compose.yml          # local container with a persistent data volume
├── Makefile                    # common development tasks
└── pyproject.toml              # packaging and tool configuration
```

## Testing and quality

```bash
make check        # Ruff lint + format check, mypy, pytest with coverage
make smoke        # build the dashboard and export a workbook (no coverage gate)
```

Raw equivalents (useful on Windows without `make`):

```bash
ruff check . && ruff format --check .
mypy
pytest                      # fails below 85% coverage of the non-UI package
pytest -m smoke --no-cov
```

Run `pre-commit install` (included in `make install`) to apply the same checks on every commit.

**What is covered** (74 tests, 100% coverage of the non-UI package):

- Date boundaries, period reconciliation and previous-period comparison
- Cohort censoring and eligible retention denominators
- Segment totals, stage timing and scenario validation
- Repository filters, including an SQL-injection attempt, and file-backed databases
- Settings parsing and the Excel workbook export
- Dashboard smoke tests that build every tab end to end

**What CI runs** on every pull request and push to `main`:

- **Lint:** Ruff lint and format check
- **Type check:** mypy on `src/`
- **Tests:** pytest with coverage on Python 3.11 and 3.12
- **Dashboard smoke test:** builds the dashboard, exports a workbook and imports `app.py`
- **Docker image:** builds the image, waits for `/liveness` and renders `/app`

## Design decisions

- **Censoring over projection.** Funnel stages, hires and retention horizons count only events observed by the selected end date. Recent cohorts look incomplete rather than optimistically extrapolated.
- **Eligible denominators for retention.** An employee enters a horizon's denominator only once that horizon has passed, so young cohorts cannot inflate retention.
- **Pure metric functions.** Metrics take DataFrames and dates and return DataFrames or small dataclasses. The dashboard and the Excel export reuse exactly the same code.
- **Parameterized SQL only.** Filter values are always bound parameters, and table names come from a fixed allow-list.
- **SQLite for the demo.** Zero setup, and a file path makes the data persistent. The schema maps directly to the SQL Server version in `sql/`.

## Limitations

- All data is synthetic; employees and applications are not linked at the person level, so figures are illustrative only.
- Attrition is not annualised, and the scenario planner is simple arithmetic, not a forecast.
- `sql/sqlserver_schema.sql` is a reference schema; the app only connects to SQLite.
- There is no authentication; do not expose the container publicly as-is.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for release notes.
