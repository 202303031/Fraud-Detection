"""Data-quality checks on the raw PaySim DataFrame (original column names).

Row-level checks are expressed as boolean Spark columns ("this row violates the check"), so
all of them are counted in a single aggregation pass over the data.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pyspark.sql import Column, DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import (
    DoubleType,
    IntegerType,
    StringType,
    StructField,
    StructType,
)

logger = logging.getLogger(__name__)

RAW_SCHEMA = StructType(
    [
        StructField("step", IntegerType(), True),
        StructField("type", StringType(), True),
        StructField("amount", DoubleType(), True),
        StructField("nameOrig", StringType(), True),
        StructField("oldbalanceOrg", DoubleType(), True),
        StructField("newbalanceOrig", DoubleType(), True),
        StructField("nameDest", StringType(), True),
        StructField("oldbalanceDest", DoubleType(), True),
        StructField("newbalanceDest", DoubleType(), True),
        StructField("isFraud", IntegerType(), True),
        StructField("isFlaggedFraud", IntegerType(), True),
    ]
)

DROP = "dropped"
REPORT = "reported only"


@dataclass(frozen=True)
class CheckResult:
    """Outcome of one data-quality check."""

    name: str
    description: str
    rows_affected: int
    total_rows: int
    action: str

    @property
    def pct(self) -> float:
        return 100.0 * self.rows_affected / self.total_rows if self.total_rows else 0.0


@dataclass(frozen=True)
class RowCheck:
    """A row-level check: ``condition(config)`` is True for rows that violate it."""

    name: str
    description: str
    condition: Callable[[dict[str, Any]], Column]
    hard: bool  # hard failures are dropped in the transform step


def _null_key_columns(config: dict[str, Any]) -> Column:
    cols = config["quality"]["key_columns"]
    cond = F.lit(False)
    for c in cols:
        cond = cond | F.col(c).isNull()
    return cond


def _negative_amount(config: dict[str, Any]) -> Column:
    return F.col("amount") < 0


def _unknown_type(config: dict[str, Any]) -> Column:
    return F.col("type").isNotNull() & ~F.col("type").isin(config["dataset"]["transaction_types"])


def _step_out_of_range(config: dict[str, Any]) -> Column:
    return F.col("step").isNotNull() & ~F.col("step").between(1, config["dataset"]["max_step"])


def _null_balance(config: dict[str, Any]) -> Column:
    cols = ["oldbalanceOrg", "newbalanceOrig", "oldbalanceDest", "newbalanceDest"]
    cond = F.lit(False)
    for c in cols:
        cond = cond | F.col(c).isNull()
    return cond


def _balance_mismatch_orig(config: dict[str, Any]) -> Column:
    tol = config["quality"]["balance_tolerance"]
    diff = F.col("oldbalanceOrg") - F.col("amount") - F.col("newbalanceOrig")
    return F.abs(diff) > tol


def _zero_balance_orig(config: dict[str, Any]) -> Column:
    return (F.col("amount") > 0) & (F.col("oldbalanceOrg") == 0) & (F.col("newbalanceOrig") == 0)


def _merchant_dest_no_balance(config: dict[str, Any]) -> Column:
    return (
        F.col("nameDest").startswith("M")
        & (F.col("oldbalanceDest") == 0)
        & (F.col("newbalanceDest") == 0)
    )


def _merchant_dest_with_balance(config: dict[str, Any]) -> Column:
    return F.col("nameDest").startswith("M") & (
        (F.col("oldbalanceDest") != 0) | (F.col("newbalanceDest") != 0)
    )


ROW_CHECKS: list[RowCheck] = [
    RowCheck(
        "null_key_columns",
        "Null (or unparseable) value in a key column",
        _null_key_columns,
        hard=True,
    ),
    RowCheck("negative_amount", "amount < 0", _negative_amount, hard=True),
    RowCheck("unknown_type", "type not one of the 5 known values", _unknown_type, hard=False),
    RowCheck("step_out_of_range", "step outside 1..max_step", _step_out_of_range, hard=False),
    RowCheck("null_balance", "Null (or unparseable) balance value", _null_balance, hard=False),
    RowCheck(
        "balance_mismatch_orig",
        "oldbalanceOrg - amount != newbalanceOrig (beyond tolerance)",
        _balance_mismatch_orig,
        hard=False,
    ),
    RowCheck(
        "zero_balance_orig",
        "amount > 0 but both origin balances are 0",
        _zero_balance_orig,
        hard=False,
    ),
    RowCheck(
        "merchant_dest_no_balance",
        "Merchant destination (nameDest starts with M) with both balances 0",
        _merchant_dest_no_balance,
        hard=False,
    ),
    RowCheck(
        "merchant_dest_with_balance",
        "Merchant destination with a non-zero balance (expected 0)",
        _merchant_dest_with_balance,
        hard=False,
    ),
]


def check_columns(columns: list[str], expected: list[str]) -> None:
    """Raise ValueError if required columns are missing or the order differs."""
    missing = [c for c in expected if c not in columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    if columns != expected:
        raise ValueError(f"Column order differs from the expected schema: {columns}")


def check_types(df: DataFrame) -> None:
    """Raise ValueError if the DataFrame schema differs from RAW_SCHEMA."""
    actual = [(f.name, f.dataType) for f in df.schema.fields]
    expected = [(f.name, f.dataType) for f in RAW_SCHEMA.fields]
    if actual != expected:
        raise ValueError(f"Schema mismatch.\n  expected: {expected}\n  found:    {actual}")


def hard_failure_condition(config: dict[str, Any]) -> Column:
    """True for rows that fail any hard check and must be dropped."""
    cond = F.lit(False)
    for check in ROW_CHECKS:
        if check.hard:
            cond = cond | check.condition(config)
    # A null result can only come from a missing value, which is itself a hard failure.
    return F.coalesce(cond, F.lit(True))


def run_row_checks(df: DataFrame, config: dict[str, Any]) -> tuple[int, list[CheckResult]]:
    """Count rows violating each row-level check in one pass. Returns (total_rows, results)."""
    aggs = [F.count(F.lit(1)).alias("__total")]
    for check in ROW_CHECKS:
        cond = F.coalesce(check.condition(config), F.lit(False))
        aggs.append(F.sum(F.when(cond, 1).otherwise(0)).alias(check.name))
    row = df.agg(*aggs).collect()[0]
    total = int(row["__total"])
    results = [
        CheckResult(
            check.name,
            check.description,
            int(row[check.name] or 0),
            total,
            DROP if check.hard else REPORT,
        )
        for check in ROW_CHECKS
    ]
    return total, results


def count_duplicates(df: DataFrame) -> int:
    """Number of rows that are exact copies of an earlier row."""
    return df.count() - df.dropDuplicates().count()


def fraud_by_type(df: DataFrame) -> list[dict[str, Any]]:
    """Rows, fraud rows and flagged rows per transaction type, sorted by type."""
    rows = (
        df.groupBy("type")
        .agg(
            F.count(F.lit(1)).alias("rows"),
            F.sum("isFraud").alias("fraud_rows"),
            F.sum("isFlaggedFraud").alias("flagged_rows"),
        )
        .orderBy("type")
        .collect()
    )
    return [
        {
            "type": r["type"],
            "rows": int(r["rows"]),
            "fraud_rows": int(r["fraud_rows"] or 0),
            "flagged_rows": int(r["flagged_rows"] or 0),
        }
        for r in rows
    ]


def run_all_checks(df: DataFrame, config: dict[str, Any]) -> dict[str, Any]:
    """Run every check on a raw DataFrame and return a results bundle for the report."""
    check_types(df)
    total, results = run_row_checks(df, config)
    duplicates = count_duplicates(df)
    results.append(CheckResult("duplicate_rows", "Exact duplicate rows", duplicates, total, REPORT))
    by_type = fraud_by_type(df)
    for r in results:
        logger.info(
            "check %-28s %10d rows (%.4f%%) -> %s", r.name, r.rows_affected, r.pct, r.action
        )
    return {"total_rows": total, "checks": results, "fraud_by_type": by_type}
