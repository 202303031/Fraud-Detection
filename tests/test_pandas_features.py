"""The pandas feature builder used for scoring matches the Spark pipeline used for training."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from pyspark.sql import SparkSession

from fraud_detection.config import load_config
from fraud_detection.etl.etl_pipeline import extract, transform
from fraud_detection.features import build_features as bf
from fraud_detection.features import pandas_features as pf

KEYS = ["step", "name_orig", "name_dest", "amount"]


def test_pandas_features_match_spark(spark: SparkSession, fixture_csv: Path) -> None:
    config = load_config()
    clean = transform(extract(spark, fixture_csv, config), config)
    # Rows are compared after sorting, so collect Spark output with plain Python rows.
    rows = bf.build_feature_frame(clean, config).select(*KEYS, *bf.FEATURES_A).collect()
    spark_df = pd.DataFrame([r.asDict() for r in rows], columns=[*KEYS, *bf.FEATURES_A])

    pandas_all, dropped = pf.build_features_a(pd.read_csv(fixture_csv), config)
    pandas_df = pandas_all.loc[pandas_all["in_scope"], [*KEYS, *bf.FEATURES_A]]

    assert len(pandas_df) == len(spark_df)
    order = [*KEYS, *bf.FEATURES_A]
    left = spark_df.sort_values(order).reset_index(drop=True)
    right = pandas_df.sort_values(order).reset_index(drop=True)
    for col in bf.FEATURES_A:
        np.testing.assert_allclose(
            left[col].astype(float), right[col].astype(float), rtol=1e-9, atol=1e-9, err_msg=col
        )


def test_missing_columns_raise_friendly_error() -> None:
    df = pd.DataFrame({"step": [1], "type": ["TRANSFER"], "amount": [10.0]})
    with pytest.raises(pf.InvalidInputError, match="nameOrig"):
        pf.build_features_a(df, load_config())


def test_non_numeric_amount_raises_friendly_error() -> None:
    df = pd.DataFrame(
        {
            "step": [1],
            "type": ["TRANSFER"],
            "amount": ["12,50"],
            "nameOrig": ["C1"],
            "nameDest": ["C9"],
        }
    )
    with pytest.raises(pf.InvalidInputError, match="'amount' must be numeric"):
        pf.build_features_a(df, load_config())


def test_bad_rows_are_dropped_and_counted() -> None:
    df = pd.DataFrame(
        {
            "step": [1, 2, 3],
            "type": ["TRANSFER", "CASH_OUT", "TRANSFER"],
            "amount": [100.0, -5.0, None],
            "nameOrig": ["C1", "C2", "C3"],
            "nameDest": ["C9", "C9", "C9"],
        }
    )
    out, dropped = pf.build_features_a(df, load_config())
    assert dropped == 2
    assert len(out) == 1


def test_history_uses_only_earlier_steps_within_file() -> None:
    df = pd.DataFrame(
        {
            "step": [1, 1, 2, 5],
            "type": ["TRANSFER", "CASH_OUT", "TRANSFER", "CASH_OUT"],
            "amount": [100.0, 300.0, 200.0, 600.0],
            "nameOrig": ["A", "B", "A", "C"],
            "nameDest": ["D1", "D1", "D1", "D1"],
        }
    )
    out, _ = pf.build_features_a(df, load_config())
    assert out["dest_txn_count_before"].tolist() == [0, 0, 2, 3]
    assert out["dest_unique_senders_before"].tolist() == [0, 0, 2, 2]
    assert out["dest_amount_mean_before"].tolist() == pytest.approx([0, 0, 200, 200])
    assert out["amount_vs_dest_mean"].iloc[3] == pytest.approx(3.0)
