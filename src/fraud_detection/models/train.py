"""Train and compare models on the train/validation splits (Phase 5).

Run with ``make train`` or ``python -m fraud_detection.models.train``.

- Only the train and validation splits are ever read; the test split is reserved for Phase 6
  and the loader refuses it (filter pushed down into the Parquet scan, then re-checked).
- Normal rows in TRAIN are downsampled to ``training.negative_to_positive_ratio``; all fraud
  rows are kept. Validation keeps the real class distribution.
- Each supervised model gets a small grid from the config; the candidate with the best
  VALIDATION PR-AUC is kept. The best model's configuration is retrained on feature set B
  (leaky balance columns) to measure how much leakage would inflate the score.
"""

from __future__ import annotations

import itertools
import json
import logging
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import pyarrow.dataset as ds
from sklearn.base import BaseEstimator
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    IsolationForest,
    RandomForestClassifier,
)
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from fraud_detection.config import load_config
from fraud_detection.features.build_features import FEATURES_A, FEATURES_B, FORBIDDEN_IN_A

logger = logging.getLogger(__name__)

# The only splits modelling may read. Deliberately not configurable: test is for Phase 6.
MODELLING_SPLITS: tuple[str, ...] = ("train", "validation")
LABEL = "is_fraud"
# Used to give rows a stable order before random downsampling (file order is not a contract).
SORT_KEYS = ["step", "name_orig", "name_dest", "amount"]
SUPERVISED = ("dummy", "logistic_regression", "random_forest", "hist_gradient_boosting")
UNSUPERVISED = ("isolation_forest",)
METRIC_DECIMALS = 6


class ForbiddenSplitError(ValueError):
    """Raised when modelling code asks for a split it must not read (the test split)."""


def model_features(feature_set: str, config: dict[str, Any]) -> list[str]:
    """Model input columns for feature set ``A`` or ``B``, minus ``training.excluded_features``.

    Raises if set A would contain a leaky column.
    """
    base = {"A": FEATURES_A, "B": FEATURES_B}[feature_set]
    excluded = set(config["training"].get("excluded_features", []))
    cols = [c for c in base if c not in excluded]
    if feature_set == "A":
        leaked = sorted(set(cols) & set(FORBIDDEN_IN_A))
        if leaked:
            raise ValueError(f"Feature set A model inputs contain leaky columns: {leaked}")
    return cols


def read_splits(
    path: Path, columns: list[str], splits: Iterable[str], extra: Iterable[str] = ()
) -> pd.DataFrame:
    """Read ``columns`` plus label, sort keys, ``split`` and ``extra`` columns for ``splits``.

    No split restriction: Phase 5 code must use :func:`load_splits` instead. The split filter
    is pushed into the Parquet scan and the result re-checked; model inputs must have no nulls.
    """
    splits = list(splits)
    wanted = list(dict.fromkeys([*SORT_KEYS, LABEL, "split", *extra, *columns]))
    table = ds.dataset(str(path), format="parquet").to_table(
        columns=wanted, filter=ds.field("split").isin(splits)
    )
    df = table.to_pandas()
    if not set(df["split"].unique()) <= set(splits):
        raise ForbiddenSplitError(f"Loader returned unexpected splits: {set(df['split'])}")
    nulls = df[columns].isna().sum()
    if nulls.any():
        raise ValueError(f"Null values in model inputs: {nulls[nulls > 0].to_dict()}")
    return df


def load_splits(path: Path, columns: list[str], splits: Iterable[str]) -> pd.DataFrame:
    """Modelling loader: like :func:`read_splits`, but only ``train`` and ``validation`` may be
    requested, so test rows are never read into memory during training and tuning."""
    splits = list(splits)
    forbidden = sorted(set(splits) - set(MODELLING_SPLITS))
    if forbidden:
        raise ForbiddenSplitError(f"Modelling may only read {MODELLING_SPLITS}, got {forbidden}")
    return read_splits(path, columns, splits)


def downsample_negatives(df: pd.DataFrame, ratio: int, seed: int) -> pd.DataFrame:
    """Keep every fraud row and at most ``ratio`` normal rows per fraud row (seeded).

    Rows are first put into a stable order, so the sample does not depend on file order.
    """
    df = df.sort_values(SORT_KEYS, kind="mergesort").reset_index(drop=True)
    pos_idx = np.flatnonzero(df[LABEL].to_numpy() == 1)
    neg_idx = np.flatnonzero(df[LABEL].to_numpy() == 0)
    n_keep = min(len(neg_idx), ratio * len(pos_idx))
    rng = np.random.default_rng(seed)
    kept_neg = rng.choice(neg_idx, size=n_keep, replace=False)
    keep = np.sort(np.concatenate([pos_idx, kept_neg]))
    return df.iloc[keep].reset_index(drop=True)


def build_pipeline(name: str, seed: int) -> Pipeline:
    """The scikit-learn Pipeline for model ``name`` with its fixed (untuned) settings."""
    estimators: dict[str, Callable[[], BaseEstimator]] = {
        "dummy": lambda: DummyClassifier(strategy="prior"),
        "logistic_regression": lambda: LogisticRegression(
            class_weight="balanced", max_iter=2000, random_state=seed
        ),
        "random_forest": lambda: RandomForestClassifier(
            class_weight="balanced_subsample", n_jobs=-1, random_state=seed
        ),
        "hist_gradient_boosting": lambda: HistGradientBoostingClassifier(
            early_stopping=False, random_state=seed
        ),
        "isolation_forest": lambda: IsolationForest(n_jobs=-1, random_state=seed),
    }
    steps: list[tuple[str, Any]] = []
    if name == "logistic_regression":
        steps.append(("scale", StandardScaler()))
    steps.append(("model", estimators[name]()))
    return Pipeline(steps)


def param_grid(grid: dict[str, list[Any]]) -> list[dict[str, Any]]:
    """Expand ``{param: [values]}`` into a list of candidate dicts (one empty dict if no grid)."""
    keys = sorted(grid)
    combos = itertools.product(*(grid[k] for k in keys))
    return [dict(zip(keys, values, strict=True)) for values in combos]


def load_for_scoring(path: Path) -> Pipeline:
    """Load a saved Pipeline and make its predictions bit-for-bit reproducible.

    Forests add per-tree outputs across threads in a varying order (last-digit float noise),
    so prediction runs on one thread.
    """
    pipe = joblib.load(path)
    if "n_jobs" in pipe[-1].get_params():
        pipe[-1].set_params(n_jobs=1)
    return pipe


def anomaly_score(pipe: Pipeline, X: pd.DataFrame) -> np.ndarray:
    """Fraud score: probability of fraud, or for IsolationForest the negated
    ``score_samples`` (higher = more anomalous)."""
    if isinstance(pipe[-1], IsolationForest):
        return -pipe.score_samples(X)
    return pipe.predict_proba(X)[:, 1]


def evaluate(y: np.ndarray, scores: np.ndarray) -> dict[str, float]:
    """Threshold-free validation metrics, rounded for stable, readable output."""
    return {
        "pr_auc": round(float(average_precision_score(y, scores)), METRIC_DECIMALS),
        "roc_auc": round(float(roc_auc_score(y, scores)), METRIC_DECIMALS),
    }


def fit_candidate(
    name: str, params: dict[str, Any], X: pd.DataFrame, y: np.ndarray | None, seed: int
) -> Pipeline:
    pipe = build_pipeline(name, seed)
    pipe.set_params(**{f"model__{k}": v for k, v in params.items()})
    if name in UNSUPERVISED:
        pipe.fit(X)  # no labels
    else:
        pipe.fit(X, y)
    return pipe


def tune_model(
    name: str,
    grid: dict[str, list[Any]],
    train: pd.DataFrame,
    val: pd.DataFrame,
    features: list[str],
    seed: int,
) -> tuple[Pipeline, dict[str, Any], list[dict[str, Any]]]:
    """Fit every grid candidate on ``train``; return the best by validation PR-AUC.

    Ties keep the earlier candidate, so the choice is deterministic.
    """
    y_val = val[LABEL].to_numpy()
    best: tuple[float, Pipeline, dict[str, Any]] | None = None
    results = []
    for params in param_grid(grid):
        pipe = fit_candidate(name, params, train[features], train[LABEL].to_numpy(), seed)
        metrics = evaluate(y_val, anomaly_score(pipe, val[features]))
        results.append({"params": params, "validation": metrics})
        logger.info("%s %s -> validation %s", name, params, metrics)
        if best is None or metrics["pr_auc"] > best[0]:
            best = (metrics["pr_auc"], pipe, params)
    if best is None:
        raise ValueError(f"Empty grid for {name}")
    return best[1], best[2], results


def split_stats(df: pd.DataFrame) -> dict[str, Any]:
    rows, fraud = len(df), int(df[LABEL].sum())
    return {"rows": rows, "fraud_rows": fraud, "fraud_rate": round(fraud / rows, 8)}


def save_model(pipe: Pipeline, path: Path, max_mb: float) -> float:
    """Save with joblib and return the file size in MB; raise if it exceeds ``max_mb``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipe, path, compress=3)
    size_mb = path.stat().st_size / 1e6
    if size_mb >= max_mb:
        raise RuntimeError(f"{path.name} is {size_mb:.1f} MB, over the {max_mb} MB limit")
    return size_mb


def base_rates(config: dict[str, Any], loaded: dict[str, pd.DataFrame]) -> dict[str, Any]:
    """Per-split base rates. Train/validation come from loaded rows; test comes from the
    Phase 4 ``split_summary.json`` counts, so no test row is read here."""
    out: dict[str, Any] = {name: split_stats(df) for name, df in loaded.items()}
    summary_path = config["paths"]["split_summary"]
    summary = json.loads(Path(summary_path).read_text(encoding="utf-8"))["splits"]
    for name in MODELLING_SPLITS:
        if summary[name]["rows"] != out[name]["rows"]:
            raise RuntimeError(f"{name} rows differ from split_summary.json; rerun make features")
    test = summary["test"]
    out["test"] = {
        "rows": test["rows"],
        "fraud_rows": test["fraud_rows"],
        "fraud_rate": round(test["fraud_rate"], 8),
        "source": "split_summary.json (counts only; test rows not loaded)",
    }
    out["test_to_train_rate_ratio"] = round(
        out["test"]["fraud_rate"] / out["train"]["fraud_rate"], 4
    )
    return out


def run(config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Train all models, pick the best, measure leakage on set B, write models and metrics."""
    config = config or load_config()
    paths, train_cfg = config["paths"], config["training"]
    seed = int(config["project"]["random_seed"])
    ratio = int(train_cfg["negative_to_positive_ratio"])
    max_mb = float(train_cfg["max_model_mb"])
    models_dir = Path(paths["models_dir"])

    feats_a, feats_b = model_features("A", config), model_features("B", config)
    data_a = load_splits(paths["features_a"], feats_a, MODELLING_SPLITS)
    train_full = data_a[data_a["split"] == "train"]
    val_a = data_a[data_a["split"] == "validation"].sort_values(SORT_KEYS, kind="mergesort")
    train_a = downsample_negatives(train_full, ratio, seed)
    rates = base_rates(config, {"train": train_full, "validation": val_a})
    logger.info("Train after downsampling: %s", split_stats(train_a))

    results: dict[str, Any] = {"A": {}, "B": {}}
    for name in (*SUPERVISED, *UNSUPERVISED):
        # IsolationForest sees all train rows without labels: downsampling uses labels.
        fit_rows = train_full if name in UNSUPERVISED else train_a
        pipe, params, grid_results = tune_model(
            name, train_cfg["grids"][name], fit_rows, val_a, feats_a, seed
        )
        size = save_model(pipe, models_dir / f"A_{name}.joblib", max_mb)
        best = next(r for r in grid_results if r["params"] == params)
        results["A"][name] = {
            "validation": best["validation"],
            "params": params,
            "grid": grid_results,
            "training_rows": len(fit_rows),
            "training_fraud_rows": int(fit_rows[LABEL].sum()),
            "uses_labels": name not in UNSUPERVISED,
            "model_file": f"A_{name}.joblib",
            "model_mb": round(size, 1),
        }

    candidates = [n for n in (*SUPERVISED, *UNSUPERVISED) if n != "dummy"]
    best_name = max(candidates, key=lambda n: results["A"][n]["validation"]["pr_auc"])
    best_params = results["A"][best_name]["params"]
    logger.info("Best on A by validation PR-AUC: %s %s", best_name, best_params)

    # Leakage check: same model and hyperparameters, same rows, leaky set B inputs.
    data_b = load_splits(paths["features_b"], feats_b, MODELLING_SPLITS)
    train_b_full = data_b[data_b["split"] == "train"]
    val_b = data_b[data_b["split"] == "validation"].sort_values(SORT_KEYS, kind="mergesort")
    fit_b = (
        train_b_full
        if best_name in UNSUPERVISED
        else downsample_negatives(train_b_full, ratio, seed)
    )
    fit_a = train_full if best_name in UNSUPERVISED else train_a
    if not fit_b[SORT_KEYS].reset_index(drop=True).equals(fit_a[SORT_KEYS].reset_index(drop=True)):
        raise RuntimeError("Set B training rows differ from set A; leakage comparison invalid")
    pipe_b = fit_candidate(best_name, best_params, fit_b[feats_b], fit_b[LABEL].to_numpy(), seed)
    val_b_metrics = evaluate(val_b[LABEL].to_numpy(), anomaly_score(pipe_b, val_b[feats_b]))
    size_b = save_model(pipe_b, models_dir / f"B_{best_name}.joblib", max_mb)
    results["B"][best_name] = {
        "validation": val_b_metrics,
        "params": best_params,
        "training_rows": len(fit_b),
        "training_fraud_rows": int(fit_b[LABEL].sum()),
        "uses_labels": best_name not in UNSUPERVISED,
        "model_file": f"B_{best_name}.joblib",
        "model_mb": round(size_b, 1),
    }
    pr_a = results["A"][best_name]["validation"]["pr_auc"]
    metrics = {
        "phase": 5,
        "random_seed": seed,
        "selection_metric": "validation PR-AUC (average precision)",
        "test_split_used": False,
        "feature_sets": {"A": feats_a, "B": feats_b},
        "excluded_features": list(train_cfg.get("excluded_features", [])),
        "downsampling": {
            "applies_to": "train",
            "negative_to_positive_ratio": ratio,
            "rows": len(train_a),
            "fraud_rows": int(train_a[LABEL].sum()),
            "normal_rows": int((train_a[LABEL] == 0).sum()),
        },
        "splits": rates,
        "models": results,
        "best_model": {"feature_set": "A", "name": best_name, "params": best_params},
        "leakage": {
            "model": best_name,
            "validation_pr_auc_A": pr_a,
            "validation_pr_auc_B": val_b_metrics["pr_auc"],
            "pr_auc_gain_B_minus_A": round(val_b_metrics["pr_auc"] - pr_a, METRIC_DECIMALS),
        },
    }
    metrics_path = Path(paths["metrics"])
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    logger.info("Wrote %s", metrics_path)
    return metrics


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run()


if __name__ == "__main__":
    main()
