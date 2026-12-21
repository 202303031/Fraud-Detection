"""Score transactions: upload a PaySim-format CSV (or use the sample), see the riskiest rows
with their top reasons, download the scored file."""

import streamlit as st

from fraud_detection.dashboard import data as d
from fraud_detection.dashboard import ui
from fraud_detection.features.pandas_features import REQUIRED_RAW_COLUMNS, InvalidInputError

st.title("Score transactions")
needed = ", ".join(f"`{c}`" for c in REQUIRED_RAW_COLUMNS)
st.caption(
    f"Upload a CSV in the PaySim schema (needs {needed}; "
    "balances and labels are ignored). History features only see earlier rows of the same file."
)

cfg = ui.config()
with ui.friendly_missing():
    model = ui.load_model(cfg)

upload = st.file_uploader("Transactions CSV", type=["csv"])
use_sample = st.toggle(
    "Use the sample file (`tests/fixtures/sample_transactions.csv`)",
    value=st.query_params.get(d.SAMPLE_QUERY_PARAM) == "1",
    disabled=upload is not None,
)

if upload is None and not use_sample:
    st.info(
        "Upload a file or switch on the sample file to score transactions.",
        icon=":material/upload:",
    )
    st.stop()

try:
    if upload is not None:
        name, raw = upload.name, d.read_upload(upload.getvalue())
    else:
        with ui.friendly_missing():
            name, raw = (
                "sample_transactions.csv",
                d.read_upload(d.artifact_path("fixture_csv", cfg)),
            )
    with st.spinner("Scoring..."):
        result, counts = d.score_upload(raw, model, cfg)
except InvalidInputError as exc:
    st.error(f"**This file can't be scored.** {exc}", icon=":material/error:")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Rows in file", f"{counts['rows_in']:,}")
c2.metric("Scored (TRANSFER, CASH_OUT)", f"{counts['scored']:,}")
c3.metric("Out of scope (not scored)", f"{counts['out_of_scope']:,}")
c4.metric("Dropped rows", f"{counts['dropped']:,}", help="Missing key value or negative amount")

top_n = st.slider("Riskiest transactions to show", 5, 100, 20, step=5)
top = d.riskiest(result, top_n)
# Reasons first so all three fit on screen; account ids last (all columns are in the CSV).
cols = [
    "step",
    "type",
    "amount",
    "risk_score",
    "reason_1",
    "reason_2",
    "reason_3",
    "nameOrig",
    "nameDest",
]
st.subheader(f"Top {len(top)} by risk score")
st.dataframe(
    top[[c for c in cols if c in top.columns]],
    hide_index=True,
    width="stretch",
    column_config={
        "step": st.column_config.NumberColumn("step", width=50),
        "type": st.column_config.TextColumn("type", width=85),
        "amount": st.column_config.NumberColumn("amount", format="%.2f", width=95),
        "nameOrig": st.column_config.TextColumn("nameOrig", width=105),
        "nameDest": st.column_config.TextColumn("nameDest", width=105),
        "risk_score": st.column_config.ProgressColumn(
            "risk_score", min_value=0.0, max_value=1.0, format="%.4f", width=110
        ),
        **{
            f"reason_{i}": st.column_config.TextColumn(f"reason_{i}", width="medium")
            for i in (1, 2, 3)
        },
    },
)
st.caption("risk_score ranks transactions for review; it is not a calibrated probability.")

st.download_button(
    "Download all scored rows (CSV)",
    data=d.to_csv_bytes(result),
    file_name=name.removesuffix(".csv") + "_scored.csv",
    mime="text/csv",
    icon=":material/download:",
)
