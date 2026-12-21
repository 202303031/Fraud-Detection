"""Each quality check on the fixture file, compared with an independent pandas count."""

from pathlib import Path
from typing import Any

import pandas as pd
import pytest
from pyspark.sql import DataFrame, SparkSession

from fraud_detection.config import load_config
from fraud_detection.etl import quality_checks as qc


@pytest.fixture(scope="module")
def config() -> dict[str, Any]:
    return load_config()


@pytest.fixture(scope="module")
def raw(spark: SparkSession, fixture_csv: Path) -> DataFrame:
    return spark.read.option("header", True).schema(qc.RAW_SCHEMA).csv(str(fixture_csv))


@pytest.fixture(scope="module")
def results(raw: DataFrame, config: dict[str, Any]) -> dict[str, qc.CheckResult]:
    bundle = qc.run_all_checks(raw, config)
    return {c.name: c for c in bundle["checks"]}


def affected(results: dict[str, qc.CheckResult], name: str) -> int:
    return results[name].rows_affected


def test_required_columns_present(fixture_csv: Path, config: dict[str, Any]) -> None:
    header = fixture_csv.read_text().splitlines()[0].split(",")
    qc.check_columns(header, config["dataset"]["expected_columns"])


def test_check_columns_rejects_missing_column(config: dict[str, Any]) -> None:
    expected = config["dataset"]["expected_columns"]
    with pytest.raises(ValueError, match="Missing required columns"):
        qc.check_columns([c for c in expected if c != "amount"], expected)


def test_check_columns_rejects_reordered_columns(config: dict[str, Any]) -> None:
    expected = config["dataset"]["expected_columns"]
    with pytest.raises(ValueError, match="Column order differs"):
        qc.check_columns([expected[1], expected[0], *expected[2:]], expected)


def test_types_match_explicit_schema(raw: DataFrame) -> None:
    qc.check_types(raw)


def test_check_types_rejects_wrong_type(raw: DataFrame) -> None:
    with pytest.raises(ValueError, match="Schema mismatch"):
        qc.check_types(raw.withColumn("amount", raw["amount"].cast("string")))


def test_every_check_reports_total_and_pct(
    results: dict[str, qc.CheckResult], fixture_pdf: pd.DataFrame
) -> None:
    for r in results.values():
        assert r.total_rows == len(fixture_pdf)
        assert r.pct == pytest.approx(100 * r.rows_affected / len(fixture_pdf))


def test_hard_checks_pass_on_fixture(results: dict[str, qc.CheckResult]) -> None:
    assert affected(results, "null_key_columns") == 0
    assert affected(results, "negative_amount") == 0
    assert affected(results, "unknown_type") == 0
    assert affected(results, "step_out_of_range") == 0
    assert affected(results, "null_balance") == 0


def test_balance_mismatch_orig(
    results: dict[str, qc.CheckResult], fixture_pdf: pd.DataFrame, config: dict[str, Any]
) -> None:
    d = fixture_pdf
    tol = config["quality"]["balance_tolerance"]
    expected = int(((d.oldbalanceOrg - d.amount - d.newbalanceOrig).abs() > tol).sum())
    assert expected > 0
    assert affected(results, "balance_mismatch_orig") == expected


def test_zero_balance_orig(results: dict[str, qc.CheckResult], fixture_pdf: pd.DataFrame) -> None:
    d = fixture_pdf
    expected = int(((d.amount > 0) & (d.oldbalanceOrg == 0) & (d.newbalanceOrig == 0)).sum())
    assert expected > 0
    assert affected(results, "zero_balance_orig") == expected


def test_merchant_dest_balances(
    results: dict[str, qc.CheckResult], fixture_pdf: pd.DataFrame
) -> None:
    d = fixture_pdf
    merchant = d.nameDest.str.startswith("M")
    zero = (d.oldbalanceDest == 0) & (d.newbalanceDest == 0)
    assert int((merchant & zero).sum()) > 0
    assert affected(results, "merchant_dest_no_balance") == int((merchant & zero).sum())
    assert affected(results, "merchant_dest_with_balance") == int((merchant & ~zero).sum())


def test_duplicate_rows(results: dict[str, qc.CheckResult], fixture_pdf: pd.DataFrame) -> None:
    expected = int(fixture_pdf.duplicated().sum())
    assert expected > 0
    assert affected(results, "duplicate_rows") == expected


def test_fraud_by_type(raw: DataFrame, config: dict[str, Any], fixture_pdf: pd.DataFrame) -> None:
    by_type = {r["type"]: r for r in qc.fraud_by_type(raw)}
    expected = fixture_pdf.groupby("type")["isFraud"].agg(["size", "sum"])
    for tx_type, row in expected.iterrows():
        assert by_type[tx_type]["rows"] == row["size"]
        assert by_type[tx_type]["fraud_rows"] == row["sum"]
    fraud_types = {t for t, r in by_type.items() if r["fraud_rows"] > 0}
    assert fraud_types <= {"TRANSFER", "CASH_OUT"}


BAD_ROWS = [
    # step, type, amount, nameOrig, oldOrg, newOrig, nameDest, oldDest, newDest, isFraud, flagged
    (5, "PAYMENT", None, "C1", 10.0, 10.0, "M1", 0.0, 0.0, 0, 0),  # null amount
    (5, "PAYMENT", -1.0, "C2", 10.0, 11.0, "M2", 0.0, 0.0, 0, 0),  # negative amount
    (5, "TRANSFER", 1.0, None, 10.0, 9.0, "C3", 0.0, 1.0, 0, 0),  # null nameOrig
    (5, "BOGUS", 1.0, "C4", 10.0, 9.0, "C5", 0.0, 1.0, 0, 0),  # unknown type
    (999, "PAYMENT", 1.0, "C6", 10.0, 9.0, "M7", 0.0, 0.0, 0, 0),  # step out of range
    (5, "CASH_OUT", 1.0, "C8", None, 9.0, "C9", 0.0, 1.0, 0, 0),  # null balance
]


@pytest.fixture(scope="module")
def with_bad_rows(
    spark: SparkSession, raw: DataFrame, config: dict[str, Any]
) -> dict[str, qc.CheckResult]:
    bad = spark.createDataFrame(BAD_ROWS, schema=qc.RAW_SCHEMA)
    _, res = qc.run_row_checks(raw.unionByName(bad), config)
    return {c.name: c for c in res}


@pytest.mark.parametrize(
    ("check", "expected"),
    [
        ("null_key_columns", 2),
        ("negative_amount", 1),
        ("unknown_type", 1),
        ("step_out_of_range", 1),
        ("null_balance", 1),
    ],
)
def test_injected_failures_are_counted(
    with_bad_rows: dict[str, qc.CheckResult], check: str, expected: int
) -> None:
    assert with_bad_rows[check].rows_affected == expected


def test_hard_failure_condition_selects_only_hard_failures(
    spark: SparkSession, raw: DataFrame, config: dict[str, Any]
) -> None:
    bad = spark.createDataFrame(BAD_ROWS, schema=qc.RAW_SCHEMA)
    combined = raw.unionByName(bad)
    dropped = combined.filter(qc.hard_failure_condition(config)).collect()
    assert sorted(r["nameOrig"] or "<null>" for r in dropped) == ["<null>", "C1", "C2"]
