"""The README's results and split tables equal reports/metrics.json exactly."""

import json
import re
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
METRICS = json.loads((ROOT / "reports" / "metrics.json").read_text(encoding="utf-8"))

RESULT_ROWS = {
    "Histogram gradient boosting (best)": ("A", "hist_gradient_boosting"),
    "Random forest": ("A", "random_forest"),
    "Logistic regression": ("A", "logistic_regression"),
    "Isolation forest (unsupervised)": ("A", "isolation_forest"),
    "Dummy (base rate)": ("A", "dummy"),
    "Histogram gradient boosting (leaky)": ("B", "hist_gradient_boosting"),
}
RESULT_COLUMNS = {
    "Validation PR-AUC": ("validation", "pr_auc"),
    "Test PR-AUC": ("test", "pr_auc"),
    "Test ROC-AUC": ("test", "roc_auc"),
    "Precision@100": ("test", "precision_at_k", "100", "precision"),
    "Precision@1000": ("test", "precision_at_k", "1000", "precision"),
    "Precision at threshold": ("test", "at_threshold", "precision"),
    "Recall at threshold": ("test", "at_threshold", "recall"),
    "Alerts per day": ("test", "at_threshold", "alerts_per_day"),
}


def table(name: str) -> list[dict[str, str]]:
    """Rows of the Markdown table between ``<!-- name:start -->`` and ``<!-- name:end -->``."""
    match = re.search(rf"<!-- {name}:start -->\n(.*?)\n<!-- {name}:end -->", README, re.S)
    assert match, f"{name} markers not found in README.md"
    lines = [line.strip().strip("|") for line in match.group(1).strip().splitlines()]
    header = [cell.strip() for cell in lines[0].split("|")]
    return [
        dict(zip(header, (c.strip() for c in line.split("|")), strict=True)) for line in lines[2:]
    ]


def number(cell: str) -> float:
    return float(cell.replace(",", ""))


def lookup(data: dict[str, Any], path: tuple[str, ...]) -> Any:
    for key in path:
        data = data[key]
    return data


def test_results_table_matches_metrics_json() -> None:
    rows = table("results-table")
    assert [r["Model"] for r in rows] == list(RESULT_ROWS)
    for row in rows:
        feature_set, model = RESULT_ROWS[row["Model"]]
        assert row["Features"] == feature_set
        entry = METRICS["evaluation"]["models"][feature_set][model]
        for column, path in RESULT_COLUMNS.items():
            assert number(row[column]) == lookup(entry, path), (row["Model"], column)


def test_results_table_marks_the_best_model() -> None:
    best = METRICS["best_model"]
    assert RESULT_ROWS["Histogram gradient boosting (best)"] == (
        best["feature_set"],
        best["name"],
    )


def test_splits_table_matches_metrics_json() -> None:
    rows = table("splits-table")
    assert [r["Split"] for r in rows] == ["train", "validation", "test"]
    for row in rows:
        split = METRICS["splits"][row["Split"]]
        first, last = METRICS["evaluation"]["split_steps"][row["Split"]]
        assert (number(row["First step"]), number(row["Last step"])) == (first, last)
        assert number(row["Rows"]) == split["rows"]
        assert number(row["Fraud rows"]) == split["fraud_rows"]
        assert number(row["Fraud rate"]) == split["fraud_rate"]


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("0.999995", METRICS["evaluation"]["leakage"]["test"]["B"]["pr_auc"]),
        ("0.583367", METRICS["evaluation"]["leakage"]["test"]["A"]["pr_auc"]),
        ("0.933185", METRICS["evaluation"]["leakage"]["validation"]["A"]["roc_auc"]),
        ("0.94213", METRICS["evaluation"]["leakage"]["test"]["A"]["roc_auc"]),
        ("5.265x", METRICS["splits"]["test_to_train_rate_ratio"]),
    ],
)
def test_numbers_quoted_in_prose_match_metrics_json(text: str, value: float) -> None:
    assert text in README
    assert number(text.rstrip("x")) == value
