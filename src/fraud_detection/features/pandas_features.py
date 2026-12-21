"""Feature set A from a raw PaySim-format DataFrame, in pandas (no Spark/Java needed).

Used to score new CSVs (``predict.py`` and the dashboard). It reproduces the Spark ETL
transform and ``build_features.build_feature_frame`` for the set A columns; parity with the
Spark version is checked by ``tests/test_pandas_features.py`` on the fixture CSV.

History features only see earlier steps *within the given data*: a new file starts with no
account history (documented in D6.4 and the model card).
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd

from fraud_detection.etl.etl_pipeline import SNAKE_CASE

logger = logging.getLogger(__name__)

# Raw columns needed to build set A; balances and labels are optional.
REQUIRED_RAW_COLUMNS = ["step", "type", "amount", "nameOrig", "nameDest"]


class InvalidInputError(ValueError):
    """The uploaded data cannot be scored (e.g. missing required columns)."""


def validate_raw(df: pd.DataFrame) -> None:
    """Raise :class:`InvalidInputError` with a readable message if required columns are missing
    or have the wrong type."""
    missing = [c for c in REQUIRED_RAW_COLUMNS if c not in df.columns]
    if missing:
        raise InvalidInputError(
            f"Missing required columns: {missing}. Expected the PaySim schema with at least "
            f"{REQUIRED_RAW_COLUMNS}."
        )
    for col in ("step", "amount"):
        if not pd.api.types.is_numeric_dtype(df[col]):
            raise InvalidInputError(f"Column '{col}' must be numeric, found {df[col].dtype}.")


def clean_raw(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Pandas version of the ETL transform: drop hard failures (null key column, negative
    amount), rename to snake_case, add ``hour_of_day`` and ``day``. Returns (clean, dropped)."""
    validate_raw(df)
    bad = df[REQUIRED_RAW_COLUMNS].isna().any(axis=1) | (df["amount"] < 0)
    clean = df.loc[~bad].rename(columns=SNAKE_CASE).copy()
    clean["step"] = clean["step"].astype(np.int64)
    clean["amount"] = clean["amount"].astype(float)
    clean["hour_of_day"] = (clean["step"] % 24).astype(np.int32)
    clean["day"] = (clean["step"] // 24).astype(np.int32)
    return clean, int(bad.sum())


def _earlier(rows: pd.DataFrame, events: pd.DataFrame, key: str, cols: list[str]) -> pd.DataFrame:
    """For each row, the cumulative ``cols`` of ``events`` for the same ``key`` at steps strictly
    before the row's step (0 if none). ``events`` has one row per (key, step)."""
    events = events.sort_values([key, "step"])
    cum = events.groupby(key)[cols].cumsum()
    cum[key], cum["step"] = events[key].to_numpy(), events["step"].to_numpy()
    left = rows[[key, "step"]].reset_index().sort_values("step", kind="mergesort")
    merged = pd.merge_asof(
        left, cum.sort_values("step"), on="step", by=key, allow_exact_matches=False
    )
    return merged.set_index("index").reindex(rows.index)[cols].fillna(0)


def add_history(df: pd.DataFrame, key: str, counterpart: str, prefix: str) -> pd.DataFrame:
    """Same history features as ``build_features.add_history_features``, in pandas."""
    per_step = df.groupby([key, "step"], as_index=False).agg(
        n=("amount", "size"), s=("amount", "sum")
    )
    first = df.groupby([key, counterpart], as_index=False)["step"].min()
    firsts = first.groupby([key, "step"], as_index=False).size().rename(columns={"size": "u"})
    hist = _earlier(df, per_step, key, ["n", "s"])
    uniq = _earlier(df, firsts, key, ["u"])
    count = hist["n"].to_numpy()
    mean = np.divide(hist["s"].to_numpy(), count, out=np.zeros(len(df)), where=count > 0)
    unique_name = {"dest": "dest_unique_senders_before", "orig": "orig_unique_dests_before"}
    out = df.copy()
    out[f"{prefix}_txn_count_before"] = count.astype(np.int32)
    out[f"{prefix}_amount_mean_before"] = mean
    out[f"amount_vs_{prefix}_mean"] = np.divide(
        out["amount"].to_numpy(), mean, out=np.zeros(len(df)), where=mean > 0
    )
    out[unique_name[prefix]] = uniq["u"].to_numpy().astype(np.int32)
    return out


def build_features_a(raw: pd.DataFrame, config: dict[str, Any]) -> tuple[pd.DataFrame, int]:
    """Clean a raw PaySim-format frame and add every set A feature. History is computed over
    all types, as in Spark. Returns all clean rows (every type) and the dropped-row count;
    ``in_scope`` marks rows of the modelled types."""
    feat_cfg = config["features"]
    clean, dropped = clean_raw(raw)
    out = add_history(clean, "name_dest", "name_orig", "dest")
    out = add_history(out, "name_orig", "name_dest", "orig")
    amount = out["amount"]
    unit = float(feat_cfg["round_amount_unit"])
    out["log_amount"] = np.log1p(amount)
    out["type_TRANSFER"] = (out["type"] == "TRANSFER").astype(np.int32)
    out["type_CASH_OUT"] = (out["type"] == "CASH_OUT").astype(np.int32)
    remainder = (amount - np.round(amount / unit) * unit).abs()
    out["is_round_amount"] = ((amount > 0) & (remainder < 0.005)).astype(np.int32)
    out["in_scope"] = out["type"].isin(feat_cfg["scope_types"])
    if dropped:
        logger.warning("Dropped %d rows with a missing key value or negative amount", dropped)
    return out, dropped
