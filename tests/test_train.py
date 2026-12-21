"""Modelling: train-only downsampling, no test rows, no `day`/leaky inputs, metrics schema."""

import json
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
import pytest

from fraud_detection.config import load_config
from fraud_detection.features.build_features import FORBIDDEN_IN_A
from fraud_detection.models import train as tr
from tests.synthetic import SPLIT_SIZES, TEST_FIRST_STEP, build_project, make_split


@pytest.fixture(scope="module")
def fixture_config(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    return build_project(tmp_path_factory.mktemp("train"), poison_test=True)


@pytest.fixture(scope="module")
def trained(fixture_config: dict[str, Any]) -> dict[str, Any]:
    calls: list[list[str]] = []
    original = tr.load_splits

    def spy(path: Path, columns: list[str], splits: Any) -> pd.DataFrame:
        calls.append(list(splits))
        return original(path, columns, splits)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(tr, "load_splits", spy)
        metrics = tr.run(fixture_config)
    return {"metrics": metrics, "load_calls": calls}


# --- no test rows -------------------------------------------------------------------------


def test_loader_refuses_test_split(fixture_config: dict[str, Any]) -> None:
    for splits in (["test"], ["train", "test"], ["validation", "test"]):
        with pytest.raises(tr.ForbiddenSplitError):
            tr.load_splits(fixture_config["paths"]["features_a"], ["hour_of_day"], splits)


def test_loader_returns_no_test_rows(fixture_config: dict[str, Any]) -> None:
    df = tr.load_splits(
        fixture_config["paths"]["features_a"],
        tr.model_features("A", fixture_config),
        tr.MODELLING_SPLITS,
    )
    assert set(df["split"]) == {"train", "validation"}
    assert df["step"].max() < TEST_FIRST_STEP
    assert len(df) == SPLIT_SIZES["train"][0] + SPLIT_SIZES["validation"][0]


def test_run_never_requests_test_split(trained: dict[str, Any]) -> None:
    assert trained["load_calls"], "run() must load data through load_splits"
    assert all(set(c) <= {"train", "validation"} for c in trained["load_calls"])
    assert trained["metrics"]["test_split_used"] is False


# --- downsampling -------------------------------------------------------------------------


def test_downsampling_keeps_all_fraud_and_ratio() -> None:
    df = make_split("train", 1000, 20, 1, seed=7)
    out = tr.downsample_negatives(df, ratio=5, seed=42)
    assert out["is_fraud"].sum() == 20
    assert (out["is_fraud"] == 0).sum() == 100
    assert set(out["name_orig"]) <= set(df["name_orig"])
    again = tr.downsample_negatives(df.sample(frac=1, random_state=1), ratio=5, seed=42)
    pd.testing.assert_frame_equal(out, again)  # independent of input row order


def test_downsampling_keeps_everything_when_few_negatives() -> None:
    df = make_split("train", 30, 10, 1, seed=3)
    assert len(tr.downsample_negatives(df, ratio=5, seed=42)) == 30


def test_downsampling_applies_to_train_only(trained: dict[str, Any]) -> None:
    m = trained["metrics"]
    train_fraud = SPLIT_SIZES["train"][1]
    assert m["downsampling"]["fraud_rows"] == train_fraud
    assert m["downsampling"]["normal_rows"] == 5 * train_fraud
    # Validation keeps every row and its real base rate.
    assert m["splits"]["validation"]["rows"] == SPLIT_SIZES["validation"][0]
    assert m["splits"]["validation"]["fraud_rows"] == SPLIT_SIZES["validation"][1]
    assert m["models"]["A"]["random_forest"]["training_rows"] == 6 * train_fraud
    # IsolationForest is fit on all train rows (no label-based sampling).
    assert m["models"]["A"]["isolation_forest"]["training_rows"] == SPLIT_SIZES["train"][0]


# --- model inputs ---------------------------------------------------------------------------


def test_day_and_leaky_columns_absent_from_set_a_inputs() -> None:
    config = load_config()
    cols_a = tr.model_features("A", config)
    assert "day" not in cols_a
    assert not set(cols_a) & set(FORBIDDEN_IN_A)
    assert not any("balance" in c or "flagged" in c for c in cols_a)
    assert "day" not in tr.model_features("B", config)


def test_model_features_rejects_leaky_set_a(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tr, "FEATURES_A", [*tr.FEATURES_A, "old_balance_orig"])
    with pytest.raises(ValueError, match="leaky"):
        tr.model_features("A", load_config())


def test_saved_models_use_declared_inputs(
    trained: dict[str, Any], fixture_config: dict[str, Any]
) -> None:

    m = trained["metrics"]
    models_dir = fixture_config["paths"]["models_dir"]
    for name, entry in m["models"]["A"].items():
        pipe = joblib.load(models_dir / entry["model_file"])
        assert list(pipe.feature_names_in_) == m["feature_sets"]["A"], name


# --- metrics.json -------------------------------------------------------------------------


def test_metrics_json_schema(trained: dict[str, Any], fixture_config: dict[str, Any]) -> None:
    saved = json.loads(fixture_config["paths"]["metrics"].read_text())
    assert saved == trained["metrics"]
    assert set(saved["models"]["A"]) == {*tr.SUPERVISED, *tr.UNSUPERVISED}
    for feature_set, models in saved["models"].items():
        for name, entry in models.items():
            assert {"validation", "params", "training_rows", "training_fraud_rows"} <= set(entry)
            for metric in ("pr_auc", "roc_auc"):
                assert 0.0 <= entry["validation"][metric] <= 1.0, (feature_set, name)
    best = saved["best_model"]["name"]
    assert best != "dummy"
    assert set(saved["models"]["B"]) == {best}
    assert saved["leakage"]["model"] == best
    assert {"train", "validation", "test"} <= set(saved["splits"])
    for split in ("train", "validation", "test"):
        assert set(saved["splits"][split]) >= {"rows", "fraud_rows", "fraud_rate"}
    assert saved["excluded_features"] == ["day"]
