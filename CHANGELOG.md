# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-22

### Added

- `pyproject.toml` packaging with a `src/` layout, `dev` and `capture` extras, and a
  `workforce-dashboard` console script.
- Environment-driven settings (`WORKFORCE_DB_PATH`, `WORKFORCE_SEED`, `WORKFORCE_DATA_START`,
  `WORKFORCE_DATA_END`, `WORKFORCE_LOG_LEVEL`) and package logging.
- File-backed SQLite warehouse, created and seeded on first use, alongside the in-memory demo.
- `workforce.reporting` module with a validated `ReportScope` and the Excel workbook export.
- Pytest suite with shared fixtures, parametrized edge cases and an 85% coverage gate; new tests
  for repository filters, the workbook export, scenario validation, segments and settings.
- Dashboard smoke tests marked `smoke`.
- Multi-stage Dockerfile (non-root, health check), `docker-compose.yml` and `.dockerignore`.
- Ruff, mypy and pre-commit configuration, `Makefile`, `.editorconfig` and `.gitattributes`.
- CI jobs for linting, type checking, a Python 3.11/3.12 test matrix, the dashboard smoke test and
  the Docker image.
- `CHANGELOG.md`.

### Changed

- Split the single-file dashboard into `workforce.dashboard` (`theme`, `components`, `views`,
  `app`); the root `app.py` is now a thin entry point for `panel serve`.
- Reformatted and fully type-annotated the metric, analytics and warehouse modules, with named
  constants in place of literals. Metric definitions and the generated dataset are unchanged.
- Consolidated the two screenshot scripts into `scripts/capture_preview.py`.
- Rewrote the README.

### Fixed

- Consistent en dash and middle-dot separators in dashboard headings and notes; all text files
  are now pinned to UTF-8 with LF line endings via `.editorconfig` and `.gitattributes`.

### Removed

- `requirements.txt` (dependencies are declared in `pyproject.toml`).
- `scripts/capture_dashboard.py` (duplicate of `capture_preview.py`).

[1.0.0]: https://github.com/MaitreyeeSharma/EmployeeApp/releases/tag/v1.0.0
