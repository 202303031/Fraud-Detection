"""Overview: headline numbers, fraud by type and the Benford test (reports/eda_summary.json)."""

import streamlit as st

from fraud_detection.dashboard import charts, ui
from fraud_detection.dashboard import data as d

st.title("Overview")
st.caption("PaySim mobile-money transactions, full dataset. Source: `reports/eda_summary.json`.")

cfg = ui.config()
with ui.friendly_missing():
    eda = ui.load_json("eda_summary", cfg)
    kpis = d.overview_kpis(eda)

c1, c2, c3 = st.columns(3)
c1.metric("Transactions", f"{kpis['transactions']:,}")
c2.metric(
    "Fraud rate",
    f"{kpis['fraud_rate_pct']:.4f}%",
    help=f"{kpis['fraud_rows']:,} fraud transactions",
)
c3.metric(
    "Amount at risk",
    f"{kpis['amount_at_risk']:,.0f}",
    help=f"Total amount of fraud transactions: {kpis['amount_at_risk_share_pct']:.2f}% "
    "of all money moved (PaySim currency units).",
)

left, right = st.columns(2)
with left:
    st.subheader("Fraud by transaction type")
    by_type = d.fraud_by_type_table(eda)
    st.altair_chart(charts.fraud_by_type_chart(by_type), width="stretch")
    st.caption("Fraud occurs only in TRANSFER and CASH_OUT, so only these types are scored.")
    with st.expander("Table"):
        st.dataframe(by_type, hide_index=True, width="stretch")
with right:
    st.subheader("Benford's law: first digit of the amount")
    benford = d.benford_table(eda)
    st.altair_chart(charts.benford_chart(benford), width="stretch")
    verdicts = benford.drop_duplicates("group").set_index("group")
    st.caption(
        " · ".join(
            f"{g.capitalize()}: MAD {verdicts.loc[g, 'mad']:.5f} ({verdicts.loc[g, 'conformity']}, "
            f"n = {verdicts.loc[g, 'n']:,})"
            for g in ("normal", "fraud")
        )
        + ". Dashed gray: Benford's expected share."
    )
    with st.expander("Table"):
        st.dataframe(benford, hide_index=True, width="stretch")
