"""Exploratory analysis helpers used by ``notebooks/01_eda.ipynb``.

Every function either computes a summary table from the clean data or saves one figure to
``reports/figures``. The notebook only calls these, so the logic is testable.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pyarrow.dataset as ds  # noqa: E402

logger = logging.getLogger(__name__)

EDA_COLUMNS = [
    "step",
    "type",
    "amount",
    "old_balance_orig",
    "new_balance_orig",
    "is_fraud",
    "is_flagged_fraud",
    "hour_of_day",
    "day",
]

FRAUD_COLOR = "#c0392b"
NORMAL_COLOR = "#2c6fbb"
EXPECTED_COLOR = "#555555"

# Nigrini's mean absolute deviation thresholds for first-digit Benford tests.
BENFORD_MAD_BANDS = [
    (0.006, "close conformity"),
    (0.012, "acceptable conformity"),
    (0.015, "marginally acceptable conformity"),
    (float("inf"), "nonconformity"),
]


def load_clean(parquet_path: Path, columns: list[str] | None = None) -> pd.DataFrame:
    """Load the clean Parquet (partitioned by type) into pandas with only the needed columns."""
    dataset = ds.dataset(str(parquet_path), format="parquet", partitioning="hive")
    df = dataset.to_table(columns=columns or EDA_COLUMNS).to_pandas()
    df["type"] = df["type"].astype("category")
    logger.info("Loaded %d rows from %s", len(df), parquet_path)
    return df


def _save(fig: plt.Figure, figures_dir: Path, name: str) -> Path:
    figures_dir.mkdir(parents=True, exist_ok=True)
    path = figures_dir / f"{name}.png"
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    logger.info("Saved %s", path)
    return path


# ---------------------------------------------------------------- summaries


def class_balance(df: pd.DataFrame) -> pd.DataFrame:
    """Row counts and shares of normal vs fraud transactions."""
    counts = df["is_fraud"].value_counts().reindex([0, 1], fill_value=0)
    out = pd.DataFrame({"rows": counts, "share_pct": 100 * counts / counts.sum()})
    out.index = ["normal", "fraud"]
    return out


def fraud_by_type(df: pd.DataFrame) -> pd.DataFrame:
    """Rows, fraud rows, fraud rate and share of all fraud per transaction type."""
    g = df.groupby("type", observed=True)["is_fraud"].agg(rows="size", fraud_rows="sum")
    g["fraud_rate_pct"] = 100 * g["fraud_rows"] / g["rows"]
    g["share_of_fraud_pct"] = 100 * g["fraud_rows"] / g["fraud_rows"].sum()
    return g.sort_values("rows", ascending=False)


def amount_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Amount quantiles for normal vs fraud, within the fraud-bearing types only."""
    scope = df[df["type"].isin(["TRANSFER", "CASH_OUT"])]
    q = scope.groupby("is_fraud")["amount"].describe(percentiles=[0.25, 0.5, 0.75, 0.99])
    q.index = ["normal", "fraud"]
    return q


def fraud_by_hour(df: pd.DataFrame) -> pd.DataFrame:
    """Rows, fraud rows and fraud rate per hour of day."""
    g = df.groupby("hour_of_day")["is_fraud"].agg(rows="size", fraud_rows="sum")
    g["fraud_rate_pct"] = 100 * g["fraud_rows"] / g["rows"]
    return g


def fraud_by_step(df: pd.DataFrame) -> pd.DataFrame:
    """Rows and fraud rows per step (hour since start)."""
    return df.groupby("step")["is_fraud"].agg(rows="size", fraud_rows="sum")


def balance_mismatch_by_type(df: pd.DataFrame, tolerance: float = 0.01) -> pd.DataFrame:
    """Share of rows per type where ``old - amount != new`` for the origin account."""
    diff = (df["old_balance_orig"] - df["amount"] - df["new_balance_orig"]).abs()
    tmp = df.assign(mismatch=diff > tolerance)
    g = tmp.groupby(["type", "is_fraud"], observed=True)["mismatch"].agg(
        rows="size", mismatches="sum"
    )
    g["mismatch_pct"] = 100 * g["mismatches"] / g["rows"]
    return g


def fraud_empties_origin(df: pd.DataFrame, tolerance: float = 0.01) -> pd.DataFrame:
    """Share of rows where the amount equals the whole origin balance (account emptied)."""
    scope = df[df["type"].isin(["TRANSFER", "CASH_OUT"])]
    empties = (scope["amount"] - scope["old_balance_orig"]).abs() <= tolerance
    g = scope.assign(empties=empties).groupby("is_fraud")["empties"].mean().mul(100)
    return g.rename("amount_equals_old_balance_pct").to_frame().set_axis(["normal", "fraud"])


def amount_totals(df: pd.DataFrame) -> dict[str, float]:
    """Total amount moved, the amount in fraud rows ("amount at risk") and its share."""
    total = float(df["amount"].sum())
    fraud = float(df.loc[df["is_fraud"] == 1, "amount"].sum())
    return {
        "total": total,
        "fraud_total": fraud,
        "fraud_share_pct": 100 * fraud / total if total else 0.0,
    }


def flagged_fraud_summary(df: pd.DataFrame) -> dict[str, int]:
    """How the old rule (isFlaggedFraud) relates to the label."""
    flagged = df["is_flagged_fraud"] == 1
    fraud = df["is_fraud"] == 1
    return {
        "flagged_rows": int(flagged.sum()),
        "flagged_and_fraud": int((flagged & fraud).sum()),
        "fraud_rows": int(fraud.sum()),
    }


# ---------------------------------------------------------------- Benford


def benford_expected() -> pd.Series:
    """Expected first-digit probabilities under Benford's Law, P(d) = log10(1 + 1/d)."""
    digits = np.arange(1, 10)
    return pd.Series(np.log10(1 + 1 / digits), index=digits, name="expected")


def first_digit(values: pd.Series | np.ndarray) -> np.ndarray:
    """First significant digit of each positive value (zeros and negatives are dropped)."""
    x = np.asarray(values, dtype=float)
    x = x[x > 0]
    # Scale into [1, 10). log10 can land a hair off for values near powers of ten, so
    # correct the mantissa by one decade where needed, and use a small epsilon so that
    # e.g. 1000 -> 0.9999999 * 10 still reads as digit 1. The epsilon (1e-12) is far below
    # the 2-decimal resolution of amounts, so 99,999,999.99 still reads as 9.
    mantissa = x / np.power(10.0, np.floor(np.log10(x)))
    mantissa = np.where(mantissa < 1, mantissa * 10, mantissa)
    mantissa = np.where(mantissa >= 10, mantissa / 10, mantissa)
    return np.clip(np.floor(mantissa + 1e-12).astype(int), 1, 9)


def benford_test(values: pd.Series | np.ndarray) -> dict[str, Any]:
    """Compare the first-digit distribution of ``values`` with Benford's Law.

    Returns observed proportions, the chi-square statistic and Nigrini's MAD with its
    conformity label. With millions of rows every chi-square test rejects, so MAD is the
    statistic auditors use to judge conformity.
    """
    digits = first_digit(values)
    n = len(digits)
    counts = np.bincount(digits, minlength=10)[1:10]
    observed = counts / n
    expected = benford_expected().to_numpy()
    chi2 = float(n * np.sum((observed - expected) ** 2 / expected))
    mad = float(np.mean(np.abs(observed - expected)))
    label = next(name for limit, name in BENFORD_MAD_BANDS if mad <= limit)
    return {
        "n": int(n),
        "observed": pd.Series(observed, index=range(1, 10), name="observed"),
        "chi2": chi2,
        "mad": mad,
        "conformity": label,
    }


# ---------------------------------------------------------------- figures


def plot_class_imbalance(df: pd.DataFrame, figures_dir: Path) -> Path:
    cb = class_balance(df)
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(cb.index, cb["rows"], color=[NORMAL_COLOR, FRAUD_COLOR])
    ax.set_yscale("log")
    ax.set_ylabel("Transactions (log scale)")
    ax.set_title("Class imbalance")
    for i, (rows, pct) in enumerate(zip(cb["rows"], cb["share_pct"], strict=True)):
        ax.text(i, rows, f"{rows:,}\n({pct:.3f}%)", ha="center", va="bottom", fontsize=9)
    ax.margins(y=0.25)
    return _save(fig, figures_dir, "01_class_imbalance")


def plot_fraud_by_type(df: pd.DataFrame, figures_dir: Path) -> Path:
    t = fraud_by_type(df)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))
    ax1.bar(t.index.astype(str), t["rows"], color=NORMAL_COLOR)
    ax1.set_title("Transactions by type")
    ax1.set_ylabel("Transactions")
    ax2.bar(t.index.astype(str), t["fraud_rows"], color=FRAUD_COLOR)
    ax2.set_title("Fraud transactions by type")
    ax2.set_ylabel("Fraud transactions")
    for i, (n, rate) in enumerate(zip(t["fraud_rows"], t["fraud_rate_pct"], strict=True)):
        ax2.text(i, n, f"{n:,}\n{rate:.3f}%", ha="center", va="bottom", fontsize=9)
    ax2.margins(y=0.25)
    return _save(fig, figures_dir, "02_fraud_by_type")


def plot_amount_distribution(df: pd.DataFrame, figures_dir: Path) -> Path:
    scope = df[df["type"].isin(["TRANSFER", "CASH_OUT"]) & (df["amount"] > 0)]
    bins = np.linspace(0, 8, 81)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for label, color, name in [(0, NORMAL_COLOR, "normal"), (1, FRAUD_COLOR, "fraud")]:
        vals = np.log10(scope.loc[scope["is_fraud"] == label, "amount"])
        ax.hist(vals, bins=bins, density=True, alpha=0.55, color=color, label=name)
    ax.set_xlabel("log10(amount)")
    ax.set_ylabel("Density")
    ax.set_title("Amount distribution, TRANSFER + CASH_OUT (log scale)")
    ax.legend()
    return _save(fig, figures_dir, "03_amount_distribution")


def plot_fraud_over_time(df: pd.DataFrame, figures_dir: Path) -> Path:
    s = fraud_by_step(df)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
    ax1.plot(s.index, s["rows"], color=NORMAL_COLOR, lw=0.8)
    ax1.set_ylabel("All transactions")
    ax1.set_title("Transactions and fraud per step (1 step = 1 hour)")
    ax2.plot(s.index, s["fraud_rows"], color=FRAUD_COLOR, lw=0.8)
    ax2.set_ylabel("Fraud transactions")
    ax2.set_xlabel("step")
    return _save(fig, figures_dir, "04_fraud_over_time")


def plot_fraud_by_hour(df: pd.DataFrame, figures_dir: Path) -> Path:
    h = fraud_by_hour(df)
    fig, ax1 = plt.subplots(figsize=(10, 4.5))
    ax1.bar(h.index, h["rows"], color=NORMAL_COLOR, alpha=0.6, label="all transactions")
    ax1.set_xlabel("hour_of_day (step % 24)")
    ax1.set_ylabel("All transactions")
    ax2 = ax1.twinx()
    ax2.plot(h.index, h["fraud_rate_pct"], color=FRAUD_COLOR, marker="o", label="fraud rate %")
    ax2.set_ylabel("Fraud rate (%)")
    ax1.set_title("Volume and fraud rate by hour of day")
    ax1.set_xticks(range(24))
    return _save(fig, figures_dir, "05_fraud_by_hour")


def plot_benford(df: pd.DataFrame, figures_dir: Path) -> Path:
    expected = benford_expected()
    normal = benford_test(df.loc[df["is_fraud"] == 0, "amount"])
    fraud = benford_test(df.loc[df["is_fraud"] == 1, "amount"])
    x = np.arange(1, 10)
    w = 0.27
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar(x - w, expected, w, color=EXPECTED_COLOR, label="Benford expected")
    ax.bar(x, normal["observed"], w, color=NORMAL_COLOR, label=f"normal (MAD {normal['mad']:.4f})")
    ax.bar(x + w, fraud["observed"], w, color=FRAUD_COLOR, label=f"fraud (MAD {fraud['mad']:.4f})")
    ax.set_xticks(x)
    ax.set_xlabel("First digit of amount")
    ax.set_ylabel("Proportion")
    ax.set_title("Benford's Law: first-digit distribution of amounts")
    ax.legend()
    return _save(fig, figures_dir, "06_benford")


def plot_balance_mismatch_by_type(df: pd.DataFrame, figures_dir: Path) -> Path:
    m = balance_mismatch_by_type(df).reset_index()
    normal = m[m["is_fraud"] == 0].set_index("type")["mismatch_pct"]
    fraud = m[m["is_fraud"] == 1].set_index("type")["mismatch_pct"].reindex(normal.index)
    x = np.arange(len(normal))
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar(x - 0.2, normal, 0.4, color=NORMAL_COLOR, label="normal")
    ax.bar(x + 0.2, fraud.fillna(0), 0.4, color=FRAUD_COLOR, label="fraud")
    ax.set_xticks(x, normal.index.astype(str))
    ax.set_ylabel("% rows with origin balance mismatch")
    ax.set_title("Origin balance mismatch (old - amount != new) by type")
    ax.legend()
    return _save(fig, figures_dir, "07_balance_mismatch_by_type")


# ---------------------------------------------------------------- summary file


def summarize(df: pd.DataFrame) -> dict[str, Any]:
    """Key EDA numbers as plain JSON-serialisable values (written to reports/eda_summary.json)."""
    cb = class_balance(df)
    by_type = fraud_by_type(df)
    hours = fraud_by_hour(df)
    steps = fraud_by_step(df)
    amounts = amount_summary(df)
    empties = fraud_empties_origin(df)["amount_equals_old_balance_pct"]
    mismatch = balance_mismatch_by_type(df)["mismatch_pct"]
    benford = {
        name: benford_test(df.loc[df["is_fraud"] == label, "amount"])
        for name, label in [("normal", 0), ("fraud", 1)]
    }
    benford["all"] = benford_test(df["amount"])
    fraud_steps = steps[steps["fraud_rows"] > 0]
    return {
        "rows": int(len(df)),
        "fraud_rows": int(cb.loc["fraud", "rows"]),
        "fraud_rate_pct": float(cb.loc["fraud", "share_pct"]),
        "fraud_by_type": {
            str(t): {k: float(v) for k, v in row.items()} for t, row in by_type.iterrows()
        },
        "amount_totals": amount_totals(df),
        "amount_quantiles_transfer_cashout": {
            str(i): {k: float(v) for k, v in row.items()} for i, row in amounts.iterrows()
        },
        "amount_equals_old_balance_pct": {str(k): float(v) for k, v in empties.items()},
        "balance_mismatch_pct_by_type_and_label": {
            f"{t}|fraud={f}": float(v) for (t, f), v in mismatch.items()
        },
        "hour_of_day": {
            "max_fraud_rate_hour": int(hours["fraud_rate_pct"].idxmax()),
            "max_fraud_rate_pct": float(hours["fraud_rate_pct"].max()),
            "min_fraud_rate_hour": int(hours["fraud_rate_pct"].idxmin()),
            "min_fraud_rate_pct": float(hours["fraud_rate_pct"].min()),
            "fraud_rate_pct_by_hour": {
                int(h): float(v) for h, v in hours["fraud_rate_pct"].items()
            },
            "rows_by_hour": {int(h): int(v) for h, v in hours["rows"].items()},
        },
        "steps": {
            "min_step": int(df["step"].min()),
            "max_step": int(df["step"].max()),
            "steps_with_any_rows": int(len(steps)),
            "steps_with_fraud": int(len(fraud_steps)),
            "fraud_rows_per_step_mean": float(fraud_steps["fraud_rows"].mean()),
            "fraud_rows_per_step_std": float(fraud_steps["fraud_rows"].std()),
        },
        "benford": {
            name: {
                "n": r["n"],
                "mad": r["mad"],
                "chi2": r["chi2"],
                "conformity": r["conformity"],
                "observed": {int(d): float(p) for d, p in r["observed"].items()},
            }
            for name, r in benford.items()
        },
        "flagged_fraud": flagged_fraud_summary(df),
    }
