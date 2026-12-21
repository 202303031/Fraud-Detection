"""Model performance: PR curve, threshold slider with live precision/recall/alerts per day,
confusion matrix. Sources: reports/metrics.json and reports/threshold_curve.csv."""

import streamlit as st

from fraud_detection.dashboard import charts, ui
from fraud_detection.dashboard import data as d

st.title("Model performance")

cfg = ui.config()
with ui.friendly_missing():
    summary = d.performance_summary(ui.load_json("metrics", cfg))
    curve = ui.load_csv("threshold_curve", cfg)

st.caption(
    f"Best model: **{summary['label']}** (feature set A). Threshold chosen on validation "
    f"(max F1 = {summary['validation_f1']:.4f}) at **{summary['threshold']:.6f}** and applied "
    "unchanged to test. Sources: `reports/metrics.json`, `reports/threshold_curve.csv`."
)

split = st.radio(
    "Split",
    ["test", "validation"],
    horizontal=True,
    format_func=str.capitalize,
    help="Test was evaluated once; nothing was tuned on it.",
)
part = d.curve_for(curve, split)
stats = summary["splits"][split]
chosen = d.row_at(part, summary["threshold"])

options = part["threshold"].sort_values().tolist()
chosen_t = float(chosen["threshold"])
key = f"threshold_{split}"
reset = st.button("Reset to the validation-chosen threshold", icon=":material/restart_alt:")
if reset or key not in st.session_state:
    st.session_state[key] = chosen_t
threshold = st.select_slider(
    "Threshold (flag a transaction when its risk score is at least this)",
    options=options,
    format_func=lambda t: f"{t:.6f}" + ("  (validation-chosen)" if t == chosen_t else ""),
    key=key,
)
row = d.row_at(part, threshold)


def delta(key: str, fmt: str) -> str | None:
    """Change vs the validation-chosen threshold; hidden when the slider is on it."""
    diff = row[key] - chosen[key]
    return None if diff == 0 else f"{diff:{fmt}} vs chosen"


c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "Precision",
    f"{row['precision']:.4f}",
    delta("precision", "+.4f"),
)
c2.metric("Recall", f"{row['recall']:.4f}", delta("recall", "+.4f"))
c3.metric(
    "Alerts per day",
    f"{row['alerts_per_day']:,.2f}",
    delta("alerts_per_day", "+,.2f"),
    delta_color="off",
)
c4.metric(
    "Flagged",
    f"{int(row['flagged']):,}",
    help=f"Over {stats['days']:.2f} days of the {split} split",
)

st.warning(
    f"**Base rate differs by split.** The {split} fraud rate is {100 * stats['base_rate']:.4f}% "
    f"vs {100 * summary['train_base_rate']:.4f}% in train; test is about "
    f"{summary['test_to_train_base_rate']:.1f}x train. Precision, alerts per day and PR-AUC "
    f"depend on the base rate, so compare splits with ROC-AUC (this split: "
    f"{stats['roc_auc']:.4f}).",
    icon=":material/balance:",
)

left, right = st.columns([3, 2])
with left:
    st.subheader(f"Precision-recall, {split} (PR-AUC {stats['pr_auc']:.4f})")
    st.altair_chart(
        charts.pr_curve_chart(part, row, chosen, stats["base_rate"], split.capitalize()),
        width="stretch",
    )
with right:
    st.subheader("Confusion matrix at the slider threshold")
    st.altair_chart(charts.confusion_chart(d.confusion_frame(row)), width="stretch")
    st.caption(
        f"{int(row['tp']):,} fraud caught, {int(row['fn']):,} missed, "
        f"{int(row['fp']):,} false alerts."
    )

with st.expander("All models: PR-AUC by split"):
    st.dataframe(
        [{"model": n, **v} for n, v in summary["models_pr_auc"].items()],
        hide_index=True,
        width="stretch",
    )
with st.expander("Threshold table for this split"):
    st.dataframe(part, hide_index=True, width="stretch")
