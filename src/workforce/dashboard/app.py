"""Per-session dashboard: filter widgets, reactive tabs, workbook export and page template."""

import logging
from functools import cache
from io import BytesIO
from typing import Final

import pandas as pd
import panel as pn

from workforce.config import Settings, configure_logging
from workforce.dashboard.theme import HEADER_BACKGROUND, PRIMARY
from workforce.dashboard.views import build_tabs
from workforce.reporting import (
    DEFAULT_SCENARIO_EXIT_PCT,
    DEFAULT_SCENARIO_HIRES,
    ReportScope,
    export_workbook,
)
from workforce.warehouse import WorkforceRepository

logger = logging.getLogger(__name__)

APP_TITLE: Final = "Workforce Intelligence"
EXPORT_FILENAME: Final = "workforce_intelligence.xlsx"
PANEL_EXTENSIONS: Final = ("plotly", "tabulator")
SEGMENT_OPTIONS: Final = ["Department", "Geography"]
MAX_SCENARIO_HIRES: Final = 50
MAX_SCENARIO_EXIT_PCT: Final = 8.0
SCENARIO_EXIT_PCT_STEP: Final = 0.25
DEMO_DATA_NOTICE: Final = "Demo data · No real employees or applicants."


@cache
def get_repository(settings: Settings) -> WorkforceRepository:
    """One warehouse connection per process, shared by all browser sessions."""
    logger.info("Opening warehouse (db_path=%s)", settings.db_path)
    return WorkforceRepository.from_settings(settings)


def _sorted_unique(frame: pd.DataFrame, column: str) -> list[str]:
    return frame[column].drop_duplicates().sort_values().tolist()


class WorkforceDashboard:
    """Widgets, reactive views and export for a single browser session."""

    def __init__(self, repository: WorkforceRepository, settings: Settings) -> None:
        self._repository = repository
        teams = repository.teams()
        self.period = pn.widgets.DateRangeSlider(
            name="Reporting period",
            start=settings.data_start,
            end=settings.data_end,
            value=(settings.report_start, settings.data_end),
        )
        self.departments = pn.widgets.MultiChoice(
            name="Department",
            options=_sorted_unique(teams, "department"),
        )
        self.geographies = pn.widgets.MultiChoice(
            name="Geography",
            options=_sorted_unique(teams, "geography"),
        )
        self.segment_by = pn.widgets.RadioButtonGroup(
            name="Segment by",
            options=list(SEGMENT_OPTIONS),
            value=SEGMENT_OPTIONS[0],
            button_type="primary",
        )
        self.scenario_hires = pn.widgets.IntSlider(
            name="Monthly hires (scenario)",
            start=0,
            end=MAX_SCENARIO_HIRES,
            value=DEFAULT_SCENARIO_HIRES,
        )
        self.scenario_exit_pct = pn.widgets.FloatSlider(
            name="Monthly exit rate (%)",
            start=0,
            end=MAX_SCENARIO_EXIT_PCT,
            step=SCENARIO_EXIT_PCT_STEP,
            value=DEFAULT_SCENARIO_EXIT_PCT,
        )

    def scope(self) -> ReportScope:
        """Current widget state as an immutable report scope."""
        start, end = (pd.Timestamp(value).normalize() for value in self.period.value)
        return ReportScope(
            start=start,
            end=end,
            departments=tuple(self.departments.value),
            geographies=tuple(self.geographies.value),
            segment_by=self.segment_by.value.lower(),
            scenario_hires=self.scenario_hires.value,
            scenario_exit_pct=self.scenario_exit_pct.value,
        )

    def _load(self, scope: ReportScope) -> tuple[pd.DataFrame, pd.DataFrame]:
        employees = self._repository.employees(scope.departments, scope.geographies)
        applications = self._repository.applications(scope.departments, scope.geographies)
        return employees, applications

    def render(self, *_widget_values: object) -> pn.Tabs:
        """Rebuild every tab from the current widget state.

        Bound to all input widgets; the positional values Panel passes in are ignored because
        ``scope()`` reads the widgets directly.
        """
        scope = self.scope()
        employees, applications = self._load(scope)
        controls = pn.Row(self.scenario_hires, self.scenario_exit_pct)
        return build_tabs(employees, applications, scope, scenario_controls=controls)

    def export_report(self) -> BytesIO:
        scope = self.scope()
        employees, applications = self._load(scope)
        return export_workbook(employees, applications, scope)

    def template(self) -> pn.template.FastListTemplate:
        inputs = (
            self.period,
            self.departments,
            self.geographies,
            self.segment_by,
            self.scenario_hires,
            self.scenario_exit_pct,
        )
        download = pn.widgets.FileDownload(
            callback=self.export_report,
            filename=EXPORT_FILENAME,
            label="Export workbook",
            button_type="primary",
        )
        sidebar = [
            pn.pane.Markdown("### Reporting scope"),
            self.period,
            self.departments,
            self.geographies,
            self.segment_by,
            download,
            pn.pane.Markdown(DEMO_DATA_NOTICE),
        ]
        return pn.template.FastListTemplate(
            title=APP_TITLE,
            header_background=HEADER_BACKGROUND,
            accent_base_color=PRIMARY,
            sidebar=sidebar,
            main=[pn.bind(self.render, *inputs)],
        )


def build_dashboard(settings: Settings | None = None) -> WorkforceDashboard:
    """Dashboard state for one session, backed by the shared repository."""
    if settings is None:
        settings = Settings.from_env()
    return WorkforceDashboard(get_repository(settings), settings)


def create_app(settings: Settings | None = None) -> pn.template.FastListTemplate:
    """Build the servable page. Panel calls this once per browser session."""
    if settings is None:
        settings = Settings.from_env()
    configure_logging(settings.log_level)
    pn.extension(*PANEL_EXTENSIONS, sizing_mode="stretch_width")
    return build_dashboard(settings).template()
