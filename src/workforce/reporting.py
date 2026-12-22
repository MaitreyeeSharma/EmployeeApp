"""Report scope and the multi-sheet Excel export."""

import logging
from dataclasses import asdict, dataclass
from io import BytesIO
from typing import Final

import pandas as pd

from workforce.analytics import (
    SEGMENT_DIMENSIONS,
    SegmentDimension,
    plan_headcount,
    retention_cohorts,
    segments,
    stage_durations,
)
from workforce.metrics import monthly_workforce, recruitment_metrics, workforce_metrics

logger = logging.getLogger(__name__)

DEFAULT_SCENARIO_HIRES: Final = 12
DEFAULT_SCENARIO_EXIT_PCT: Final = 1.5
WORKBOOK_SHEETS: Final = (
    "Summary",
    "Trend",
    "Funnel",
    "Segments",
    "Retention",
    "Cycle times",
    "Scenario",
)


@dataclass(frozen=True)
class ReportScope:
    """Everything that determines a report: period, filters, segmentation and scenario."""

    start: pd.Timestamp
    end: pd.Timestamp
    departments: tuple[str, ...] = ()
    geographies: tuple[str, ...] = ()
    segment_by: SegmentDimension = "department"
    scenario_hires: int = DEFAULT_SCENARIO_HIRES
    scenario_exit_pct: float = DEFAULT_SCENARIO_EXIT_PCT

    def __post_init__(self) -> None:
        if self.start > self.end:
            raise ValueError("Report start must be on or before the end date.")
        if self.segment_by not in SEGMENT_DIMENSIONS:
            raise ValueError(f"Unknown segment dimension: {self.segment_by!r}.")


def build_report_tables(
    employees: pd.DataFrame,
    applications: pd.DataFrame,
    scope: ReportScope,
) -> dict[str, pd.DataFrame]:
    """Compute every workbook sheet for ``scope``, keyed by sheet name in display order.

    ``employees`` and ``applications`` are expected to be already filtered to the scope's
    departments and geographies (see ``WorkforceRepository``).
    """
    start, end = scope.start, scope.end
    current = workforce_metrics(employees, start, end)
    funnel, recruiting = recruitment_metrics(applications, start, end)
    summary = pd.DataFrame([{**asdict(current), **recruiting, "start": start, "end": end}])
    scenario = plan_headcount(current.closing, scope.scenario_hires, scope.scenario_exit_pct)
    return {
        "Summary": summary,
        "Trend": monthly_workforce(employees, start, end),
        "Funnel": funnel,
        "Segments": segments(employees, applications, start, end, scope.segment_by),
        "Retention": retention_cohorts(employees, end),
        "Cycle times": stage_durations(applications, start, end),
        "Scenario": scenario,
    }


def export_workbook(
    employees: pd.DataFrame,
    applications: pd.DataFrame,
    scope: ReportScope,
) -> BytesIO:
    """Write the report tables to an in-memory ``.xlsx`` file, rewound and ready to stream."""
    tables = build_report_tables(employees, applications, scope)
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        for sheet_name, table in tables.items():
            table.to_excel(writer, sheet_name=sheet_name, index=False)
    buffer.seek(0)
    logger.info(
        "Exported %d sheets for %s to %s",
        len(tables),
        scope.start.date(),
        scope.end.date(),
    )
    return buffer
