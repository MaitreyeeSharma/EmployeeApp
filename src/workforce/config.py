"""Runtime settings, read from ``WORKFORCE_*`` environment variables."""

import logging
import os
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from typing import Final, Self

IN_MEMORY_DB: Final = ":memory:"
DEFAULT_SEED: Final = 42
DEFAULT_DATA_START: Final = date(2023, 1, 1)
DEFAULT_DATA_END: Final = date(2025, 12, 31)
DEFAULT_LOG_LEVEL: Final = "INFO"
PACKAGE_LOGGER: Final = "workforce"
LOG_FORMAT: Final = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def _parse_int(env: Mapping[str, str], name: str, default: int) -> int:
    raw = env.get(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw!r}.") from exc


def _parse_date(env: Mapping[str, str], name: str, default: date) -> date:
    raw = env.get(name)
    if raw is None:
        return default
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an ISO date (YYYY-MM-DD), got {raw!r}.") from exc


@dataclass(frozen=True)
class Settings:
    """Application settings.

    ``db_path`` is either ``:memory:`` or a SQLite file; a new file is created and seeded with
    the synthetic dataset on first use. ``seed`` and the data range only affect that seeding.
    """

    db_path: str = IN_MEMORY_DB
    seed: int = DEFAULT_SEED
    data_start: date = DEFAULT_DATA_START
    data_end: date = DEFAULT_DATA_END
    log_level: str = DEFAULT_LOG_LEVEL

    def __post_init__(self) -> None:
        if self.data_start >= self.data_end:
            raise ValueError("data_start must be before data_end.")
        if self.log_level.upper() not in logging.getLevelNamesMapping():
            raise ValueError(f"Unknown log level: {self.log_level!r}.")

    @property
    def report_start(self) -> date:
        """Start of the default reporting window: the final calendar year of data."""
        return max(self.data_start, date(self.data_end.year, 1, 1))

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> Self:
        """Build settings from environment variables, falling back to the defaults."""
        env = os.environ if environ is None else environ
        return cls(
            db_path=env.get("WORKFORCE_DB_PATH", IN_MEMORY_DB),
            seed=_parse_int(env, "WORKFORCE_SEED", DEFAULT_SEED),
            data_start=_parse_date(env, "WORKFORCE_DATA_START", DEFAULT_DATA_START),
            data_end=_parse_date(env, "WORKFORCE_DATA_END", DEFAULT_DATA_END),
            log_level=env.get("WORKFORCE_LOG_LEVEL", DEFAULT_LOG_LEVEL).upper(),
        )


def configure_logging(level: str = DEFAULT_LOG_LEVEL) -> None:
    """Send package logs to stderr at ``level`` without overriding an existing root setup."""
    logging.basicConfig(format=LOG_FORMAT)
    logging.getLogger(PACKAGE_LOGGER).setLevel(level.upper())
