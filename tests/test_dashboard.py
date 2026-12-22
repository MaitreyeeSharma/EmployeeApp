"""Smoke tests: build the Panel dashboard and export the workbook without a browser."""

import pandas as pd
import pytest

from workforce.config import Settings
from workforce.dashboard import WorkforceDashboard, build_dashboard, create_app
from workforce.dashboard.app import APP_TITLE
from workforce.dashboard.components import format_value
from workforce.reporting import WORKBOOK_SHEETS

pytestmark = pytest.mark.smoke


@pytest.fixture
def dashboard(settings: Settings) -> WorkforceDashboard:
    return build_dashboard(settings)


def test_render_builds_every_tab(dashboard: WorkforceDashboard) -> None:
    tabs = dashboard.render()

    assert len(tabs) == 4


def test_render_with_filters_and_geography_segments(dashboard: WorkforceDashboard) -> None:
    dashboard.departments.value = ["Technology"]
    dashboard.geographies.value = ["India", "Europe"]
    dashboard.segment_by.value = "Geography"

    scope = dashboard.scope()

    assert scope.departments == ("Technology",)
    assert scope.segment_by == "geography"
    assert len(dashboard.render()) == 4


def test_export_report_is_a_complete_workbook(dashboard: WorkforceDashboard) -> None:
    buffer = dashboard.export_report()

    assert buffer.getbuffer().nbytes > 0
    assert pd.ExcelFile(buffer, engine="openpyxl").sheet_names == list(WORKBOOK_SHEETS)


def test_create_app_returns_template(settings: Settings) -> None:
    template = create_app(settings)

    assert template.title == APP_TITLE


@pytest.mark.parametrize(
    ("value", "suffix", "expected"),
    [
        (None, "%", "N/A"),
        (float("nan"), "%", "N/A"),
        (12.345, "%", "12.3%"),
        (1234.5, "d", "1,234.5d"),
    ],
)
def test_format_value(value: float | None, suffix: str, expected: str) -> None:
    assert format_value(value, suffix) == expected
