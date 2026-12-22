import logging
from collections.abc import Iterator
from datetime import date

import pytest

from workforce.config import (
    DEFAULT_DATA_END,
    DEFAULT_DATA_START,
    DEFAULT_SEED,
    IN_MEMORY_DB,
    PACKAGE_LOGGER,
    Settings,
    configure_logging,
)


def test_defaults_when_environment_is_empty() -> None:
    settings = Settings.from_env({})

    assert settings == Settings()
    assert settings.db_path == IN_MEMORY_DB
    assert settings.seed == DEFAULT_SEED
    assert (settings.data_start, settings.data_end) == (DEFAULT_DATA_START, DEFAULT_DATA_END)


def test_environment_overrides() -> None:
    settings = Settings.from_env(
        {
            "WORKFORCE_DB_PATH": "/data/workforce.db",
            "WORKFORCE_SEED": "7",
            "WORKFORCE_DATA_START": "2024-01-01",
            "WORKFORCE_DATA_END": "2024-06-30",
            "WORKFORCE_LOG_LEVEL": "debug",
        }
    )

    assert settings.db_path == "/data/workforce.db"
    assert settings.seed == 7
    assert settings.data_start == date(2024, 1, 1)
    assert settings.data_end == date(2024, 6, 30)
    assert settings.log_level == "DEBUG"


def test_reads_process_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WORKFORCE_SEED", "11")

    assert Settings.from_env().seed == 11


@pytest.mark.parametrize(
    ("variable", "value", "message"),
    [
        ("WORKFORCE_SEED", "forty-two", "must be an integer"),
        ("WORKFORCE_DATA_START", "01/01/2024", "must be an ISO date"),
        ("WORKFORCE_DATA_END", "2022-12-31", "data_start must be before data_end"),
        ("WORKFORCE_LOG_LEVEL", "LOUD", "Unknown log level"),
    ],
)
def test_invalid_environment_is_rejected(variable: str, value: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        Settings.from_env({variable: value})


@pytest.mark.parametrize(
    ("data_start", "data_end", "expected"),
    [
        (date(2023, 1, 1), date(2025, 12, 31), date(2025, 1, 1)),
        (date(2025, 3, 1), date(2025, 12, 31), date(2025, 3, 1)),
    ],
)
def test_report_start_is_final_year_of_data(
    data_start: date,
    data_end: date,
    expected: date,
) -> None:
    assert Settings(data_start=data_start, data_end=data_end).report_start == expected


@pytest.fixture
def package_logger() -> Iterator[logging.Logger]:
    logger = logging.getLogger(PACKAGE_LOGGER)
    original_level = logger.level
    yield logger
    logger.setLevel(original_level)


def test_configure_logging_sets_package_level(package_logger: logging.Logger) -> None:
    configure_logging("debug")

    assert package_logger.level == logging.DEBUG
