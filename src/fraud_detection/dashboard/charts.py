"""Altair charts for the dashboard, in the same style as the report figures.

Colours: the default validated categorical palette in fixed slot order (slot 1 blue, slot 2
orange, as ``evaluate.MODEL_COLORS``), a gray reference line, one-hue blue for magnitude.
Thin marks (2 px lines, 4 px rounded bar ends), recessive grid, hover tooltips everywhere.
"""

from __future__ import annotations

import altair as alt
import pandas as pd

from fraud_detection.models.evaluate import MODEL_COLORS, REFERENCE_GRAY, TEXT_INK

SLOT_1 = MODEL_COLORS["hist_gradient_boosting"]  # blue
SLOT_2 = MODEL_COLORS["random_forest"]  # orange
GRID = "#e6e6e6"
DOMAIN = "#bbbbbb"


def _style(chart: alt.Chart, height: int = 320) -> alt.Chart:
    return (
        chart.properties(height=height)
        .configure_axis(
            gridColor=GRID,
            domainColor=DOMAIN,
            tickColor=DOMAIN,
            labelColor=TEXT_INK,
            titleColor=TEXT_INK,
            titleFontWeight="normal",
        )
        .configure_legend(labelColor=TEXT_INK, titleColor=TEXT_INK, orient="top", labelLimit=320)
        .configure_view(strokeWidth=0)
    )


def fraud_by_type_chart(table: pd.DataFrame) -> alt.Chart:
    """Fraud rows per transaction type (one series), types ordered by volume."""
    order = table["type"].tolist()
    base = alt.Chart(table).encode(
        y=alt.Y("type:N", sort=order, title=None),
        x=alt.X("fraud_rows:Q", title="Fraud transactions"),
        tooltip=[
            alt.Tooltip("type:N", title="Type"),
            alt.Tooltip("rows:Q", title="Transactions", format=","),
            alt.Tooltip("fraud_rows:Q", title="Fraud", format=","),
            alt.Tooltip("fraud_rate_pct:Q", title="Fraud rate %", format=".4f"),
            alt.Tooltip("share_of_fraud_pct:Q", title="Share of all fraud %", format=".2f"),
        ],
    )
    bars = base.mark_bar(color=SLOT_1, cornerRadiusEnd=4, height=22)
    labels = base.mark_text(align="left", dx=6, color=TEXT_INK).encode(
        text=alt.Text("fraud_rows:Q", format=",")
    )
    return _style(bars + labels, height=230)


def benford_chart(table: pd.DataFrame) -> alt.Chart:
    """Observed first-digit shares (normal vs fraud) against Benford's expected curve."""
    groups = alt.Scale(domain=["normal", "fraud"], range=[SLOT_1, SLOT_2])
    bars = (
        alt.Chart(table)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("digit:O", title="First digit", axis=alt.Axis(labelAngle=0)),
            xOffset=alt.XOffset("group:N", sort=["normal", "fraud"]),
            y=alt.Y("observed:Q", title="Share of amounts", axis=alt.Axis(format="%")),
            color=alt.Color("group:N", scale=groups, title=None, sort=["normal", "fraud"]),
            tooltip=[
                alt.Tooltip("group:N", title="Group"),
                alt.Tooltip("digit:O", title="Digit"),
                alt.Tooltip("observed:Q", title="Observed", format=".2%"),
                alt.Tooltip("expected:Q", title="Benford", format=".2%"),
            ],
        )
    )
    expected = table.drop_duplicates("digit")
    line = (
        alt.Chart(expected)
        .mark_line(
            color=REFERENCE_GRAY,
            strokeWidth=2,
            strokeDash=[4, 3],
            point=alt.OverlayMarkDef(color=REFERENCE_GRAY, size=40),
        )
        .encode(
            x="digit:O",
            y="expected:Q",
            tooltip=[
                alt.Tooltip("digit:O", title="Digit"),
                alt.Tooltip("expected:Q", title="Benford expected", format=".2%"),
            ],
        )
    )
    return _style(bars + line)


def pr_curve_chart(
    curve_split: pd.DataFrame,
    current: pd.Series,
    chosen: pd.Series,
    base_rate: float,
    split_label: str,
) -> alt.Chart:
    """Precision-recall curve of one split, with the slider position and the
    validation-chosen threshold marked, and the base rate as reference."""
    tooltip = [
        alt.Tooltip("threshold:Q", title="Threshold", format=".6f"),
        alt.Tooltip("precision:Q", title="Precision", format=".4f"),
        alt.Tooltip("recall:Q", title="Recall", format=".4f"),
        alt.Tooltip("alerts_per_day:Q", title="Alerts per day", format=",.2f"),
    ]
    x = alt.X("recall:Q", title="Recall", scale=alt.Scale(domain=[0, 1]))
    y = alt.Y("precision:Q", title="Precision", scale=alt.Scale(domain=[0, 1.02]))
    curve_name = f"{split_label} PR curve"
    slider_name, chosen_name = "Slider threshold", "Validation-chosen threshold"
    # One legend for the curve and both markers; the markers also differ by shape.
    color = alt.Color(
        "series:N",
        scale=alt.Scale(
            domain=[curve_name, slider_name, chosen_name],
            range=[SLOT_1, TEXT_INK, REFERENCE_GRAY],
        ),
        title=None,
    )
    curve = (
        alt.Chart(curve_split.assign(series=curve_name))
        .mark_line(strokeWidth=2, interpolate="step-after")
        .encode(x=x, y=y, color=color)
    )
    hits = alt.Chart(curve_split).mark_point(size=120, opacity=0).encode(x=x, y=y, tooltip=tooltip)
    cols = ["threshold", "precision", "recall", "alerts_per_day"]

    def marker(row: pd.Series, name: str, shape: str) -> alt.Chart:
        data = pd.DataFrame([{**row[cols].to_dict(), "series": name}])
        return (
            alt.Chart(data)
            .mark_point(size=130, strokeWidth=2.5, filled=False, shape=shape)
            .encode(x=x, y=y, color=color, tooltip=[alt.Tooltip("series:N", title=""), *tooltip])
        )

    points = marker(chosen, chosen_name, "diamond") + marker(current, slider_name, "circle")
    base = (
        alt.Chart(pd.DataFrame({"base_rate": [base_rate]}))
        .mark_rule(color=REFERENCE_GRAY, strokeDash=[2, 3], strokeWidth=1.2)
        .encode(
            y="base_rate:Q", tooltip=[alt.Tooltip("base_rate:Q", title="Base rate", format=".4%")]
        )
    )
    return _style(curve + base + hits + points, height=380)


def confusion_chart(cells: pd.DataFrame) -> alt.Chart:
    """2x2 confusion matrix, one-hue blue shading on a log scale, counts printed."""
    order_x, order_y = ["Not flagged", "Flagged"], ["Normal", "Fraud"]
    data = cells.assign(shade=(cells["count"] + 1))
    top = float(data["shade"].max())
    base = alt.Chart(data).encode(
        x=alt.X("predicted:N", sort=order_x, title="Prediction", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("actual:N", sort=order_y, title="Actual"),
        tooltip=[
            alt.Tooltip("actual:N", title="Actual"),
            alt.Tooltip("predicted:N", title="Prediction"),
            alt.Tooltip("count:Q", title="Transactions", format=","),
        ],
    )
    rect = base.mark_rect(stroke="white", strokeWidth=2).encode(
        color=alt.Color(
            "shade:Q", scale=alt.Scale(type="log", scheme="blues", domainMin=1), legend=None
        )
    )
    dark = f"log(datum.shade) > 0.6 * log({top})"
    text = base.mark_text(fontSize=15).encode(
        text=alt.Text("count:Q", format=","),
        color=alt.condition(dark, alt.value("white"), alt.value(TEXT_INK)),
    )
    return _style(rect + text, height=240)
