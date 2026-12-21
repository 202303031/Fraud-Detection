"""Fraud detection dashboard. Run with ``make app``.

Reads only ``models/``, ``reports/`` and ``tests/fixtures/``; never the raw data.
Pages live in ``app/views/``, not ``app/pages/``: a ``pages/`` folder next to this file switches
Streamlit to its legacy multipage mode, which ignores ``st.navigation`` (D7.2).
"""

import streamlit as st

st.set_page_config(page_title="Fraud detection", page_icon=":material/policy:", layout="wide")

pages = [
    st.Page(
        "views/1_overview.py",
        title="Overview",
        icon=":material/dashboard:",
        default=True,
    ),
    st.Page(
        "views/2_data_quality.py",
        title="Data quality",
        icon=":material/fact_check:",
        url_path="data-quality",
    ),
    st.Page(
        "views/3_model_performance.py",
        title="Model performance",
        icon=":material/tune:",
        url_path="model-performance",
    ),
    st.Page(
        "views/4_score_transactions.py",
        title="Score transactions",
        icon=":material/upload_file:",
        url_path="score",
    ),
]
st.navigation(pages).run()
