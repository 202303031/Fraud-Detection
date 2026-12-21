"""End-to-end ETL on the fixture file, written to a temporary directory."""

from pathlib import Path
from typing import Any

import pandas as pd
import pytest
from pyspark.sql import SparkSession

from fraud_detection.config import load_config
from fraud_detection.etl.etl_pipeline import SNAKE_CASE, run_etl


@pytest.fixture(scope="module")
def etl_run(
    spark: SparkSession, fixture_csv: Path, tmp_path_factory: pytest.TempPathFactory
) -> tuple[dict[str, Any], dict[str, Any]]:
    out = tmp_path_factory.mktemp("etl")
    config = load_config()
    config["paths"]["raw_csv"] = fixture_csv
    config["paths"]["clean_parquet"] = out / "clean.parquet"
    config["paths"]["data_quality_report"] = out / "data_quality_report.md"
    return config, run_etl(config, spark)


def test_row_counts_balance(etl_run: tuple, fixture_pdf: pd.DataFrame) -> None:
    _, result = etl_run
    assert result["rows_in"] == len(fixture_pdf)
    assert result["rows_dropped"] == 0
    assert result["rows_in"] == result["rows_out"] + result["rows_dropped"]


def test_output_is_partitioned_by_type(etl_run: tuple, fixture_pdf: pd.DataFrame) -> None:
    config, _ = etl_run
    parts = {p.name for p in config["paths"]["clean_parquet"].iterdir() if p.is_dir()}
    assert parts == {f"type={t}" for t in fixture_pdf["type"].unique()}


def test_output_columns_and_derived_values(spark: SparkSession, etl_run: tuple) -> None:
    config, _ = etl_run
    df = spark.read.parquet(str(config["paths"]["clean_parquet"]))
    expected = set(SNAKE_CASE.values()) | {"hour_of_day", "day", "is_merchant_dest"}
    assert set(df.columns) == expected
    for r in df.select("step", "hour_of_day", "day", "name_dest", "is_merchant_dest").collect():
        assert r["hour_of_day"] == r["step"] % 24
        assert r["day"] == r["step"] // 24
        assert r["is_merchant_dest"] == int(r["name_dest"].startswith("M"))


def test_report_written_with_real_numbers(etl_run: tuple, fixture_pdf: pd.DataFrame) -> None:
    config, _ = etl_run
    report = config["paths"]["data_quality_report"].read_text()
    assert "| Check | Description | Rows affected | % of rows | Action taken |" in report
    assert f"Rows in: {len(fixture_pdf):,}" in report
    assert "`balance_mismatch_orig`" in report
    assert "Fraud occurs in: CASH_OUT, TRANSFER." in report
