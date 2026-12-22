import sqlite3
from contextlib import closing
from itertools import pairwise
from pathlib import Path

import pandas as pd
import pytest

from workforce.config import Settings
from workforce.metrics import STAGE_COLUMNS
from workforce.warehouse import (
    APPLICATION_COUNT,
    DEPARTMENTS,
    EMPLOYEE_COUNT,
    GEOGRAPHIES,
    WorkforceRepository,
    connect,
    create_demo_database,
)


def test_demo_repository_row_counts(repository: WorkforceRepository) -> None:
    assert len(repository.employees()) == EMPLOYEE_COUNT == 600
    assert len(repository.applications()) == APPLICATION_COUNT == 1500


def test_teams_are_every_department_geography_pair(repository: WorkforceRepository) -> None:
    teams = repository.teams()

    assert len(teams) == len(DEPARTMENTS) * len(GEOGRAPHIES)
    assert not teams.duplicated(["department", "geography"]).any()


@pytest.mark.parametrize(
    ("departments", "geographies"),
    [
        (["Technology"], []),
        ([], ["India"]),
        (["Research", "Corporate"], []),
        (["Operations"], ["Europe", "North America"]),
    ],
)
def test_filters_restrict_rows(
    repository: WorkforceRepository,
    departments: list[str],
    geographies: list[str],
) -> None:
    everyone = repository.employees()
    filtered = repository.employees(departments, geographies)

    assert 0 < len(filtered) < len(everyone)
    if departments:
        assert set(filtered["department"]) == set(departments)
    if geographies:
        assert set(filtered["geography"]) == set(geographies)


def test_application_filters(repository: WorkforceRepository) -> None:
    filtered = repository.applications(["Technology"], ["India"])

    assert not filtered.empty
    assert set(filtered["department"]) == {"Technology"}
    assert set(filtered["geography"]) == {"India"}


def test_filter_values_are_parameterized(repository: WorkforceRepository) -> None:
    assert repository.employees(["' OR 1=1 --"]).empty
    assert repository.applications(geographies=["x'); DROP TABLE dim_team; --"]).empty
    assert len(repository.teams()) == len(DEPARTMENTS) * len(GEOGRAPHIES)


def test_unknown_fact_table_is_rejected(repository: WorkforceRepository) -> None:
    with pytest.raises(ValueError, match="Unknown fact table"):
        repository._query("dim_team", (), ())


def test_date_columns_are_parsed(
    demo_employees: pd.DataFrame,
    demo_applications: pd.DataFrame,
) -> None:
    for column in ("hired_on", "exited_on"):
        assert pd.api.types.is_datetime64_any_dtype(demo_employees[column])
    for column in STAGE_COLUMNS:
        assert pd.api.types.is_datetime64_any_dtype(demo_applications[column])


def test_generated_data_is_internally_consistent(
    demo_employees: pd.DataFrame,
    demo_applications: pd.DataFrame,
) -> None:
    exited = demo_employees.dropna(subset=["exited_on"])
    assert (exited["exited_on"] >= exited["hired_on"]).all()

    for earlier, later in pairwise(STAGE_COLUMNS):
        reached = demo_applications.dropna(subset=[later])
        assert reached[earlier].notna().all()
        assert (reached[later] >= reached[earlier]).all()


def test_same_seed_produces_identical_data() -> None:
    frames = []
    for _ in range(2):
        with closing(sqlite3.connect(":memory:")) as connection:
            create_demo_database(connection, seed=7)
            frames.append(WorkforceRepository(connection).employees())

    pd.testing.assert_frame_equal(frames[0], frames[1])


def test_different_seeds_produce_different_data(demo_employees: pd.DataFrame) -> None:
    with closing(sqlite3.connect(":memory:")) as connection:
        create_demo_database(connection, seed=7)
        other = WorkforceRepository(connection).employees()

    assert not other["hired_on"].equals(demo_employees["hired_on"])


def test_file_backed_database_is_seeded_once(tmp_path: Path) -> None:
    db_path = tmp_path / "nested" / "warehouse.db"

    first = connect(db_path)
    first.execute("DELETE FROM fact_employment WHERE employee_id = 1")
    first.commit()
    first.close()
    assert db_path.exists()

    reopened = WorkforceRepository(connect(db_path))
    try:
        assert len(reopened.employees()) == EMPLOYEE_COUNT - 1
    finally:
        reopened.close()


def test_repository_from_settings(tmp_path: Path) -> None:
    settings = Settings(db_path=str(tmp_path / "warehouse.db"), seed=3)
    repository = WorkforceRepository.from_settings(settings)
    try:
        assert len(repository.applications()) == APPLICATION_COUNT
    finally:
        repository.close()
