"""Score new transactions: ``risk_score`` plus the top reasons for every row.

Usage: ``python -m fraud_detection.models.predict input.csv [--output scored.csv]``.

The input is a CSV (or DataFrame) in the raw PaySim schema; at least ``step, type, amount,
nameOrig, nameDest`` are needed (balances and labels are ignored). Features are built in
pandas (``features/pandas_features.py``, parity-tested against the Spark pipeline), so no
Spark or Java is needed. History features only see earlier rows of the same input.
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline

from fraud_detection.config import load_config
from fraud_detection.features.pandas_features import InvalidInputError, build_features_a
from fraud_detection.models import explain
from fraud_detection.models.train import anomaly_score, load_for_scoring

logger = logging.getLogger(__name__)

__all__ = ["InvalidInputError", "load_model", "score_transactions"]


def load_model(config: dict[str, Any] | None = None) -> Pipeline:
    """Load the best set A model named in ``reports/metrics.json``."""
    config = config or load_config()
    metrics = json.loads(Path(config["paths"]["metrics"]).read_text(encoding="utf-8"))
    entry = metrics["models"]["A"][metrics["best_model"]["name"]]
    return load_for_scoring(Path(config["paths"]["models_dir"]) / entry["model_file"])


def score_transactions(
    raw: pd.DataFrame, model: Pipeline | None = None, config: dict[str, Any] | None = None
) -> pd.DataFrame:
    """Return ``raw``'s valid rows (input order and columns kept) plus ``risk_score``,
    ``scored`` and ``reason_1..k``.

    Rows of types outside ``features.scope_types`` get ``risk_score`` 0 and ``scored`` False,
    with the reason stated. Rows with a missing key value or a negative amount are dropped;
    their count is in ``result.attrs["dropped_rows"]``. Raises :class:`InvalidInputError` if
    required columns are missing.
    """
    config = config or load_config()
    model = model if model is not None else load_model(config)
    k = int(config["evaluation"]["reasons_per_row"])
    features = list(model.feature_names_in_)

    feats, dropped = build_features_a(raw, config)
    result = raw.loc[feats.index].copy()
    result["risk_score"] = 0.0
    result["scored"] = feats["in_scope"].to_numpy()
    reasons = [[""] * k for _ in range(len(feats))]
    for i, t in enumerate(feats["type"].to_numpy()):
        if t not in config["features"]["scope_types"]:
            reasons[i][0] = f"Not scored: no fraud occurs in {t} transactions in the training data"

    in_scope = np.flatnonzero(feats["in_scope"].to_numpy())
    if len(in_scope):
        X = feats.iloc[in_scope][features]
        result.iloc[in_scope, result.columns.get_loc("risk_score")] = anomaly_score(model, X)
        values = explain.shap_values(explain.make_explainer(model), X)
        for pos, row_reasons in zip(
            in_scope, explain.top_reasons(values, feats.iloc[in_scope], features, k), strict=True
        ):
            reasons[pos] = row_reasons
    for j in range(k):
        result[f"reason_{j + 1}"] = [r[j] for r in reasons]
    result.attrs["dropped_rows"] = dropped
    return result


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Score a PaySim-format CSV.")
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, help="default: <input>_scored.csv")
    args = parser.parse_args(argv)
    output = args.output or args.input.with_name(f"{args.input.stem}_scored.csv")
    scored = score_transactions(pd.read_csv(args.input))
    scored.to_csv(output, index=False)
    logger.info(
        "Scored %d rows (%d in scope, %d dropped) -> %s",
        len(scored),
        int(scored["scored"].sum()),
        scored.attrs["dropped_rows"],
        output,
    )


if __name__ == "__main__":
    main()
