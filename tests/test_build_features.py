"""Feature engineering: no future information, no leaky columns in set A, chronological split."""

import json
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from fraud_detection.config import load_config
from fraud_detection.etl.etl_pipeline import run_etl
from fraud_detection.features import build_features as bf

COLS = ["tx", "step", "type", "amount", "name_orig", "name_dest"]
# Destination D1 receives at steps 1, 1, 2, 5 (two senders repeat); D2 once at step 3.
BASE = [
    (1, 1, "TRANSFER", 100.0, "A", "D1"),
    (2, 1, "CASH_OUT", 300.0, "B", "D1"),
    (3, 2, "TRANSFER", 200.0, "A", "D1"),
    (4, 3, "TRANSFER", 50.0, "C", "D2"),
    (5, 5, "CASH_OUT", 600.0, "C", "D1"),
]


def history(spark: SparkSession, rows: list[tuple]) -> DataFrame:
    df = spark.createDataFrame(rows, COLS)
    df = bf.add_history_features(df, "name_dest", "name_orig", "dest")
    return bf.add_history_features(df, "name_orig", "name_dest", "orig")


def as_dict(df: DataFrame) -> dict[int, dict[str, Any]]:
    return {r["tx"]: r.asDict() for r in df.collect()}


def test_dest_history_values(spark: SparkSession) -> None:
    got = as_dict(history(spark, BASE))
    # Same-step rows (tx 1 and 2, both step 1) must not see each other.
    assert [got[t]["dest_txn_count_before"] for t in (1, 2, 3, 5)] == [0, 0, 2, 3]
    assert got[3]["dest_amount_mean_before"] == pytest.approx(200.0)  # (100 + 300) / 2
    assert got[5]["dest_amount_mean_before"] == pytest.approx(200.0)  # (100 + 300 + 200) / 3
    assert got[5]["amount_vs_dest_mean"] == pytest.approx(3.0)
    assert got[1]["amount_vs_dest_mean"] == 0.0  # no history
    # Distinct senders before: step 2 sees {A, B}; step 5 sees {A, B} (A repeated).
    assert [got[t]["dest_unique_senders_before"] for t in (1, 3, 5)] == [0, 2, 2]


def test_orig_history_values(spark: SparkSession) -> None:
    got = as_dict(history(spark, BASE))
    assert got[3]["orig_txn_count_before"] == 1  # A sent tx 1 at step 1
    assert got[3]["orig_amount_mean_before"] == pytest.approx(100.0)
    assert got[5]["orig_txn_count_before"] == 1  # C sent tx 4 at step 3
    assert got[5]["orig_unique_dests_before"] == 1  # only D2 before


def test_window_features_use_only_earlier_steps(spark: SparkSession) -> None:
    """Adding or changing transactions at later steps never changes earlier rows' features."""
    before = as_dict(history(spark, BASE))
    perturbed = [
        *[(tx, s, t, a * (10 if s >= 3 else 1), o, d) for tx, s, t, a, o, d in BASE],
        (6, 3, "TRANSFER", 9_999.0, "Z", "D1"),  # new rows at and after step 3
        (7, 9, "CASH_OUT", 1.0, "A", "D1"),
        (8, 9, "TRANSFER", 5.0, "B", "D2"),
    ]
    after = as_dict(history(spark, perturbed))
    features = bf.HISTORY_FEATURES
    for tx in (1, 2, 3):  # rows at steps 1-2 only have history from steps < 3
        assert {f: after[tx][f] for f in features} == {f: before[tx][f] for f in features}
    # Row 5 (step 5) does see the changed/new step-3 row, proving the test is sensitive.
    assert after[5]["dest_txn_count_before"] == before[5]["dest_txn_count_before"] + 1


@pytest.mark.parametrize(
    ("amount", "expected"),
    [(1000.0, 1), (10_000_000.0, 1), (1000.01, 0), (999.0, 0), (0.0, 0), (25_000.0, 1)],
)
def test_is_round(spark: SparkSession, amount: float, expected: int) -> None:
    df = spark.createDataFrame([(amount,)], ["amount"])
    assert df.select(bf.is_round(F.col("amount"), 1000).alias("r")).first()["r"] == expected


def test_feature_set_a_has_no_leaky_columns() -> None:
    bf.check_feature_sets()
    forbidden = set(bf.FORBIDDEN_IN_A)
    assert not forbidden & set(bf.FEATURES_A)
    assert not any("balance" in f or "flagged" in f for f in bf.FEATURES_A)
    assert {"old_balance_orig", "error_balance_orig"} <= set(bf.FEATURES_B)


def test_split_boundaries_are_chronological() -> None:
    rows_per_step = pd.Series([10] * 100, index=range(1, 101))
    train_end, val_end = bf.split_boundaries(rows_per_step, load_config())
    assert (train_end, val_end) == (70, 85)


@pytest.fixture(scope="module")
def built(
    spark: SparkSession, fixture_csv: Path, tmp_path_factory: pytest.TempPathFactory
) -> tuple[dict[str, Any], dict[str, Any]]:
    out = tmp_path_factory.mktemp("features")
    config = load_config()
    config["paths"]["raw_csv"] = fixture_csv
    config["paths"]["clean_parquet"] = out / "clean.parquet"
    config["paths"]["data_quality_report"] = out / "dq.md"
    config["paths"]["features_a"] = out / "features_A.parquet"
    config["paths"]["features_b"] = out / "features_B.parquet"
    config["paths"]["split_summary"] = out / "split_summary.json"
    run_etl(config, spark)
    return config, bf.run(config, spark)


def test_written_feature_set_a_has_no_leaky_columns(spark: SparkSession, built: tuple) -> None:
    config, _ = built
    cols = set(spark.read.parquet(str(config["paths"]["features_a"])).columns)
    assert not cols & set(bf.FORBIDDEN_IN_A)
    assert "is_flagged_fraud" not in cols
    assert set(bf.FEATURES_A) <= cols
    cols_b = set(spark.read.parquet(str(config["paths"]["features_b"])).columns)
    assert set(bf.FEATURES_B) <= cols_b


def test_written_splits_are_chronological_with_fraud(spark: SparkSession, built: tuple) -> None:
    config, result = built
    df = spark.read.parquet(str(config["paths"]["features_a"]))
    ranges = {
        r["split"]: (r["lo"], r["hi"], r["fraud"])
        for r in df.groupBy("split")
        .agg(F.min("step").alias("lo"), F.max("step").alias("hi"), F.sum("is_fraud").alias("fraud"))
        .collect()
    }
    assert ranges["train"][1] < ranges["validation"][0]
    assert ranges["validation"][1] < ranges["test"][0]
    assert all(v[2] > 0 for v in ranges.values())
    assert {r["type"] for r in df.select("type").distinct().collect()} == {"TRANSFER", "CASH_OUT"}
    shares = result["split_summary"]["share_of_rows_pct"]
    assert shares["train"] == pytest.approx(70, abs=3)


def test_split_summary_json_matches_written_splits(built: tuple) -> None:
    config, result = built
    saved = json.loads(config["paths"]["split_summary"].read_text())
    summary = result["split_summary"]
    assert set(saved["splits"]) == {"train", "validation", "test"}
    for split, entry in saved["splits"].items():
        assert entry["rows"] == summary.loc[split, "rows"]
        assert entry["fraud_rows"] == summary.loc[split, "fraud_rows"]
        assert entry["fraud_rate"] == pytest.approx(entry["fraud_rows"] / entry["rows"])
