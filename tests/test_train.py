"""Modelling: train-only downsampling, no test rows, no `day`/leaky inputs, metrics schema."""

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from fraud_detection.config import load_config
from fraud_detection.features.build_features import FEATURES_B, FORBIDDEN_IN_A
from fraud_detection.models import train as tr

SPLIT_SIZES = {"train": (300, 10), "validation": (120, 6), "test": (60, 30)}  # (rows, fraud)
TEST_FIRST_STEP = 900


def make_split(split: str, rows: int, fraud: int, first_step: int, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    y = np.zeros(rows, dtype=np.int32)
    y[rng.choice(rows, size=fraud, replace=False)] = 1
    df = pd.DataFrame(
        {
            "step": first_step + np.arange(rows, dtype=np.int32) // 10,
            "type": np.where(rng.random(rows) < 0.5, "TRANSFER", "CASH_OUT"),
            "amount": rng.uniform(1, 1e5, rows).round(2),
            "name_orig": [f"C{split}{i}" for i in range(rows)],
            "name_dest": [f"D{i % 17}" for i in range(rows)],
            "is_fraud": y,
        }
    )
    for col in FEATURES_B:
        df[col] = rng.normal(size=rows) + 2.0 * y  # some signal so metrics are meaningful
    df["day"] = (df["step"] // 24).astype(np.int32)
    df["split"] = split
    if split == "test":
        # Poison: if any test row reached the model inputs, the null check would raise.
        df["log_amount"] = np.nan
    return df


@pytest.fixture(scope="module")
def fixture_config(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    out = tmp_path_factory.mktemp("train")
    first = {"train": 1, "validation": 500, "test": TEST_FIRST_STEP}
    frames = [
        make_split(s, n, f, first[s], seed=i) for i, (s, (n, f)) in enumerate(SPLIT_SIZES.items())
    ]
    full = pd.concat(frames, ignore_index=True)
    for name, cols in [("features_a", "A"), ("features_b", "B")]:
        keep = [c for c in full.columns if cols == "B" or c not in FORBIDDEN_IN_A]
        d = out / f"{name}.parquet"
        d.mkdir()
        pq.write_table(pa.Table.from_pandas(full[keep], preserve_index=False), d / "part-0.parquet")
    summary = {
        "splits": {
            s: {"rows": n, "fraud_rows": f, "fraud_rate": f / n}
            for s, (n, f) in SPLIT_SIZES.items()
        }
    }
    (out / "split_summary.json").write_text(json.dumps(summary))

    config = load_config()
    config["paths"].update(
        features_a=out / "features_a.parquet",
        features_b=out / "features_b.parquet",
        split_summary=out / "split_summary.json",
        models_dir=out / "models",
        metrics=out / "metrics.json",
    )
    config["training"]["negative_to_positive_ratio"] = 5
    config["training"]["grids"] = {
        "dummy": {},
        "logistic_regression": {"C": [0.1, 1.0]},
        "random_forest": {"n_estimators": [10], "max_depth": [3]},
        "hist_gradient_boosting": {"max_iter": [10], "max_leaf_nodes": [7]},
        "isolation_forest": {"n_estimators": [10]},
    }
    return config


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
