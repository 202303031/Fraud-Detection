"""Evaluate the trained models once on the untouched test split (Phase 6).

Run with ``make evaluate`` (after ``make train``) or
``python -m fraud_detection.models.evaluate``.

- Thresholds are chosen on VALIDATION (max F1) and applied unchanged to TEST; nothing is
  tuned or selected on test.
- Adds an ``evaluation`` section to ``reports/metrics.json`` and writes figures, the
  top-flagged explanations CSV, the leakage report and ``models/model_card.md``. Every number
  in those documents is rendered from the metrics dict, never typed by hand.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.inspection import permutation_importance  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    average_precision_score,
    confusion_matrix,
    precision_recall_curve,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline  # noqa: E402

from fraud_detection.config import load_config  # noqa: E402
from fraud_detection.models import explain  # noqa: E402
from fraud_detection.models.train import (  # noqa: E402
    LABEL,
    METRIC_DECIMALS,
    SORT_KEYS,
    anomaly_score,
    load_for_scoring,
    read_splits,
)

logger = logging.getLogger(__name__)

EVAL_SPLITS = ("validation", "test")
HOURS_PER_DAY = 24
# Default validated categorical palette, slots 1-4 in fixed order (one hue per model).
MODEL_COLORS = {
    "hist_gradient_boosting": "#257de0",
    "random_forest": "#f47230",
    "logistic_regression": "#00b894",
    "isolation_forest": "#f2a600",
}
MODEL_LABELS = {
    "dummy": "Dummy (prior)",
    "logistic_regression": "Logistic regression",
    "random_forest": "Random forest",
    "hist_gradient_boosting": "Hist gradient boosting",
    "isolation_forest": "Isolation forest",
}
REFERENCE_GRAY = "#8a8a8a"
TEXT_INK = "#333333"


def _r(x: float) -> float:
    return round(float(x), METRIC_DECIMALS)


# --- metric helpers -------------------------------------------------------------------------


def max_f1_threshold(y: np.ndarray, scores: np.ndarray) -> dict[str, float]:
    """Threshold maximising F1 (score >= threshold is flagged). Ties keep the highest threshold
    (fewest alerts)."""
    precision, recall, thresholds = precision_recall_curve(y, scores)
    p, r = precision[:-1], recall[:-1]  # last point has no threshold
    f1 = np.divide(2 * p * r, p + r, out=np.zeros_like(p), where=(p + r) > 0)
    best = int(np.flatnonzero(f1 == f1.max())[-1])
    return {"threshold": float(thresholds[best]), "f1": _r(f1[best])}


def at_threshold(y: np.ndarray, scores: np.ndarray, threshold: float) -> dict[str, Any]:
    """Precision, recall, F1 and confusion counts when flagging score >= threshold."""
    flagged = scores >= threshold
    tn, fp, fn, tp = confusion_matrix(y, flagged, labels=[0, 1]).ravel()
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "precision": _r(precision),
        "recall": _r(recall),
        "f1": _r(f1),
        "flagged": int(tp + fp),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def precision_at_k(y: np.ndarray, scores: np.ndarray, ks: list[int]) -> dict[str, Any]:
    """Share of fraud among the K highest scores (stable order breaks ties by row order)."""
    order = np.argsort(-scores, kind="mergesort")
    return {
        str(k): {"precision": _r(y[order[:k]].mean()), "fraud_found": int(y[order[:k]].sum())}
        for k in ks
    }


def recall_at_precision(y: np.ndarray, scores: np.ndarray, min_precision: float) -> dict[str, Any]:
    """Highest recall reachable on this split's PR curve with precision >= ``min_precision``."""
    precision, recall, thresholds = precision_recall_curve(y, scores)
    ok = np.flatnonzero(precision[:-1] >= min_precision)
    if not len(ok):
        return {"min_precision": min_precision, "recall": 0.0, "threshold": None}
    best = ok[np.argmax(recall[ok])]
    return {
        "min_precision": min_precision,
        "recall": _r(recall[best]),
        "threshold": float(thresholds[best]),
    }


def split_metrics(
    y: np.ndarray, scores: np.ndarray, threshold: float, steps: np.ndarray, cfg: dict[str, Any]
) -> dict[str, Any]:
    """Every metric for one split at a fixed threshold."""
    hours = int(steps.max() - steps.min() + 1)
    out = {
        "rows": len(y),
        "fraud_rows": int(y.sum()),
        "base_rate": _r(y.mean()),
        "pr_auc": _r(average_precision_score(y, scores)),
        "roc_auc": _r(roc_auc_score(y, scores)),
        "at_threshold": at_threshold(y, scores, threshold),
        "precision_at_k": precision_at_k(y, scores, cfg["precision_at_k"]),
        "recall_at_precision": recall_at_precision(y, scores, cfg["min_precision"]),
        "days": round(hours / HOURS_PER_DAY, 4),
    }
    # PR-AUC relative to a random ranker (whose PR-AUC is the base rate). Still base-rate
    # dependent (its maximum is 1 / base rate), so compare splits with ROC-AUC instead.
    out["pr_auc_lift"] = round(out["pr_auc"] / out["base_rate"], 2)
    out["at_threshold"]["alerts_per_day"] = round(out["at_threshold"]["flagged"] / out["days"], 2)
    return out


def threshold_curve(
    y: np.ndarray,
    scores: np.ndarray,
    days: float,
    max_points: int,
    extra: tuple[float, ...] = (),
) -> pd.DataFrame:
    """Precision, recall, confusion counts and alerts per day at up to ``max_points``
    thresholds (flag score >= threshold), plus every threshold in ``extra``.

    Candidates are the distinct scores, thinned log-evenly by rank from the top: dense where
    few rows are flagged (the region a review budget lives in), sparse in the long tail. Each
    row matches :func:`at_threshold` at the same threshold.
    """
    distinct = np.unique(scores)  # ascending
    from_top = np.unique(np.geomspace(1, len(distinct), max_points).round().astype(int))
    keep = len(distinct) - from_top
    thresholds = np.unique(np.concatenate([distinct[keep], np.asarray(extra, dtype=float)]))
    asc = np.sort(scores)
    fraud_asc = np.sort(scores[y == 1])
    flagged = len(asc) - np.searchsorted(asc, thresholds, side="left")
    tp = len(fraud_asc) - np.searchsorted(fraud_asc, thresholds, side="left")
    fp, fn = flagged - tp, len(fraud_asc) - tp
    tn = len(asc) - len(fraud_asc) - fp
    precision = tp / np.maximum(flagged, 1)  # 0 when nothing is flagged, as in at_threshold
    recall = tp / max(len(fraud_asc), 1)
    return pd.DataFrame(
        {
            "threshold": thresholds,
            "precision": np.round(precision, METRIC_DECIMALS),
            "recall": np.round(recall, METRIC_DECIMALS),
            "flagged": flagged,
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "tn": tn,
            "alerts_per_day": np.round(flagged / days, 2),
        }
    ).sort_values("threshold", ascending=False, ignore_index=True)


# --- figures ------------------------------------------------------------------------------


def _style(ax: plt.Axes) -> None:
    ax.grid(True, color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#bbbbbb")
    ax.tick_params(colors=TEXT_INK)


def plot_pr_curves(
    curves: dict[str, tuple[np.ndarray, np.ndarray, float]],
    leak_curve: tuple[str, np.ndarray, np.ndarray, float] | None,
    base_rate: float,
    path: Path,
) -> Path:
    """Test PR curves for every set A model, set B dashed, base rate as reference."""
    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    for name, (recall, precision, ap) in curves.items():
        if name not in MODEL_COLORS:
            continue  # the dummy is the base-rate line
        ax.plot(
            recall,
            precision,
            color=MODEL_COLORS[name],
            linewidth=2,
            label=f"{MODEL_LABELS[name]} (A)  AP {ap:.3f}",
        )
    if leak_curve is not None:
        name, recall, precision, ap = leak_curve
        ax.plot(
            recall,
            precision,
            color=MODEL_COLORS.get(name, TEXT_INK),
            linewidth=2,
            linestyle="--",
            label=f"{MODEL_LABELS[name]} (B, leaky)  AP {ap:.3f}",
        )
    ax.axhline(
        base_rate,
        color=REFERENCE_GRAY,
        linewidth=1.2,
        linestyle=":",
        label=f"Base rate / dummy  {base_rate:.4f}",
    )
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("Recall", color=TEXT_INK)
    ax.set_ylabel("Precision", color=TEXT_INK)
    ax.set_title("Precision-recall on the test split", color=TEXT_INK, loc="left")
    _style(ax)
    ax.legend(
        frameon=False,
        fontsize=9,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.13),
        ncol=2,
        labelcolor=TEXT_INK,
    )
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def plot_confusion(cm: dict[str, int], title: str, path: Path) -> Path:
    """2x2 confusion matrix with counts (one-hue sequential shading)."""
    grid = np.array([[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]])
    fig, ax = plt.subplots(figsize=(5, 4.2))
    ax.imshow(np.log10(grid + 1), cmap="Blues", vmin=0)
    for (i, j), v in np.ndenumerate(grid):
        dark = np.log10(v + 1) > 0.6 * np.log10(grid.max() + 1)
        ax.text(
            j,
            i,
            f"{v:,}",
            ha="center",
            va="center",
            fontsize=12,
            color="white" if dark else TEXT_INK,
        )
    ax.set_xticks([0, 1], ["Not flagged", "Flagged"])
    ax.set_yticks([0, 1], ["Normal", "Fraud"])
    ax.set_xlabel("Prediction", color=TEXT_INK)
    ax.set_ylabel("Actual", color=TEXT_INK)
    ax.set_title(title, color=TEXT_INK, loc="left", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def plot_importance(importance: pd.DataFrame, title: str, path: Path) -> Path:
    """Horizontal bars of permutation importance (mean drop in PR-AUC, +/- std)."""
    imp = importance.sort_values("mean")
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.barh(
        imp.index,
        imp["mean"],
        xerr=imp["std"],
        color=MODEL_COLORS["hist_gradient_boosting"],
        height=0.6,
        error_kw={"ecolor": REFERENCE_GRAY, "linewidth": 1},
    )
    ax.set_xlabel("Drop in test PR-AUC when the feature is shuffled", color=TEXT_INK)
    ax.set_title(title, color=TEXT_INK, loc="left", fontsize=10)
    _style(ax)
    ax.grid(False, axis="y")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


# --- documents ----------------------------------------------------------------------------


def leakage_markdown(ev: dict[str, Any]) -> str:
    leak = ev["leakage"]
    rows = "\n".join(
        f"| {split} | {leak[split]['A']['pr_auc']:.4f} | {leak[split]['B']['pr_auc']:.4f} | "
        f"{leak[split]['B']['pr_auc'] - leak[split]['A']['pr_auc']:+.4f} | "
        f"{leak[split]['A']['roc_auc']:.4f} | {leak[split]['B']['roc_auc']:.4f} |"
        for split in EVAL_SPLITS
    )
    return f"""# Leakage report: feature set A vs B

Generated by `make evaluate` from `reports/metrics.json`; do not edit by hand.

Model: `{leak["model"]}` with the hyperparameters chosen on validation for set A, trained on
the same downsampled train rows. Set B adds the balance columns and balance errors
(`old/new_balance_orig/dest`, `error_balance_orig/dest`).

| Split | PR-AUC A | PR-AUC B | B - A | ROC-AUC A | ROC-AUC B |
|---|---:|---:|---:|---:|---:|
{rows}

## Why set B is not used
In PaySim, fraud empties the origin account and the simulator's balance bookkeeping differs
by class (Phase 3, F3.6), so balance columns reveal the label rather than predict it. A bank's
real ledger would not behave this way, so a set B model would not transfer. Set A (amount,
time, type and account-history features over earlier steps only) is the deployable model.
"""


def model_card_markdown(metrics: dict[str, Any], config: dict[str, Any]) -> str:
    ev = metrics["evaluation"]
    best = ev["best_model"]
    test = ev["models"]["A"][best]["test"]
    val = ev["models"]["A"][best]["validation"]
    thr = ev["models"]["A"][best]["threshold"]
    splits = metrics["splits"]
    steps = ev["split_steps"]
    n_rows, n_steps = config["dataset"]["expected_rows"], config["dataset"]["max_step"]
    step_text = ", ".join(f"{k} {v[0]}-{v[1]}" for k, v in steps.items())
    counts = {
        "train": splits["train"],
        "validation": splits["validation"],
        "test": {
            "rows": test["rows"],
            "fraud_rows": test["fraud_rows"],
            "fraud_rate": test["base_rate"],
        },
    }
    split_rows = "\n".join(
        f"| {k} | {v['rows']:,} | {v['fraud_rows']:,} | {100 * v['fraud_rate']:.4f}% |"
        for k, v in counts.items()
    )
    pk = "\n".join(
        f"| {k} | {v['precision']:.4f} | {v['fraud_found']:,} |"
        for k, v in test["precision_at_k"].items()
    )
    table = "\n".join(
        f"| {MODEL_LABELS[n]} | {m['validation']['pr_auc']:.4f} | {m['test']['pr_auc']:.4f} | "
        f"{m['test']['roc_auc']:.4f} |"
        for n, m in ev["models"]["A"].items()
    )
    rap = test["recall_at_precision"]
    at, cm = test["at_threshold"], test["at_threshold"]["confusion_matrix"]
    feats = ", ".join(f"`{f}`" for f in metrics["feature_sets"]["A"])
    return f"""# Model card: transaction fraud scoring

Generated by `make evaluate` from `reports/metrics.json`; do not edit by hand.

## Model
- `{best}` (scikit-learn Pipeline), file `models/A_{best}.joblib`, hyperparameters
  `{json.dumps(metrics["best_model"]["params"])}`, chosen by validation PR-AUC.
- Inputs (feature set A, {len(metrics["feature_sets"]["A"])} columns): {feats}.
  No balance columns and no `isFlaggedFraud` (leakage); `day` excluded (D5.1).
- Output: `risk_score` (probability-like, trained on 20:1 downsampled data, so it is a
  ranking score, not a calibrated probability) and the top 3 SHAP reasons per transaction.

## Intended use
Ranking TRANSFER and CASH_OUT transactions for audit review, so a limited review budget goes
to the riskiest transactions first. Not for automatic blocking or decisions about people.
Other transaction types are not scored (no fraud occurs in them in this data).

## Data
PaySim synthetic mobile-money data ({n_rows:,} transactions, {n_steps} hourly steps), restricted to
TRANSFER and CASH_OUT. Chronological split on whole hourly steps ({step_text}).
Train normal rows downsampled to {metrics["downsampling"]["negative_to_positive_ratio"]}:1;
validation and test untouched.

| Split | Rows | Fraud rows | Fraud rate |
|---|---:|---:|---:|
{split_rows}

## Performance (test split, evaluated once)
| Model (set A) | Validation PR-AUC | Test PR-AUC | Test ROC-AUC |
|---|---:|---:|---:|
{table}

Best model at the validation-chosen threshold ({thr["value"]:.6f}, max F1 on validation,
validation F1 {thr["validation_f1"]:.4f}):
- Test precision {at["precision"]:.4f}, recall {at["recall"]:.4f}, F1 {at["f1"]:.4f}.
- {at["flagged"]:,} alerts over {test["days"]:.2f} test days ({at["alerts_per_day"]:,.2f} per day).
- Confusion matrix: {cm["tp"]:,} fraud caught, {cm["fn"]:,} missed, {cm["fp"]:,} false alerts.
- Recall at precision >= {rap["min_precision"]:.2f} on the test curve: {rap["recall"]:.4f}.

| K (review budget) | Precision@K | Fraud found |
|---|---:|---:|
{pk}

Validation vs test: PR-AUC rises from {val["pr_auc"]:.4f} to {test["pr_auc"]:.4f}, but the fraud
rate also rises from {100 * val["base_rate"]:.4f}% to {100 * test["base_rate"]:.4f}%,
and PR-AUC grows with the base rate. ROC-AUC, which does not depend on the base rate, is similar
(validation {val["roc_auc"]:.4f}, test {test["roc_auc"]:.4f}): ranking quality held up rather than
improved. Lift over a random ranker (PR-AUC / fraud rate): validation {val["pr_auc_lift"]:,.2f}x,
test {test["pr_auc_lift"]:,.2f}x.

## Limitations
- **Synthetic data.** PaySim is simulated; patterns (e.g. fraud confined to two types, the
  account-emptying behaviour) may not hold in real ledgers. Results show method, not
  real-world performance.
- **Base-rate shift.** The test fraud rate is {100 * test["base_rate"]:.4f}% vs
  {100 * splits["train"]["fraud_rate"]:.4f}% in train. Precision, precision@K and PR-AUC
  depend on the base rate, so test values are not directly comparable to validation.
- **Threshold transfer.** The threshold was chosen on validation; with a different base rate
  the alert volume and precision on new data will differ. Re-check on recent labelled data.
- **Cold start when scoring a new file.** History features only see earlier transactions in
  the scored data itself, so accounts look new at the start of a file.
- **Scores are not probabilities** (downsampled training); use them to rank.
- **Leakage.** A model using balance columns scores near-perfectly
  (see `reports/leakage_report.md`) and must not be used.
- **Twin features.** `dest_unique_senders_before` equals `dest_txn_count_before` in PaySim
  (D4.4); explanations merge them into one reason.
"""


# --- main ---------------------------------------------------------------------------------


def _load(path: Path, features: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = read_splits(path, features, EVAL_SPLITS, extra=["type"])
    df = df.sort_values(SORT_KEYS, kind="mergesort").reset_index(drop=True)
    return df[df["split"] == "validation"], df[df["split"] == "test"]


def evaluate_model(
    pipe: Pipeline, val: pd.DataFrame, test: pd.DataFrame, features: list[str], cfg: dict
) -> tuple[dict[str, Any], np.ndarray]:
    """Validation-chosen threshold, then metrics on both splits. Returns (metrics, test scores)."""
    y_val, y_test = val[LABEL].to_numpy(), test[LABEL].to_numpy()
    s_val = anomaly_score(pipe, val[features])
    s_test = anomaly_score(pipe, test[features])
    thr = max_f1_threshold(y_val, s_val)
    return {
        "threshold": {
            "rule": cfg["threshold_rule"],
            "value": thr["threshold"],
            "validation_f1": thr["f1"],
        },
        "validation": split_metrics(y_val, s_val, thr["threshold"], val["step"].to_numpy(), cfg),
        "test": split_metrics(y_test, s_test, thr["threshold"], test["step"].to_numpy(), cfg),
    }, s_test


def run(config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Evaluate every saved model on validation and test; write all Phase 6 outputs."""
    config = config or load_config()
    paths, cfg = config["paths"], config["evaluation"]
    if cfg["threshold_rule"] != "max_f1":
        raise ValueError(f"Unsupported threshold_rule: {cfg['threshold_rule']}")
    seed = int(config["project"]["random_seed"])
    metrics_path = Path(paths["metrics"])
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    models_dir, figures = Path(paths["models_dir"]), Path(paths["figures_dir"])
    figures.mkdir(parents=True, exist_ok=True)

    feats_a, feats_b = metrics["feature_sets"]["A"], metrics["feature_sets"]["B"]
    best = metrics["best_model"]["name"]
    val_a, test_a = _load(paths["features_a"], feats_a)
    logger.info("Loaded validation %d rows, test %d rows", len(val_a), len(test_a))

    ev: dict[str, Any] = {"models": {"A": {}, "B": {}}, "best_model": best}
    curves: dict[str, tuple[np.ndarray, np.ndarray, float]] = {}
    pipes: dict[str, Pipeline] = {}
    for name, entry in metrics["models"]["A"].items():
        pipe = load_for_scoring(models_dir / entry["model_file"])
        pipes[name] = pipe
        result, s_test = evaluate_model(pipe, val_a, test_a, feats_a, cfg)
        ev["models"]["A"][name] = result
        p, r, _ = precision_recall_curve(test_a[LABEL].to_numpy(), s_test)
        curves[name] = (r, p, result["test"]["pr_auc"])
        logger.info("%s test PR-AUC %.4f", name, result["test"]["pr_auc"])

    # Leakage: the set B model, same evaluation.
    leak_curve = None
    if best in metrics["models"]["B"]:
        val_b, test_b = _load(paths["features_b"], feats_b)
        pipe_b = load_for_scoring(models_dir / metrics["models"]["B"][best]["model_file"])
        result_b, s_test_b = evaluate_model(pipe_b, val_b, test_b, feats_b, cfg)
        ev["models"]["B"][best] = result_b
        p, r, _ = precision_recall_curve(test_b[LABEL].to_numpy(), s_test_b)
        leak_curve = (best, r, p, result_b["test"]["pr_auc"])
        ev["leakage"] = {"model": best}
        for split in EVAL_SPLITS:
            ev["leakage"][split] = {
                s: {k: ev["models"][s][best][split][k] for k in ("pr_auc", "roc_auc")}
                for s in ("A", "B")
            }

    # Sanity: loaded test counts match the Phase 4 split summary.
    test_m = ev["models"]["A"][best]["test"]
    summary = json.loads(Path(paths["split_summary"]).read_text(encoding="utf-8"))
    if summary["splits"]["test"]["rows"] != test_m["rows"]:
        raise RuntimeError("Test rows differ from split_summary.json; rerun make features")
    ev["split_steps"] = {s: [v["first_step"], v["last_step"]] for s, v in summary["splits"].items()}

    fig_paths = {
        "pr_curves": plot_pr_curves(
            curves, leak_curve, test_m["base_rate"], figures / "10_pr_curves_test.png"
        ),
        "confusion_matrix": plot_confusion(
            test_m["at_threshold"]["confusion_matrix"],
            f"{MODEL_LABELS[best]}, test split\n(threshold chosen on validation)",
            figures / "11_confusion_matrix_test.png",
        ),
    }

    best_pipe = pipes[best]
    X_test, y_test = test_a[feats_a], test_a[LABEL].to_numpy()
    perm = permutation_importance(
        best_pipe,
        X_test,
        y_test,
        scoring="average_precision",
        n_repeats=int(cfg["permutation_repeats"]),
        random_state=seed,
        n_jobs=1,
    )
    importance = pd.DataFrame(
        {"mean": perm.importances_mean, "std": perm.importances_std}, index=feats_a
    )
    ev["permutation_importance"] = {
        f: {"mean": _r(row["mean"]), "std": _r(row["std"])} for f, row in importance.iterrows()
    }
    fig_paths["permutation_importance"] = plot_importance(
        importance,
        f"Permutation importance: {MODEL_LABELS[best]} (test)",
        figures / "12_permutation_importance.png",
    )

    # SHAP: global summary on a seeded sample, per-transaction reasons for the top flagged.
    explainer = explain.make_explainer(best_pipe)
    sample = test_a.sample(n=min(int(cfg["shap_sample_size"]), len(test_a)), random_state=seed)
    fig_paths["shap_summary"] = explain.plot_summary(
        explain.shap_values(explainer, sample[feats_a]),
        sample[feats_a],
        figures / "13_shap_summary.png",
        seed=seed,
    )
    scores = anomaly_score(best_pipe, X_test)
    top_idx = np.argsort(-scores, kind="mergesort")[: int(cfg["top_flagged"])]
    top = test_a.iloc[top_idx].copy()
    top_values = explain.shap_values(explainer, top[feats_a])
    reasons = explain.top_reasons(top_values, top, feats_a, k=int(cfg["reasons_per_row"]))
    top["risk_score"] = scores[top_idx]
    for i in range(int(cfg["reasons_per_row"])):
        top[f"reason_{i + 1}"] = [r[i] for r in reasons]
    keep = [
        "step",
        "type",
        "amount",
        "name_orig",
        "name_dest",
        LABEL,
        "risk_score",
        *[f"reason_{i + 1}" for i in range(int(cfg["reasons_per_row"]))],
    ]
    top[keep].to_csv(paths["top_flagged"], index=False)
    for i in range(min(int(cfg["waterfall_plots"]), len(top))):
        row = top.iloc[i]
        fig_paths[f"shap_waterfall_{i + 1}"] = explain.plot_waterfall(
            explainer,
            top_values[i],
            row[feats_a],
            f"Test rank {i + 1}: {row['type']} {row['amount']:,.2f} (fraud={row[LABEL]})",
            figures / f"14_shap_waterfall_{i + 1}.png",
        )
    ev["top_flagged"] = {"rows": len(top), "fraud_rows": int(top[LABEL].sum())}

    # Threshold table for the dashboard slider: best model, validation and test.
    best_eval, curve_parts = ev["models"]["A"][best], []
    for split, frame, split_scores in [
        ("validation", val_a, anomaly_score(best_pipe, val_a[feats_a])),
        ("test", test_a, scores),
    ]:
        part = threshold_curve(
            frame[LABEL].to_numpy(),
            split_scores,
            best_eval[split]["days"],
            int(cfg["curve_points"]),
            extra=(best_eval["threshold"]["value"],),
        )
        curve_parts.append(part.assign(split=split, model=best))
    curve = pd.concat(curve_parts, ignore_index=True)
    curve = curve[["model", "split", *curve.columns[:-2]]]
    curve.to_csv(paths["threshold_curve"], index=False)
    ev["threshold_curve"] = {"file": Path(paths["threshold_curve"]).name, "rows": len(curve)}
    ev["figures"] = {k: Path(v).name for k, v in fig_paths.items()}

    metrics["evaluation"] = ev
    metrics["test_split_used"] = True
    metrics_path.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    if "leakage" in ev:
        Path(paths["leakage_report"]).write_text(leakage_markdown(ev), encoding="utf-8")
    Path(paths["model_card"]).write_text(model_card_markdown(metrics, config), encoding="utf-8")
    logger.info("Wrote evaluation to %s, figures to %s", metrics_path, figures)
    return metrics


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run()


if __name__ == "__main__":
    main()
