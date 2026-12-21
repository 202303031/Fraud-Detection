"""SHAP explanations for tree and linear models: global summary, per-transaction reasons and plots.

Reasons are given in plain words for auditors. Features that are exact twins on PaySim
(D4.4: ``dest_unique_senders_before`` == ``dest_txn_count_before``, same for origin) share
one reason, and their SHAP values are added, so the same signal is never listed twice.
"""

from __future__ import annotations

import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import shap  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.pipeline import Pipeline  # noqa: E402

logger = logging.getLogger(__name__)

# Feature -> reason group label shown to auditors. Twins map to the same label.
REASON_LABELS: dict[str, str] = {
    "log_amount": "Transaction amount",
    "hour_of_day": "Hour of day",
    "day": "Day of month",
    "type_TRANSFER": "Transaction type",
    "type_CASH_OUT": "Transaction type",
    "is_round_amount": "Round amount",
    "dest_txn_count_before": "Recipient's earlier transactions",
    "dest_unique_senders_before": "Recipient's earlier transactions",
    "dest_amount_mean_before": "Recipient's average earlier amount",
    "amount_vs_dest_mean": "Amount vs recipient's usual amount",
    "orig_txn_count_before": "Sender's earlier transactions",
    "orig_unique_dests_before": "Sender's earlier transactions",
    "orig_amount_mean_before": "Sender's average earlier amount",
    "amount_vs_orig_mean": "Amount vs sender's usual amount",
}
# The feature whose value is shown next to each group's label.
GROUP_DISPLAY_FEATURE: dict[str, str] = {
    "Transaction amount": "amount",
    "Transaction type": "type",
}


class UnsupportedModelError(TypeError):
    """No SHAP explainer is implemented for this model (e.g. the dummy baseline)."""


class LinearExplainer:
    """Exact SHAP values for a StandardScaler + LogisticRegression Pipeline in log-odds.

    With independent features and the training mean as background, the SHAP value of a linear
    model is ``coef * (x - mean)``; after StandardScaler the training mean is 0, so it is
    ``coef * scaled_x`` and the expected value is the intercept.
    """

    def __init__(self, pipe: Pipeline) -> None:
        self.transform = pipe[:-1]
        self.coef = pipe[-1].coef_.ravel()
        self.expected_value = float(pipe[-1].intercept_[0])

    def shap_values(self, X: pd.DataFrame) -> np.ndarray:
        return np.asarray(self.transform.transform(X)) * self.coef


Explainer = shap.TreeExplainer | LinearExplainer


def make_explainer(pipe: Pipeline) -> Explainer:
    """SHAP explainer for a single-step tree Pipeline or a scaled LogisticRegression."""
    final = pipe[-1]
    if isinstance(final, LogisticRegression):
        return LinearExplainer(pipe)
    if len(pipe.steps) != 1:
        raise UnsupportedModelError("Tree models must be single-step Pipelines")
    try:
        return shap.TreeExplainer(final)
    except Exception as exc:  # shap raises a bare Exception for unsupported models
        raise UnsupportedModelError(f"No SHAP explainer for {type(final).__name__}") from exc


def shap_values(explainer: Explainer, X: pd.DataFrame) -> np.ndarray:
    """SHAP values towards the fraud class, shape (rows, features)."""
    values = np.asarray(explainer.shap_values(X))
    if values.ndim == 3:  # (rows, features, classes) for forests
        values = values[:, :, 1]
    return values


def grouped_contributions(values: np.ndarray, features: list[str]) -> pd.DataFrame:
    """Sum SHAP values per reason group: one column per group label."""
    frame = pd.DataFrame(values, columns=features)
    labels = [REASON_LABELS.get(f, f) for f in features]
    return frame.T.groupby(labels, sort=False).sum().T


def describe(label: str, row: pd.Series, features: list[str]) -> str:
    """Readable value for a reason group, e.g. 'Recipient's earlier transactions = 0'."""
    shown = GROUP_DISPLAY_FEATURE.get(label)
    if shown is None:
        shown = next(f for f in features if REASON_LABELS.get(f, f) == label)
    value = row.get(shown)
    if isinstance(value, float | np.floating):
        # Counts and flags arrive as floats when a row has only numeric columns.
        if float(value).is_integer() and shown not in GROUP_DISPLAY_FEATURE.values():
            value = f"{int(value):,}"
        elif abs(value) >= 1 or value == 0:
            value = f"{value:,.2f}"
        else:
            value = f"{value:.3f}"
    return f"{label} = {value}"


def top_reasons(
    values: np.ndarray, rows: pd.DataFrame, features: list[str], k: int = 3
) -> list[list[str]]:
    """For each row, the ``k`` reason groups that raise the fraud score most.

    Each reason reads like "Recipient's earlier transactions = 0 (raises risk +1.23)". If fewer
    than ``k`` groups raise the score, the remaining reasons are those that lower it least.
    ``rows`` holds the feature values to display (plus ``amount`` / ``type`` if available).
    """
    grouped = grouped_contributions(values, features)
    out = []
    for i in range(len(grouped)):
        contrib = grouped.iloc[i].sort_values(ascending=False, kind="mergesort").head(k)
        row = rows.iloc[i]
        reasons = []
        for label, value in contrib.items():
            if abs(value) < 0.005:
                effect = "no effect"
            else:
                effect = f"{'raises' if value > 0 else 'lowers'} risk {value:+.2f}"
            reasons.append(f"{describe(label, row, features)} ({effect})")
        out.append(reasons)
    return out


def plot_summary(values: np.ndarray, X: pd.DataFrame, path: Path, seed: int = 42) -> Path:
    """Global SHAP beeswarm summary plot."""
    np.random.seed(seed)  # shap jitters the beeswarm with the global NumPy RNG
    plt.figure()
    shap.summary_plot(values, X, show=False, max_display=len(X.columns))
    plt.title("SHAP summary (test sample): impact on fraud log-odds")
    plt.tight_layout()
    plt.savefig(path, dpi=120, bbox_inches="tight")
    plt.close("all")
    return path


def plot_waterfall(
    explainer: Explainer, values: np.ndarray, x_row: pd.Series, title: str, path: Path
) -> Path:
    """SHAP waterfall for one transaction."""
    base = np.asarray(explainer.expected_value).ravel()
    explanation = shap.Explanation(
        values=values,
        base_values=float(base[-1]),
        data=x_row.to_numpy(),
        feature_names=list(x_row.index),
    )
    plt.figure()
    shap.plots.waterfall(explanation, max_display=10, show=False)
    plt.title(title, pad=24)
    plt.savefig(path, dpi=120, bbox_inches="tight")
    plt.close("all")
    return path
