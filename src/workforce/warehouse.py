"""Deterministic synthetic HR warehouse (SQLite) and a parameterized query layer."""

import logging
import random
import sqlite3
from collections.abc import Sequence
from datetime import date, timedelta
from itertools import product
from pathlib import Path
from typing import Final, NamedTuple, Self

import pandas as pd

from workforce.config import (
    DEFAULT_DATA_END,
    DEFAULT_DATA_START,
    DEFAULT_SEED,
    IN_MEMORY_DB,
    Settings,
)

logger = logging.getLogger(__name__)

DEPARTMENTS: Final = ("Technology", "Operations", "Research", "Corporate")
GEOGRAPHIES: Final = ("India", "Europe", "North America")
EMPLOYEE_COUNT: Final = 600
APPLICATION_COUNT: Final = 1500
HIRE_WINDOW_DAYS: Final = 850
EXIT_PROBABILITY: Final = 0.23
MIN_TENURE_DAYS: Final = 90
MAX_TENURE_DAYS: Final = 750


class StageTransition(NamedTuple):
    """Chance of reaching the next recruiting stage, and the delay range in days."""

    probability: float
    min_days: int
    max_days: int


STAGE_TRANSITIONS: Final = (
    StageTransition(probability=0.73, min_days=2, max_days=9),  # applied -> screened
    StageTransition(probability=0.62, min_days=4, max_days=16),  # screened -> interviewed
    StageTransition(probability=0.45, min_days=3, max_days=18),  # interviewed -> offered
    StageTransition(probability=0.79, min_days=1, max_days=10),  # offered -> accepted
    StageTransition(probability=0.91, min_days=7, max_days=35),  # accepted -> hired
)

FACT_TABLES: Final = frozenset({"fact_employment", "fact_application"})
TEAMS_QUERY: Final = "SELECT * FROM dim_team ORDER BY department, geography"
SCHEMA_PROBE: Final = "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'dim_team'"
SCHEMA: Final = """
CREATE TABLE dim_team (
  team_id INTEGER PRIMARY KEY, department TEXT NOT NULL, geography TEXT NOT NULL,
  UNIQUE(department, geography)
);
CREATE TABLE fact_employment (
  employee_id INTEGER PRIMARY KEY, team_id INTEGER NOT NULL REFERENCES dim_team(team_id),
  hired_on DATE NOT NULL, exited_on DATE,
  CHECK(exited_on IS NULL OR exited_on >= hired_on)
);
CREATE TABLE fact_application (
  application_id INTEGER PRIMARY KEY, team_id INTEGER NOT NULL REFERENCES dim_team(team_id),
  applied_on DATE NOT NULL, screened_on DATE, interviewed_on DATE,
  offered_on DATE, accepted_on DATE, hired_on DATE
);
CREATE INDEX ix_employment_dates ON fact_employment(hired_on, exited_on);
CREATE INDEX ix_application_date ON fact_application(applied_on);
"""


def _iso(day: date | None) -> str | None:
    return day.isoformat() if day else None


def _draw_exit_date(rng: random.Random, hired_on: date, end: date) -> date | None:
    """Roughly a quarter of employees leave; exits after ``end`` are not yet observed."""
    if rng.random() >= EXIT_PROBABILITY:
        return None
    exited_on = hired_on + timedelta(days=rng.randrange(MIN_TENURE_DAYS, MAX_TENURE_DAYS))
    return exited_on if exited_on <= end else None


def _draw_stage_dates(rng: random.Random, applied_on: date, end: date) -> list[date | None]:
    """Walk the funnel; a candidate stops at the first stage not reached by ``end``."""
    dates: list[date | None] = [applied_on]
    for transition in STAGE_TRANSITIONS:
        previous = dates[-1]
        next_date: date | None = None
        if previous is not None and rng.random() < transition.probability:
            delay = rng.randint(transition.min_days, transition.max_days)
            next_date = previous + timedelta(days=delay)
        dates.append(next_date if next_date is not None and next_date <= end else None)
    return dates


def create_demo_database(
    connection: sqlite3.Connection,
    seed: int = DEFAULT_SEED,
    start: date = DEFAULT_DATA_START,
    end: date = DEFAULT_DATA_END,
) -> None:
    """Create the star schema and load a repeatable synthetic dataset.

    No real employee records are read; the same seed always produces the same rows.
    """
    rng = random.Random(seed)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA)

    teams = [(team_id, *key) for team_id, key in enumerate(product(DEPARTMENTS, GEOGRAPHIES), 1)]
    team_ids = [team[0] for team in teams]
    connection.executemany("INSERT INTO dim_team VALUES (?, ?, ?)", teams)

    hire_window_days = min(HIRE_WINDOW_DAYS, (end - start).days + 1)
    employee_rows: list[tuple[object, ...]] = []
    for employee_id in range(1, EMPLOYEE_COUNT + 1):
        hired_on = start + timedelta(days=rng.randrange(hire_window_days))
        exited_on = _draw_exit_date(rng, hired_on, end)
        team_id = rng.choice(team_ids)
        employee_rows.append((employee_id, team_id, hired_on.isoformat(), _iso(exited_on)))
    connection.executemany("INSERT INTO fact_employment VALUES (?, ?, ?, ?)", employee_rows)

    application_rows: list[tuple[object, ...]] = []
    for application_id in range(1, APPLICATION_COUNT + 1):
        applied_on = start + timedelta(days=rng.randrange((end - start).days + 1))
        stage_dates = [_iso(day) for day in _draw_stage_dates(rng, applied_on, end)]
        team_id = rng.choice(team_ids)
        application_rows.append((application_id, team_id, *stage_dates))
    connection.executemany(
        "INSERT INTO fact_application VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        application_rows,
    )
    connection.commit()
    logger.info(
        "Loaded %d employees and %d applications (seed=%d)",
        EMPLOYEE_COUNT,
        APPLICATION_COUNT,
        seed,
    )


def _has_schema(connection: sqlite3.Connection) -> bool:
    return connection.execute(SCHEMA_PROBE).fetchone() is not None


def connect(
    db_path: str | Path = IN_MEMORY_DB,
    *,
    seed: int = DEFAULT_SEED,
    start: date = DEFAULT_DATA_START,
    end: date = DEFAULT_DATA_END,
) -> sqlite3.Connection:
    """Open the warehouse, seeding the demo dataset if the database is new.

    The connection is shared across dashboard sessions, which only read from it, so it is
    opened with ``check_same_thread=False``.
    """
    location = str(db_path)
    if location != IN_MEMORY_DB:
        Path(location).parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(location, check_same_thread=False)
    if _has_schema(connection):
        logger.info("Using existing warehouse at %s", location)
    else:
        logger.info("Creating demo warehouse at %s", location)
        create_demo_database(connection, seed=seed, start=start, end=end)
    return connection


class WorkforceRepository:
    """Read access to the warehouse, optionally filtered by department and geography.

    Filter values are always bound as query parameters, never interpolated into SQL.
    """

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    @classmethod
    def from_settings(cls, settings: Settings) -> Self:
        connection = connect(
            settings.db_path,
            seed=settings.seed,
            start=settings.data_start,
            end=settings.data_end,
        )
        return cls(connection)

    def close(self) -> None:
        self.connection.close()

    def teams(self) -> pd.DataFrame:
        return pd.read_sql_query(TEAMS_QUERY, self.connection)

    def employees(
        self,
        departments: Sequence[str] = (),
        geographies: Sequence[str] = (),
    ) -> pd.DataFrame:
        return self._query("fact_employment", departments, geographies)

    def applications(
        self,
        departments: Sequence[str] = (),
        geographies: Sequence[str] = (),
    ) -> pd.DataFrame:
        return self._query("fact_application", departments, geographies)

    def _query(
        self,
        table: str,
        departments: Sequence[str],
        geographies: Sequence[str],
    ) -> pd.DataFrame:
        if table not in FACT_TABLES:
            raise ValueError(f"Unknown fact table: {table!r}.")
        conditions: list[str] = []
        params: list[str] = []
        for column, values in (("department", departments), ("geography", geographies)):
            if values:
                placeholders = ", ".join(["?"] * len(values))
                conditions.append(f"t.{column} IN ({placeholders})")
                params.extend(values)
        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        select = f"SELECT f.*, t.department, t.geography FROM {table} f"
        query = f"{select} JOIN dim_team t ON t.team_id = f.team_id{where}"

        frame = pd.read_sql_query(query, self.connection, params=tuple(params))
        for column in map(str, frame.columns):
            if column.endswith("_on"):
                frame[column] = pd.to_datetime(frame[column])
        return frame
