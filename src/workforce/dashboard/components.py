"""Reusable Panel building blocks: KPI cards, chart and table wrappers, section headings."""

from collections.abc import Iterable
from html import escape
from typing import Final, NamedTuple

import pandas as pd
import panel as pn
import plotly.graph_objects as go

from workforce.dashboard.theme import (
    CARD_STYLE,
    CHART_HEIGHT,
    KPI_LABEL_STYLE,
    KPI_NOTE_STYLE,
    KPI_VALUE_STYLE,
    PANEL_STYLES,
    style_figure,
)

NOT_AVAILABLE: Final = "N/A"
TABLE_DECIMALS: Final = 2
TABLE_PAGE_SIZE: Final = 8
HEADING_MARGIN: Final = (5, 8, 0, 8)


class Kpi(NamedTuple):
    """A headline figure rendered as a card."""

    label: str
    value: str
    note: str


def format_value(value: float | None, suffix: str = "") -> str:
    """One decimal place with thousands separators; ``N/A`` for undefined metrics."""
    if value is None or pd.isna(value):
        return NOT_AVAILABLE
    return f"{value:,.1f}{suffix}"


def kpi_card(kpi: Kpi) -> pn.pane.HTML:
    parts = [
        f'<div style="{CARD_STYLE}">',
        f'<div style="{KPI_LABEL_STYLE}">{escape(kpi.label)}</div>',
        f'<div style="{KPI_VALUE_STYLE}">{escape(kpi.value)}</div>',
        f'<div style="{KPI_NOTE_STYLE}">{escape(kpi.note)}</div>',
        "</div>",
    ]
    return pn.pane.HTML("".join(parts), sizing_mode="stretch_width")


def kpi_row(kpis: Iterable[Kpi]) -> pn.Row:
    return pn.Row(*(kpi_card(kpi) for kpi in kpis))


def chart(figure: go.Figure, height: int = CHART_HEIGHT) -> pn.pane.Plotly:
    """Style a Plotly figure and wrap it in a responsive pane without the mode bar."""
    style_figure(figure, height)
    return pn.pane.Plotly(
        figure,
        height=height,
        config={"displayModeBar": False},
        sizing_mode="stretch_width",
    )


def data_table(frame: pd.DataFrame) -> pn.widgets.Tabulator:
    """Read-only, paginated table with values rounded for display."""
    return pn.widgets.Tabulator(
        frame.round(TABLE_DECIMALS),
        disabled=True,
        show_index=False,
        pagination="local",
        page_size=TABLE_PAGE_SIZE,
        layout="fit_data_stretch",
    )


def section_heading(title: str, subtitle: str) -> pn.pane.Markdown:
    return pn.pane.Markdown(f"## {title}\n{subtitle}", margin=HEADING_MARGIN)


def card(*items: object) -> pn.Column:
    """Group components on a bordered white surface."""
    return pn.Column(*items, styles=dict(PANEL_STYLES))
