"""PySpark ETL: raw PaySim CSV -> validated, typed, clean Parquet + data-quality report.

Run with ``make etl`` or ``python -m fraud_detection.etl.etl_pipeline``.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pyspark import StorageLevel
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from fraud_detection.config import REPO_ROOT, load_config
from fraud_detection.data.download import read_header
from fraud_detection.etl.quality_checks import (
    RAW_SCHEMA,
    CheckResult,
    check_columns,
    hard_failure_condition,
    run_all_checks,
)
from fraud_detection.etl.spark_session import get_spark

logger = logging.getLogger(__name__)

SNAKE_CASE = {
    "step": "step",
    "type": "type",
    "amount": "amount",
    "nameOrig": "name_orig",
    "oldbalanceOrg": "old_balance_orig",
    "newbalanceOrig": "new_balance_orig",
    "nameDest": "name_dest",
    "oldbalanceDest": "old_balance_dest",
    "newbalanceDest": "new_balance_dest",
    "isFraud": "is_fraud",
    "isFlaggedFraud": "is_flagged_fraud",
}


def extract(spark: SparkSession, csv_path: Path, config: dict[str, Any]) -> DataFrame:
    """Read the raw CSV with the explicit schema after checking its header."""
    check_columns(read_header(csv_path), config["dataset"]["expected_columns"])
    return (
        spark.read.option("header", True)
        .option("mode", "PERMISSIVE")  # unparseable values become null and are caught by checks
        .schema(RAW_SCHEMA)
        .csv(str(csv_path))
    )


def transform(df: DataFrame, config: dict[str, Any]) -> DataFrame:
    """Drop hard failures, rename to snake_case and add time and merchant columns."""
    clean = df.filter(~hard_failure_condition(config))
    for old, new in SNAKE_CASE.items():
        clean = clean.withColumnRenamed(old, new)
    return (
        clean.withColumn("hour_of_day", (F.col("step") % 24).cast("int"))
        .withColumn("day", F.floor(F.col("step") / 24).cast("int"))
        .withColumn("is_merchant_dest", F.col("name_dest").startswith("M").cast("int"))
    )


def load(df: DataFrame, out_path: Path) -> None:
    """Write the clean data as Parquet, partitioned by transaction type."""
    df.write.mode("overwrite").partitionBy("type").parquet(str(out_path))
    logger.info("Wrote %s", out_path)


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def render_report(
    results: dict[str, Any], rows_in: int, rows_out: int, source: Path, output: Path
) -> str:
    """Build the Markdown data-quality report from check results."""
    dropped = rows_in - rows_out
    lines = [
        "# Data quality report",
        "",
        f"- Generated: {datetime.now(UTC).strftime('%Y-%m-%d %H:%M UTC')} by `make etl`",
        f"- Source: `{_rel(source)}`",
        f"- Output: `{_rel(output)}` (partitioned by `type`)",
        f"- Rows in: {rows_in:,} | rows out: {rows_out:,} | rows dropped: {dropped:,}",
        "",
        "## Checks",
        "",
        "| Check | Description | Rows affected | % of rows | Action taken |",
        "|---|---|---:|---:|---|",
    ]
    checks: list[CheckResult] = results["checks"]
    for c in checks:
        lines.append(
            f"| `{c.name}` | {c.description} | {c.rows_affected:,} | {c.pct:.4f} | {c.action} |"
        )
    lines += [
        "",
        "Schema checks (required columns present, explicit types) passed; the ETL stops with an",
        "error otherwise.",
        "",
        "## Label sanity: fraud by transaction type",
        "",
        "| Type | Rows | Fraud rows | Fraud % | isFlaggedFraud rows |",
        "|---|---:|---:|---:|---:|",
    ]
    for r in results["fraud_by_type"]:
        pct = 100.0 * r["fraud_rows"] / r["rows"] if r["rows"] else 0.0
        lines.append(
            f"| {r['type']} | {r['rows']:,} | {r['fraud_rows']:,} | {pct:.4f} | "
            f"{r['flagged_rows']:,} |"
        )
    fraud_types = [r["type"] for r in results["fraud_by_type"] if r["fraud_rows"] > 0]
    lines += ["", f"Fraud occurs in: {', '.join(fraud_types) if fraud_types else 'none'}.", ""]
    return "\n".join(lines)


def run_etl(
    config: dict[str, Any] | None = None, spark: SparkSession | None = None
) -> dict[str, Any]:
    """Run extract -> validate -> transform -> load and write the report."""
    config = config or load_config()
    paths = config["paths"]
    spark = spark or get_spark(config)

    raw = extract(spark, paths["raw_csv"], config).persist(StorageLevel.MEMORY_AND_DISK)
    try:
        results = run_all_checks(raw, config)
        rows_in = results["total_rows"]

        dropped = raw.filter(hard_failure_condition(config)).count()
        clean = transform(raw, config)
        load(clean, paths["clean_parquet"])
        rows_out = spark.read.parquet(str(paths["clean_parquet"])).count()
    finally:
        raw.unpersist()

    logger.info("Rows in %d, out %d, dropped %d", rows_in, rows_out, dropped)
    # rows_out is read back from the written Parquet; dropped is counted separately.
    if rows_in != rows_out + dropped:
        raise RuntimeError(
            f"Row count invariant broken: in={rows_in:,} != out={rows_out:,} + dropped={dropped:,}"
        )

    report_path: Path = paths["data_quality_report"]
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        render_report(results, rows_in, rows_out, paths["raw_csv"], paths["clean_parquet"]),
        encoding="utf-8",
    )
    logger.info("Wrote %s", report_path)
    return {"rows_in": rows_in, "rows_out": rows_out, "rows_dropped": dropped, **results}


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run_etl()


if __name__ == "__main__":
    main()
