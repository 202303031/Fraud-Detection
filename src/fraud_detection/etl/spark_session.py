"""Create the local SparkSession used by the ETL and feature steps."""

from __future__ import annotations

import logging
from typing import Any

from pyspark.sql import SparkSession

from fraud_detection.config import get_config

logger = logging.getLogger(__name__)


def get_spark(config: dict[str, Any] | None = None) -> SparkSession:
    """Return a local SparkSession configured from ``config['spark']``.

    PySpark 3.5 needs Java 17: run through ``make`` (it exports ``JAVA_HOME``) or set
    ``JAVA_HOME`` yourself.
    """
    spark_cfg = (config or get_config())["spark"]
    spark = (
        SparkSession.builder.appName(spark_cfg["app_name"])
        .master(spark_cfg["master"])
        .config("spark.driver.memory", spark_cfg["driver_memory"])
        .config("spark.sql.shuffle.partitions", str(spark_cfg["shuffle_partitions"]))
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    logger.info(
        "Spark %s started (master=%s, driver_memory=%s)",
        spark.version,
        spark_cfg["master"],
        spark_cfg["driver_memory"],
    )
    return spark
