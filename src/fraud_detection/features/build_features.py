"""Build leak-free feature sets A and B from the clean Parquet, with a chronological split.

Run with ``make features`` or ``python -m fraud_detection.features.build_features``.

- Feature set A (deployable): amount, time, type and account-history features. History
  features use PySpark window functions over strictly earlier steps only.
- Feature set B (leaky, for measuring leakage only): A + balance-error and raw balance columns.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import pandas as pd
from pyspark.sql import Column, DataFrame, Window
from pyspark.sql import functions as F

from fraud_detection.config import load_config
from fraud_detection.etl.spark_session import get_spark

logger = logging.getLogger(__name__)

BALANCE_COLUMNS = ["old_balance_orig", "new_balance_orig", "old_balance_dest", "new_balance_dest"]
FORBIDDEN_IN_A = [*BALANCE_COLUMNS, "is_flagged_fraud", "error_balance_orig", "error_balance_dest"]

HISTORY_FEATURES = [
    "dest_txn_count_before",
    "dest_amount_mean_before",
    "amount_vs_dest_mean",
    "dest_unique_senders_before",
    "orig_txn_count_before",
    "orig_amount_mean_before",
    "amount_vs_orig_mean",
    "orig_unique_dests_before",
]
FEATURES_A = [
    "log_amount",
    "hour_of_day",
    "day",
    "type_TRANSFER",
    "type_CASH_OUT",
    "is_round_amount",
    *HISTORY_FEATURES,
]
FEATURES_B = [*FEATURES_A, "error_balance_orig", "error_balance_dest", *BALANCE_COLUMNS]

# Kept next to the features for splitting, evaluation and explaining flags; never model inputs.
META_COLUMNS = ["step", "type", "amount", "name_orig", "name_dest", "is_fraud"]
SPLITS = ("train", "validation", "test")


def past_window(key: str) -> Window:
    """All rows of the same account in strictly earlier steps (same-step rows excluded)."""
    return Window.partitionBy(key).orderBy("step").rangeBetween(Window.unboundedPreceding, -1)


def add_history_features(df: DataFrame, key: str, counterpart: str, prefix: str) -> DataFrame:
    """Add count, mean amount, amount ratio and distinct-counterpart history for ``key``.

    ``key`` is the account the history is about (e.g. ``name_dest``), ``counterpart`` the other
    side (e.g. ``name_orig``). Only rows in earlier steps contribute, so no future information
    reaches a row. Accounts with no history get count 0, mean 0 and ratio 0.
    """
    past = past_window(key)
    # A counterpart is "new" on the row of its first contact with this account; summing that
    # flag over earlier steps counts distinct counterparts (countDistinct is not allowed over
    # window frames, and collect_set would grow quadratically).
    first_contact = Window.partitionBy(key, counterpart).orderBy("step")
    unique_name = {"dest": "dest_unique_senders_before", "orig": "orig_unique_dests_before"}[prefix]
    mean_col = F.col(f"{prefix}_amount_mean_before")
    return (
        df.withColumn("__first", (F.row_number().over(first_contact) == 1).cast("int"))
        .withColumn(f"{prefix}_txn_count_before", F.count(F.lit(1)).over(past).cast("int"))
        .withColumn(
            f"{prefix}_amount_mean_before", F.coalesce(F.avg("amount").over(past), F.lit(0.0))
        )
        .withColumn(
            f"amount_vs_{prefix}_mean",
            F.when(mean_col > 0, F.col("amount") / mean_col).otherwise(F.lit(0.0)),
        )
        .withColumn(unique_name, F.coalesce(F.sum("__first").over(past), F.lit(0)).cast("int"))
        .drop("__first")
    )


def is_round(amount: Column, unit: float) -> Column:
    """1 if a positive amount is a whole multiple of ``unit`` (to the cent), else 0."""
    remainder = F.abs(amount - F.round(amount / unit) * unit)
    return ((amount > 0) & (remainder < 0.005)).cast("int")


def build_feature_frame(clean: DataFrame, config: dict[str, Any]) -> DataFrame:
    """Compute every feature (A and B) on the in-scope rows, plus the meta columns."""
    feat_cfg = config["features"]
    # History is computed over all transaction types (what a bank knows at decision time),
    # then rows are restricted to the modelled types.
    with_history = add_history_features(clean, "name_dest", "name_orig", "dest")
    with_history = add_history_features(with_history, "name_orig", "name_dest", "orig")
    scoped = with_history.filter(F.col("type").isin(feat_cfg["scope_types"]))
    return (
        scoped.withColumn("log_amount", F.log1p("amount"))
        .withColumn("type_TRANSFER", (F.col("type") == "TRANSFER").cast("int"))
        .withColumn("type_CASH_OUT", (F.col("type") == "CASH_OUT").cast("int"))
        .withColumn("is_round_amount", is_round(F.col("amount"), feat_cfg["round_amount_unit"]))
        .withColumn(
            "error_balance_orig",
            F.col("new_balance_orig") + F.col("amount") - F.col("old_balance_orig"),
        )
        .withColumn(
            "error_balance_dest",
            F.col("old_balance_dest") + F.col("amount") - F.col("new_balance_dest"),
        )
    )


def split_boundaries(rows_per_step: pd.Series, config: dict[str, Any]) -> tuple[int, int]:
    """Last step of train and of validation, so splits hold ~70/15/15 % of rows by time.

    Whole steps go to one split: transactions in the same hour are never separated.
    """
    split = config["split"]
    counts = rows_per_step.sort_index()
    cum = counts.cumsum() / counts.sum()
    train_end = int(cum.index[(cum >= split["train"]).argmax()])
    val_end = int(cum.index[(cum >= split["train"] + split["validation"]).argmax()])
    if not train_end < val_end < int(counts.index.max()):
        raise ValueError(f"Degenerate split boundaries: train_end={train_end}, val_end={val_end}")
    return train_end, val_end


def assign_split(df: DataFrame, train_end: int, val_end: int) -> DataFrame:
    """Add the ``split`` column from the step boundaries."""
    return df.withColumn(
        "split",
        F.when(F.col("step") <= train_end, "train")
        .when(F.col("step") <= val_end, "validation")
        .otherwise("test"),
    )


def split_summary(df: DataFrame) -> pd.DataFrame:
    """Rows, fraud rows, fraud rate and step range per split."""
    rows = (
        df.groupBy("split")
        .agg(
            F.count(F.lit(1)).alias("rows"),
            F.sum("is_fraud").alias("fraud_rows"),
            F.min("step").alias("first_step"),
            F.max("step").alias("last_step"),
        )
        .collect()
    )
    out = pd.DataFrame([r.asDict() for r in rows]).set_index("split").reindex(list(SPLITS))
    out["fraud_rate_pct"] = 100 * out["fraud_rows"] / out["rows"]
    out["share_of_rows_pct"] = 100 * out["rows"] / out["rows"].sum()
    return out


def write_split_summary(
    summary: pd.DataFrame, train_end: int, val_end: int, path: Path
) -> dict[str, Any]:
    """Save per-split counts and fraud rates as JSON (lets later phases report base rates
    without reading any test rows)."""
    out: dict[str, Any] = {"train_end_step": train_end, "val_end_step": val_end, "splits": {}}
    for split, row in summary.iterrows():
        out["splits"][split] = {
            "rows": int(row["rows"]),
            "fraud_rows": int(row["fraud_rows"]),
            "fraud_rate": float(row["fraud_rows"]) / float(row["rows"]),
            "first_step": int(row["first_step"]),
            "last_step": int(row["last_step"]),
        }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    return out


def check_feature_sets() -> None:
    """Raise if feature set A contains a leaky column."""
    leaked = sorted(set(FEATURES_A) & set(FORBIDDEN_IN_A))
    if leaked:
        raise ValueError(f"Feature set A contains leaky columns: {leaked}")


def repeat_stats(clean: DataFrame) -> dict[str, float]:
    """How often origin and destination accounts appear more than once (all types)."""
    out: dict[str, float] = {}
    for col, name in [("name_orig", "orig"), ("name_dest", "dest")]:
        per_account = clean.groupBy(col).count()
        row = per_account.agg(
            F.count(F.lit(1)).alias("accounts"),
            F.sum(F.when(F.col("count") > 1, 1).otherwise(0)).alias("repeat_accounts"),
            F.max("count").alias("max_txns"),
        ).collect()[0]
        out[f"{name}_accounts"] = int(row["accounts"])
        out[f"{name}_repeat_accounts"] = int(row["repeat_accounts"])
        out[f"{name}_repeat_pct"] = 100.0 * row["repeat_accounts"] / row["accounts"]
        out[f"{name}_max_txns"] = int(row["max_txns"])
    return out


def run(config: dict[str, Any] | None = None, spark=None) -> dict[str, Any]:
    """Build and save features_A / features_B with a split column; return split stats."""
    config = config or load_config()
    paths = config["paths"]
    spark = spark or get_spark(config)
    check_feature_sets()

    clean = spark.read.parquet(str(paths["clean_parquet"]))
    repeats = repeat_stats(clean)
    logger.info("Account repeat stats: %s", repeats)

    features = build_feature_frame(clean, config).cache()
    rows_per_step = pd.Series(
        {r["step"]: r["count"] for r in features.groupBy("step").count().collect()}
    )
    train_end, val_end = split_boundaries(rows_per_step, config)
    features = assign_split(features, train_end, val_end)

    summary = split_summary(features)
    logger.info("Split boundaries: train <= %d < validation <= %d < test", train_end, val_end)
    logger.info("Split summary:\n%s", summary.to_string())
    if (summary["fraud_rows"].fillna(0) <= 0).any():
        raise RuntimeError(f"Every split must contain fraud cases:\n{summary}")

    cols_a = [*META_COLUMNS, *FEATURES_A, "split"]
    cols_b = [*META_COLUMNS, *FEATURES_B, "split"]
    features.select(*cols_a).write.mode("overwrite").parquet(str(paths["features_a"]))
    features.select(*cols_b).write.mode("overwrite").parquet(str(paths["features_b"]))
    features.unpersist()
    write_split_summary(summary, train_end, val_end, paths["split_summary"])
    logger.info(
        "Wrote %s, %s and %s", paths["features_a"], paths["features_b"], paths["split_summary"]
    )
    return {
        "train_end_step": train_end,
        "val_end_step": val_end,
        "split_summary": summary,
        "repeat_stats": repeats,
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run()


if __name__ == "__main__":
    main()
