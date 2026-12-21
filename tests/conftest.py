from collections.abc import Iterator
from pathlib import Path

import pandas as pd
import pytest
from pyspark.sql import SparkSession

FIXTURE_CSV = Path(__file__).parent / "fixtures" / "sample_transactions.csv"


@pytest.fixture(scope="session")
def spark() -> Iterator[SparkSession]:
    """Small local SparkSession shared by all tests (needs Java 17: run via `make test`)."""
    session = (
        SparkSession.builder.master("local[2]")
        .appName("fraud-detection-tests")
        .config("spark.sql.shuffle.partitions", "2")
        .config("spark.ui.enabled", "false")
        .config("spark.sql.session.timeZone", "UTC")
        .getOrCreate()
    )
    session.sparkContext.setLogLevel("ERROR")
    yield session
    session.stop()


@pytest.fixture(scope="session")
def fixture_csv() -> Path:
    return FIXTURE_CSV


@pytest.fixture(scope="session")
def fixture_pdf() -> pd.DataFrame:
    """The fixture file read with pandas, used as an independent oracle for Spark results."""
    return pd.read_csv(FIXTURE_CSV)
