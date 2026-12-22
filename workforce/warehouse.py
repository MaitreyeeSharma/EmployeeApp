"""Deterministic fictional HR warehouse and a parameterized query layer."""
from datetime import date, timedelta
from pathlib import Path
import random
import sqlite3

import pandas as pd

SCHEMA = """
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


def create_demo_database(connection: sqlite3.Connection, seed: int = 42):
    """Create a repeatable synthetic dataset; never read real employee records."""
    rng = random.Random(seed)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA)
    teams = [(i, d, g) for i, (d, g) in enumerate(
        ((d, g) for d in ["Technology", "Operations", "Research", "Corporate"]
         for g in ["India", "Europe", "North America"]), 1)]
    connection.executemany("INSERT INTO dim_team VALUES (?, ?, ?)", teams)
    start = date(2023, 1, 1)
    end = date(2025, 12, 31)
    for i in range(1, 601):
        hire = start + timedelta(days=rng.randrange(850))
        exit_date = hire + timedelta(days=rng.randrange(90, 750)) if rng.random() < 0.23 else None
        if exit_date and exit_date > end:
            exit_date = None
        connection.execute("INSERT INTO fact_employment VALUES (?, ?, ?, ?)",
                           (i, rng.choice(teams)[0], hire.isoformat(), exit_date.isoformat() if exit_date else None))
    for i in range(1, 1501):
        applied = start + timedelta(days=rng.randrange((end-start).days + 1))
        dates = [applied]
        for probability, low, high in [(0.73, 2, 9), (0.62, 4, 16), (0.45, 3, 18), (0.79, 1, 10), (0.91, 7, 35)]:
            previous = dates[-1]
            event = previous + timedelta(days=rng.randint(low, high)) if previous and rng.random() < probability else None
            dates.append(event if event and event <= end else None)
        connection.execute("INSERT INTO fact_application VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                           (i, rng.choice(teams)[0], *[d.isoformat() if d else None for d in dates]))
    connection.commit()


class WorkforceRepository:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def teams(self) -> pd.DataFrame:
        return pd.read_sql_query("SELECT * FROM dim_team ORDER BY department, geography", self.connection)

    def _query(self, table: str, departments=(), geographies=()) -> pd.DataFrame:
        if table not in {"fact_employment", "fact_application"}:
            raise ValueError("Unknown fact table.")
        params = []
        conditions = []
        for column, values in [("department", departments), ("geography", geographies)]:
            if values:
                conditions.append(f"t.{column} IN ({','.join('?' for _ in values)})")
                params.extend(values)
        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        query = f"SELECT f.*, t.department, t.geography FROM {table} f JOIN dim_team t ON t.team_id=f.team_id" + where
        frame = pd.read_sql_query(query, self.connection, params=params)
        for column in frame.columns:
            if column.endswith("_on"):
                frame[column] = pd.to_datetime(frame[column])
        return frame

    def employees(self, departments=(), geographies=()):
        return self._query("fact_employment", departments, geographies)

    def applications(self, departments=(), geographies=()):
        return self._query("fact_application", departments, geographies)
