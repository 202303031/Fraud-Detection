"""Evaluation: metric helpers, validation-only threshold, outputs written from metrics."""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest

from fraud_detection.models import evaluate as ev
from fraud_detection.models import train as tr
from tests.synthetic import SPLIT_SIZES, build_project

Y = np.array([1, 0, 1, 0, 0, 1, 0, 0, 0, 0])
S = np.array([0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.0])


def test_precision_at_k() -> None:
    got = ev.precision_at_k(Y, S, [1, 2, 3, 10])
    assert [got[k]["precision"] for k in ("1", "2", "3", "10")] == pytest.approx(
        [1.0, 0.5, 2 / 3, 0.3]
    )
    assert got["3"]["fraud_found"] == 2


def test_recall_at_precision() -> None:
    # precision >= 0.6 holds down to the 3rd score (2/3), recall there is 2/3.
    got = ev.recall_at_precision(Y, S, 0.6)
    assert got["recall"] == pytest.approx(2 / 3, abs=1e-6)
    assert got["threshold"] == pytest.approx(0.7)
    assert ev.recall_at_precision(np.array([0, 1]), np.array([0.9, 0.1]), 0.9)["recall"] == 0.0


def test_max_f1_threshold_and_counts() -> None:
    thr = ev.max_f1_threshold(Y, S)
    at = ev.at_threshold(Y, S, thr["threshold"])
    assert at["f1"] == pytest.approx(thr["f1"])
    # F1 candidates: top1 0.5, top3 0.667, top6 0.667 -> tie keeps the higher threshold (0.7).
    assert thr["threshold"] == pytest.approx(0.7)
    assert at["confusion_matrix"] == {"tn": 6, "fp": 1, "fn": 1, "tp": 2}
    assert at["flagged"] == 3


@pytest.mark.parametrize("threshold", [0.95, 0.7, 0.45, 0.0, 2.0])
def test_threshold_curve_matches_at_threshold(threshold: float) -> None:
    curve = ev.threshold_curve(Y, S, days=0.5, max_points=4, extra=(threshold,))
    row = curve[curve["threshold"] == threshold].iloc[0]
    at = ev.at_threshold(Y, S, threshold)
    assert row["precision"] == pytest.approx(at["precision"], abs=1e-6)
    assert row["recall"] == pytest.approx(at["recall"], abs=1e-6)
    assert row["flagged"] == at["flagged"]
    assert {k: int(row[k]) for k in ("tn", "fp", "fn", "tp")} == at["confusion_matrix"]
    assert row["alerts_per_day"] == pytest.approx(at["flagged"] / 0.5)


def test_threshold_curve_is_thinned_and_sorted() -> None:
    rng = np.random.default_rng(42)
    scores = rng.random(5000)
    y = (rng.random(5000) < 0.05).astype(int)
    curve = ev.threshold_curve(y, scores, days=1.0, max_points=100)
    assert 50 <= len(curve) <= 100  # log spacing merges duplicate ranks near the top
    assert curve["flagged"].iloc[0] == 1  # the single highest score is always a candidate
    assert curve["threshold"].is_monotonic_decreasing
    assert curve["flagged"].is_monotonic_increasing
    assert curve["recall"].iloc[-1] == 1.0  # lowest distinct score flags every row


def _evaluate(out: Path, flip: bool) -> dict[str, Any]:
    config = build_project(out, poison_test=False, flip_test_labels=flip)
    tr.run(config)
    return ev.run(config), config


@pytest.fixture(scope="module")
def evaluated(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict[str, Any], dict[str, Any]]:
    return _evaluate(tmp_path_factory.mktemp("eval"), flip=False)


def test_metrics_have_test_section_for_every_model(evaluated: tuple) -> None:
    metrics, config = evaluated
    saved = json.loads(config["paths"]["metrics"].read_text())
    assert saved == metrics
    assert saved["test_split_used"] is True
    e = saved["evaluation"]
    assert set(e["models"]["A"]) == set(saved["models"]["A"])
    for name, m in e["models"]["A"].items():
        t = m["test"]
        assert t["rows"] == SPLIT_SIZES["test"][0], name
        assert {
            "pr_auc",
            "roc_auc",
            "at_threshold",
            "precision_at_k",
            "recall_at_precision",
            "pr_auc_lift",
        } <= set(t)
        assert set(t["precision_at_k"]) == {"100", "500", "1000"}
    assert e["leakage"]["model"] == saved["best_model"]["name"]
    curve = pd.read_csv(config["paths"]["threshold_curve"])
    assert set(curve["split"]) == {"validation", "test"}
    assert set(curve["model"]) == {saved["best_model"]["name"]}
    best = e["models"]["A"][saved["best_model"]["name"]]
    for split in ("validation", "test"):
        part = curve[curve["split"] == split]
        chosen = part[part["threshold"] == best["threshold"]["value"]].iloc[0]
        assert int(chosen["flagged"]) == best[split]["at_threshold"]["flagged"]
        assert chosen["alerts_per_day"] == best[split]["at_threshold"]["alerts_per_day"]
    assert {"validation", "test"} <= set(e["leakage"])


def test_threshold_is_chosen_on_validation_only(
    evaluated: tuple, tmp_path_factory: pytest.TempPathFactory
) -> None:
    """Flipping every test label changes test metrics but no threshold."""
    metrics, _ = evaluated
    flipped, _ = _evaluate(tmp_path_factory.mktemp("eval_flipped"), flip=True)
    for name, m in metrics["evaluation"]["models"]["A"].items():
        f = flipped["evaluation"]["models"]["A"][name]
        assert f["threshold"] == m["threshold"], name
        assert f["validation"] == m["validation"], name
    best = metrics["best_model"]["name"]
    assert (
        flipped["evaluation"]["models"]["A"][best]["test"]["pr_auc"]
        != metrics["evaluation"]["models"]["A"][best]["test"]["pr_auc"]
    )


def test_outputs_written(evaluated: tuple) -> None:
    metrics, config = evaluated
    paths = config["paths"]
    for name in metrics["evaluation"]["figures"].values():
        assert (paths["figures_dir"] / name).stat().st_size > 0
    card = paths["model_card"].read_text()
    best = metrics["best_model"]["name"]
    test_pr = metrics["evaluation"]["models"]["A"][best]["test"]["pr_auc"]
    assert f"{test_pr:.4f}" in card and "Synthetic data" in card
    leak = paths["leakage_report"].read_text()
    assert f"{metrics['evaluation']['leakage']['test']['B']['pr_auc']:.4f}" in leak
    top = paths["top_flagged"].read_text().splitlines()
    assert top[0].endswith("reason_1,reason_2,reason_3")
    assert len(top) == 1 + config["evaluation"]["top_flagged"]
