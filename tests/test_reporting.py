import pandas as pd
import pytest

from workforce.analytics import PLANNING_HORIZON_MONTHS
from workforce.metrics import workforce_metrics
from workforce.reporting import (
    WORKBOOK_SHEETS,
    ReportScope,
    build_report_tables,
    export_workbook,
)


@pytest.fixture
def scope() -> ReportScope:
    return ReportScope(start=pd.Timestamp("2025-01-01"), end=pd.Timestamp("2025-12-31"))


def test_report_tables_follow_sheet_order(
    demo_employees: pd.DataFrame,
    demo_applications: pd.DataFrame,
    scope: ReportScope,
) -> None:
    tables = build_report_tables(demo_employees, demo_applications, scope)

    assert tuple(tables) == WORKBOOK_SHEETS
    assert all(isinstance(table, pd.DataFrame) for table in tables.values())
    assert len(tables["Trend"]) == 12
    assert len(tables["Scenario"]) == PLANNING_HORIZON_MONTHS


def test_summary_matches_metrics(
    demo_employees: pd.DataFrame,
    demo_applications: pd.DataFrame,
    scope: ReportScope,
) -> None:
    summary = build_report_tables(demo_employees, demo_applications, scope)["Summary"]
    expected = workforce_metrics(demo_employees, scope.start, scope.end)

    assert len(summary) == 1
    row = summary.iloc[0]
    assert row["closing"] == expected.closing
    assert row["hires"] == expected.hires
    assert {"applications", "offer_acceptance_pct", "start", "end"} <= set(summary.columns)


def test_export_workbook_sheet_names(
    demo_employees: pd.DataFrame,
    demo_applications: pd.DataFrame,
    scope: ReportScope,
) -> None:
    buffer = export_workbook(demo_employees, demo_applications, scope)

    assert buffer.tell() == 0
    assert pd.ExcelFile(buffer, engine="openpyxl").sheet_names == list(WORKBOOK_SHEETS)


def test_export_workbook_round_trips_segments(
    demo_employees: pd.DataFrame,
    demo_applications: pd.DataFrame,
) -> None:
    scope = ReportScope(
        start=pd.Timestamp("2025-01-01"),
        end=pd.Timestamp("2025-12-31"),
        segment_by="geography",
    )
    buffer = export_workbook(demo_employees, demo_applications, scope)
    segments = pd.read_excel(buffer, sheet_name="Segments", engine="openpyxl")

    assert segments["Segment"].tolist() == ["Europe", "India", "North America"]


def test_scope_rejects_inverted_period() -> None:
    with pytest.raises(ValueError, match="on or before"):
        ReportScope(start=pd.Timestamp("2025-02-01"), end=pd.Timestamp("2025-01-01"))


def test_scope_rejects_unknown_segment() -> None:
    with pytest.raises(ValueError, match="Unknown segment dimension"):
        ReportScope(
            start=pd.Timestamp("2025-01-01"),
            end=pd.Timestamp("2025-12-31"),
            segment_by="team",
        )
