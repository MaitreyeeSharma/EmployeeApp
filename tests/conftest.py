"""Shared fixtures: a seeded demo warehouse and small hand-built frames with known answers."""

import sqlite3
from collections.abc import Iterator

import pandas as pd
import pytest

from workforce.config import Settings
from workforce.warehouse import WorkforceRepository, create_demo_database


@pytest.fixture(scope="session")
def repository() -> Iterator[WorkforceRepository]:
    """Read-only repository over the default seeded demo dataset."""
    connection = sqlite3.connect(":memory:")
    create_demo_database(connection)
    repo = WorkforceRepository(connection)
    yield repo
    repo.close()


@pytest.fixture(scope="session")
def demo_employees(repository: WorkforceRepository) -> pd.DataFrame:
    return repository.employees()


@pytest.fixture(scope="session")
def demo_applications(repository: WorkforceRepository) -> pd.DataFrame:
    return repository.applications()


@pytest.fixture
def employees() -> pd.DataFrame:
    """Three employees; the third exits on 2024-01-10."""
    return pd.DataFrame(
        {
            "hired_on": pd.to_datetime(["2023-01-01", "2024-01-05", "2023-05-01"]),
            "exited_on": pd.to_datetime([None, None, "2024-01-10"]),
        }
    )


@pytest.fixture
def applications() -> pd.DataFrame:
    """Two January 2024 applications; only the first is hired, on 2024-02-01."""
    stages = {
        "applied_on": ["2024-01-01", "2024-01-02"],
        "screened_on": ["2024-01-02", "2024-01-03"],
        "interviewed_on": ["2024-01-04", None],
        "offered_on": ["2024-01-05", None],
        "accepted_on": ["2024-01-06", None],
        "hired_on": ["2024-02-01", None],
    }
    return pd.DataFrame({column: pd.to_datetime(values) for column, values in stages.items()})


@pytest.fixture
def settings() -> Settings:
    return Settings()
