"""Colours, sizes and Plotly layout defaults shared by every dashboard view."""

from typing import Final

import plotly.graph_objects as go

PRIMARY: Final = "#147D82"
HEADER_BACKGROUND: Final = "#173847"
ATTRITION_COLOR: Final = "#BD5D6A"
PALETTE: Final = [PRIMARY, "#E6A23C", "#6476BC", ATTRITION_COLOR]

SURFACE: Final = "#ffffff"
BORDER: Final = "#dce5e9"
TEXT_STRONG: Final = "#183649"
TEXT_LABEL: Final = "#546576"
TEXT_MUTED: Final = "#627485"
CHART_TEXT: Final = "#244256"
FONT_FAMILY: Final = "Arial"
FONT_SIZE: Final = 12

CHART_HEIGHT: Final = 310
SCENARIO_CHART_HEIGHT: Final = 360
RECRUITMENT_CHART_HEIGHT: Final = 380
HEATMAP_HEIGHT: Final = 390
CHART_MARGIN: Final = {"l": 36, "r": 22, "t": 58, "b": 40}
LEGEND_OFFSET_Y: Final = -0.22

_CARD_CSS: Final = {
    "background": SURFACE,
    "border": f"1px solid {BORDER}",
    "border-radius": "12px",
    "padding": "16px 18px",
    "min-height": "112px",
}
CARD_STYLE: Final = ";".join(f"{name}:{value}" for name, value in _CARD_CSS.items())
KPI_LABEL_STYLE: Final = f"color:{TEXT_LABEL};font-size:13px;font-weight:600"
KPI_VALUE_STYLE: Final = f"font-size:30px;font-weight:700;color:{TEXT_STRONG};margin:8px 0"
KPI_NOTE_STYLE: Final = f"font-size:12px;color:{TEXT_MUTED}"
PANEL_STYLES: Final = {
    "background": SURFACE,
    "border": f"1px solid {BORDER}",
    "border-radius": "12px",
    "padding": "10px",
}


def style_figure(figure: go.Figure, height: int = CHART_HEIGHT) -> go.Figure:
    """Apply the dashboard's Plotly look in place and return the figure."""
    figure.update_layout(
        template="plotly_white",
        font={"family": FONT_FAMILY, "color": CHART_TEXT, "size": FONT_SIZE},
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        margin=CHART_MARGIN,
        legend={"orientation": "h", "y": LEGEND_OFFSET_Y},
        height=height,
    )
    return figure
