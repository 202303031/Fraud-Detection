import json
from pathlib import Path
from typing import Any

import pytest

from fraud_detection.config import load_config
from fraud_detection.data import download

HEADER = (
    "step,type,amount,nameOrig,oldbalanceOrg,newbalanceOrig,"
    "nameDest,oldbalanceDest,newbalanceDest,isFraud,isFlaggedFraud"
)
ROWS = [
    "1,PAYMENT,9839.64,C1231006815,170136.0,160296.36,M1979787155,0.0,0.0,0,0",
    "1,TRANSFER,181.0,C1305486145,181.0,0.0,C553264065,0.0,0.0,1,0",
    "1,CASH_OUT,181.0,C840083671,181.0,0.0,C38997010,21182.0,0.0,1,0",
]


@pytest.fixture
def tmp_config(tmp_path: Path) -> dict[str, Any]:
    """Config whose paths point into tmp_path and whose expected row count fits ROWS."""
    config = load_config()
    config["paths"]["raw_csv"] = tmp_path / "raw" / "paysim.csv"
    config["paths"]["dataset_info"] = tmp_path / "raw" / "DATASET_INFO.json"
    config["dataset"]["expected_rows"] = len(ROWS)
    return config


def write_csv(
    path: Path, header: str = HEADER, rows: list[str] = ROWS, newline: bool = True
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join([header, *rows]) + ("\n" if newline else ""), encoding="utf-8")
    return path


@pytest.mark.parametrize("newline", [True, False])
def test_count_rows_excludes_header(tmp_path: Path, newline: bool) -> None:
    csv_path = write_csv(tmp_path / "a.csv", newline=newline)
    assert download.count_rows(csv_path) == len(ROWS)


def test_verify_csv_returns_stats(tmp_path: Path, tmp_config: dict[str, Any]) -> None:
    csv_path = write_csv(tmp_path / "a.csv")
    stats = download.verify_csv(csv_path, tmp_config)
    assert stats["rows"] == 3
    assert stats["fraud_rows"] == 2


def test_verify_csv_rejects_wrong_columns(tmp_path: Path, tmp_config: dict[str, Any]) -> None:
    csv_path = write_csv(tmp_path / "a.csv", header=HEADER.replace("amount", "amt"))
    with pytest.raises(download.DatasetVerificationError, match="Unexpected columns"):
        download.verify_csv(csv_path, tmp_config)


def test_verify_csv_rejects_wrong_row_count(tmp_path: Path, tmp_config: dict[str, Any]) -> None:
    csv_path = write_csv(tmp_path / "a.csv", rows=ROWS[:2])
    with pytest.raises(download.DatasetVerificationError, match="rows"):
        download.verify_csv(csv_path, tmp_config)


def test_run_downloads_verifies_and_writes_info(
    tmp_path: Path, tmp_config: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    source = write_csv(tmp_path / "kaggle_cache" / "PS_log.csv")
    monkeypatch.setattr(download, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(download, "download_from_kaggle", lambda slug: source)

    assert download.run(tmp_config) == 0
    info = json.loads(tmp_config["paths"]["dataset_info"].read_text())
    assert info["rows"] == 3
    assert info["fraud_rows"] == 2
    assert info["sha256"] == download.sha256_file(tmp_config["paths"]["raw_csv"])


def test_run_skips_when_already_downloaded(
    tmp_config: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    write_csv(tmp_config["paths"]["raw_csv"])
    tmp_config["paths"]["dataset_info"].write_text("{}")

    def fail(slug: str) -> Path:
        raise AssertionError("download should have been skipped")

    monkeypatch.setattr(download, "download_from_kaggle", fail)
    assert download.run(tmp_config) == 0


def test_run_auth_failure_prints_help_and_exits_nonzero(
    tmp_config: dict[str, Any], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    def raise_auth(slug: str) -> Path:
        raise download.KaggleAuthError("401 Unauthorized")

    monkeypatch.setattr(download, "download_from_kaggle", raise_auth)
    assert download.run(tmp_config) == 2
    err = capsys.readouterr().err
    assert "Create New Token" in err
    assert "KAGGLE_USERNAME" in err
