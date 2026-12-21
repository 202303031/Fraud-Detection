"""predict.py scores a raw CSV: risk_score and 3 reasons per row; bad input fails clearly."""

from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from fraud_detection.models import predict
from fraud_detection.models import train as tr
from tests.synthetic import build_project


@pytest.fixture(scope="module")
def trained_config(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    config = build_project(tmp_path_factory.mktemp("predict"), poison_test=False)
    tr.run(config)
    return config


def test_scores_fixture_csv(trained_config: dict, fixture_csv: Path) -> None:
    raw = pd.read_csv(fixture_csv)
    out = predict.score_transactions(raw, config=trained_config)
    assert len(out) == len(raw) and out.attrs["dropped_rows"] == 0
    assert list(out.columns[: len(raw.columns)]) == list(raw.columns)
    scored = out[out["scored"]]
    assert set(scored["type"]) == {"TRANSFER", "CASH_OUT"}
    assert scored["risk_score"].between(0, 1).all()
    for col in ("reason_1", "reason_2", "reason_3"):
        assert scored[col].str.len().gt(0).all(), col
    assert (out.loc[~out["scored"], "risk_score"] == 0).all()
    assert out.loc[~out["scored"], "reason_1"].str.startswith("Not scored").all()


def test_cli_writes_csv(
    trained_config: dict, fixture_csv: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(predict, "load_config", lambda: trained_config)
    out_path = tmp_path / "scored.csv"
    predict.main([str(fixture_csv), "--output", str(out_path)])
    assert {"risk_score", "reason_1", "reason_2", "reason_3"} <= set(pd.read_csv(out_path).columns)


def test_wrong_columns_raise_invalid_input(trained_config: dict) -> None:
    bad = pd.DataFrame({"foo": [1], "bar": [2]})
    with pytest.raises(predict.InvalidInputError, match="Missing required columns"):
        predict.score_transactions(bad, config=trained_config)
