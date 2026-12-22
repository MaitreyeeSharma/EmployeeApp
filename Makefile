.DEFAULT_GOAL := help

PYTHON ?= python
IMAGE ?= workforce-analytics:latest

.PHONY: help install lint format typecheck test smoke check run docker-build docker-run clean

help: ## List available targets
	@grep -E '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  %-14s %s\n", $$1, $$2}'

install: ## Install the package in editable mode with dev tools and git hooks
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -e ".[dev]"
	pre-commit install

lint: ## Lint and check formatting
	ruff check .
	ruff format --check .

format: ## Apply lint fixes and format the code
	ruff check --fix .
	ruff format .

typecheck: ## Static type check of the package
	mypy

test: ## Run the test suite with coverage
	pytest

smoke: ## Build the dashboard and export the workbook (no coverage)
	pytest -m smoke --no-cov

check: lint typecheck test ## Everything CI runs, except the Docker build

run: ## Serve the dashboard locally with auto-reload
	panel serve app.py --show --autoreload

docker-build: ## Build the container image
	docker build -t $(IMAGE) .

docker-run: ## Build and start the dashboard with Docker Compose
	docker compose up --build

clean: ## Remove caches and build artifacts
	rm -rf build dist *.egg-info src/*.egg-info .pytest_cache .mypy_cache .ruff_cache .coverage coverage.xml htmlcov
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
