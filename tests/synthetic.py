"""Small synthetic feature sets (A and B, all three splits) for fast modelling tests."""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from fraud_detection.config import load_config
from fraud_detection.features.build_features import FEATURES_B, FORBIDDEN_IN_A

SPLIT_SIZES = {"train": (300, 10), "validation": (120, 6), "test": (60, 30)}  # (rows, fraud)
FIRST_STEP = {"train": 1, "validation": 500, "test": 900}
TEST_FIRST_STEP = FIRST_STEP["test"]


def make_split(
    split: str, rows: int, fraud: int, first_step: int, seed: int, poison_test: bool = True
) -> pd.DataFrame:
    """Rows with weak signal (features shifted by +2 for fraud). With ``poison_test``, test rows
    get a null model input, so any test row reaching a model would fail the null check."""
    rng = np.random.default_rng(seed)
    y = np.zeros(rows, dtype=np.int32)
    y[rng.choice(rows, size=fraud, replace=False)] = 1
    df = pd.DataFrame(
        {
            "step": first_step + np.arange(rows, dtype=np.int32) // 10,
            "type": np.where(rng.random(rows) < 0.5, "TRANSFER", "CASH_OUT"),
            "amount": rng.uniform(1, 1e5, rows).round(2),
            "name_orig": [f"C{split}{i}" for i in range(rows)],
            "name_dest": [f"D{i % 17}" for i in range(rows)],
            "is_fraud": y,
        }
    )
    for col in FEATURES_B:
        df[col] = rng.normal(size=rows) + 2.0 * y
    df["day"] = (df["step"] // 24).astype(np.int32)
    df["split"] = split
    if split == "test" and poison_test:
        df["log_amount"] = np.nan
    return df


def build_project(
    out: Path, poison_test: bool = True, flip_test_labels: bool = False
) -> dict[str, Any]:
    """Write features A/B and split_summary.json under ``out``; return a config pointing there
    (all outputs also under ``out``) with tiny model grids."""
    frames = []
    for i, (split, (n, f)) in enumerate(SPLIT_SIZES.items()):
        df = make_split(split, n, f, FIRST_STEP[split], seed=i, poison_test=poison_test)
        if split == "test" and flip_test_labels:
            df["is_fraud"] = 1 - df["is_fraud"]
        frames.append(df)
    full = pd.concat(frames, ignore_index=True)
    for name, cols in [("features_a", "A"), ("features_b", "B")]:
        keep = [c for c in full.columns if cols == "B" or c not in FORBIDDEN_IN_A]
        d = out / f"{name}.parquet"
        d.mkdir(parents=True)
        pq.write_table(pa.Table.from_pandas(full[keep], preserve_index=False), d / "part-0.parquet")
    splits = {}
    for split, df in full.groupby("split"):
        splits[split] = {
            "rows": len(df),
            "fraud_rows": int(df["is_fraud"].sum()),
            "fraud_rate": float(df["is_fraud"].mean()),
            "first_step": int(df["step"].min()),
            "last_step": int(df["step"].max()),
        }
    summary = {"train_end_step": splits["train"]["last_step"], "splits": splits}
    (out / "split_summary.json").write_text(json.dumps(summary))

    config = load_config()
    config["paths"].update(
        features_a=out / "features_a.parquet",
        features_b=out / "features_b.parquet",
        split_summary=out / "split_summary.json",
        models_dir=out / "models",
        metrics=out / "metrics.json",
        reports_dir=out,
        figures_dir=out / "figures",
        leakage_report=out / "leakage_report.md",
        top_flagged=out / "top_flagged.csv",
        threshold_curve=out / "threshold_curve.csv",
        model_card=out / "models" / "model_card.md",
    )
    config["training"]["negative_to_positive_ratio"] = 5
    config["training"]["grids"] = {
        "dummy": {},
        "logistic_regression": {"C": [0.1, 1.0]},
        "random_forest": {"n_estimators": [10], "max_depth": [3]},
        "hist_gradient_boosting": {"max_iter": [10], "max_leaf_nodes": [7]},
        "isolation_forest": {"n_estimators": [10]},
    }
    config["evaluation"].update(shap_sample_size=50, top_flagged=5, permutation_repeats=2)
    return config
