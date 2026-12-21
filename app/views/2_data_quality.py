"""Data quality: the ETL report (reports/data_quality_report.md) rendered as tables."""

import streamlit as st

from fraud_detection.dashboard import data as d
from fraud_detection.dashboard import ui

st.title("Data quality")
st.caption(
    "Checks run by the PySpark ETL on the full raw file. Source: `reports/data_quality_report.md`."
)

cfg = ui.config()
with ui.friendly_missing():
    report = ui.load_text("data_quality_report", cfg)

for kind, value in d.parse_markdown(report):
    if kind == "heading":
        if value.lower() != "data quality report":
            st.subheader(value)
    elif kind == "table":
        numeric = value.select_dtypes("number").columns
        st.dataframe(
            value,
            hide_index=True,
            width="stretch",
            column_config={c: st.column_config.NumberColumn(format="localized") for c in numeric},
        )
    else:
        st.markdown(value)
