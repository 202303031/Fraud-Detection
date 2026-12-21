"""Dashboard: every page runs on a throwaway project (synthetic model + reports), bad uploads
get a friendly error, missing artifacts give an instruction, and data/ is never opened."""

import builtins
import io
import shutil
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
import yaml
from streamlit.testing.v1 import AppTest

from fraud_detection.config import REPO_ROOT, load_config
from fraud_detection.dashboard import data as d
from fraud_detection.features.pandas_features import InvalidInputError
from fraud_detection.models import evaluate as ev
from fraud_detection.models import train as tr
from tests.synthetic import build_project

APP = REPO_ROOT / "app"
PAGES = {
    "overview": APP / "views" / "1_overview.py",
    "data_quality": APP / "views" / "2_data_quality.py",
    "performance": APP / "views" / "3_model_performance.py",
    "score": APP / "views" / "4_score_transactions.py",
}
TIMEOUT = 60


def _write_config(config: dict[str, Any], path: Path) -> Path:
    dumped = {k: v for k, v in config.items() if k != "config_file"}
    dumped["paths"] = {k: str(v) for k, v in config["paths"].items()}
    path.write_text(yaml.safe_dump(dumped), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def project(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    """Synthetic model + metrics + threshold table; the two committed Phase 2/3 reports are
    copied in, so the app reads nothing from the real reports/ or models/."""
    out = tmp_path_factory.mktemp("dashboard")
    config = build_project(out, poison_test=False)
    tr.run(config)
    ev.run(config)
    real = load_config()["paths"]
    for key in ("eda_summary", "data_quality_report"):
        shutil.copy(real[key], out / real[key].name)
        config["paths"][key] = out / real[key].name
    config["config_file"] = _write_config(config, out / "config.yaml")
    return config


@pytest.fixture
def app_env(project: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    monkeypatch.setenv(d.CONFIG_ENV, str(project["config_file"]))
    return project


def _run(page: str, **query: str) -> AppTest:
    at = AppTest.from_file(str(PAGES[page]), default_timeout=TIMEOUT)
    for k, v in query.items():
        at.query_params[k] = v
    return at.run()


# --- pages ----------------------------------------------------------------------------------


@pytest.mark.parametrize("page", list(PAGES))
def test_every_page_runs_without_exceptions(app_env: dict, page: str) -> None:
    at = _run(page)
    assert not at.exception, [e.value for e in at.exception]
    assert not at.error


def test_entrypoint_runs_default_page(app_env: dict) -> None:
    # A pages/ folder next to the entrypoint would switch Streamlit to legacy mode (D7.2).
    assert not (APP / "pages").exists()
    at = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=TIMEOUT).run()
    assert not at.exception
    assert at.title[0].value == "Overview"


def test_overview_kpis_come_from_eda_summary(app_env: dict) -> None:
    eda = d.read_json("eda_summary", app_env)
    metrics = {m.label: m.value for m in _run("overview").metric}
    assert metrics["Transactions"] == f"{eda['rows']:,}"
    assert metrics["Amount at risk"] == f"{eda['amount_totals']['fraud_total']:,.0f}"


def test_data_quality_renders_report_tables(app_env: dict) -> None:
    at = _run("data_quality")
    assert len(at.dataframe) == 2  # checks table + fraud-by-type table
    checks = at.dataframe[0].value
    assert "Rows affected" in checks.columns
    assert pd.api.types.is_numeric_dtype(checks["Rows affected"])


def test_performance_slider_updates_numbers(app_env: dict) -> None:
    at = _run("performance")
    summary = d.performance_summary(d.read_json("metrics", app_env))
    test_at = summary["splits"]["test"]["at_threshold"]
    first = {m.label: m.value for m in at.metric}
    assert first["Precision"] == f"{test_at['precision']:.4f}"
    assert first["Flagged"] == f"{test_at['flagged']:,}"
    highest = float(d.curve_for(d.read_csv("threshold_curve", app_env), "test")["threshold"].max())
    at.select_slider[0].set_value(highest).run()
    moved = {m.label: m.value for m in at.metric}
    assert not at.exception
    assert moved["Flagged"] != first["Flagged"] or moved["Precision"] != first["Precision"]
    assert any("Base rate differs" in w.value for w in at.warning)


def test_score_page_scores_sample_from_query_param(app_env: dict) -> None:
    at = _run("score", sample="1")
    assert not at.exception and not at.error
    top = at.dataframe[0].value
    assert top["risk_score"].is_monotonic_decreasing
    assert set(top["type"]) <= {"TRANSFER", "CASH_OUT"}
    for col in ("reason_1", "reason_2", "reason_3"):
        assert top[col].str.len().gt(0).all(), col
    metrics = {m.label: m.value for m in at.metric}
    fixture = pd.read_csv(app_env["paths"]["fixture_csv"])
    assert metrics["Rows in file"] == f"{len(fixture):,}"
    assert metrics["Dropped rows"] == "0"
    assert len(at.get("download_button")) == 1


def test_score_page_bad_upload_shows_friendly_error(app_env: dict) -> None:
    at = _run("score")
    bad = b"foo,bar\n1,2\n"
    at.file_uploader[0].set_value(("bad.csv", bad, "text/csv")).run()
    assert not at.exception
    assert len(at.error) == 1
    assert "can't be scored" in at.error[0].value and "Missing" in at.error[0].value


def test_score_page_good_upload_reports_dropped_rows(app_env: dict) -> None:
    raw = pd.read_csv(app_env["paths"]["fixture_csv"])
    raw.loc[raw.index[:3], "amount"] = -1.0
    at = _run("score")
    at.file_uploader[0].set_value(("mine.csv", raw.to_csv(index=False).encode(), "text/csv"))
    at.run()
    assert not at.exception and not at.error
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Dropped rows"] == "3"


def test_missing_artifacts_show_make_hint(
    project: dict, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    empty = {**project, "paths": dict(project["paths"])}
    for key in ("eda_summary", "data_quality_report", "metrics", "threshold_curve"):
        empty["paths"][key] = tmp_path / f"missing_{key}"
    empty["paths"]["reports_dir"] = tmp_path
    monkeypatch.setenv(d.CONFIG_ENV, str(_write_config(empty, tmp_path / "config.yaml")))
    for page, hint in [
        ("overview", "make eda"),
        ("data_quality", "make etl"),
        ("performance", "make train"),
        ("score", "make train"),
    ]:
        at = _run(page)
        assert not at.exception, page
        assert any(hint in i.value for i in at.info), page


def test_app_never_opens_data_dir(app_env: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[Path] = []
    real_open, real_io_open = builtins.open, io.open

    def spy(open_fn):
        def wrapped(file, *args, **kwargs):
            if isinstance(file, str | Path):
                opened.append(Path(file).resolve())
            return open_fn(file, *args, **kwargs)

        return wrapped

    monkeypatch.setattr(builtins, "open", spy(real_open))
    monkeypatch.setattr(io, "open", spy(real_io_open))
    for page in PAGES:
        assert not _run(page, sample="1").exception
    data_dir = (REPO_ROOT / "data").resolve()
    assert opened, "spy recorded nothing"
    assert not [p for p in opened if p.is_relative_to(data_dir)]


# --- data helpers ---------------------------------------------------------------------------


def test_guard_path_refuses_data_dir() -> None:
    config = load_config()
    with pytest.raises(PermissionError):
        d.guard_path(config["paths"]["raw_csv"], config)
    with pytest.raises(PermissionError):
        d.guard_path(config["paths"]["clean_parquet"], config)
    assert d.guard_path(config["paths"]["metrics"], config) == config["paths"]["metrics"]


def test_read_upload_turns_parser_errors_into_invalid_input() -> None:
    with pytest.raises(InvalidInputError):
        d.read_upload(b"")
    with pytest.raises(InvalidInputError):
        d.read_upload(b"\xff\xfe\x00bad")


def test_parse_markdown_tables_and_numbers() -> None:
    md = "# Title\n\nIntro text.\n\n| Check | Rows |\n|---|---:|\n| `a` | 1,234 |\n| b | 0 |\n"
    blocks = d.parse_markdown(md)
    assert [k for k, _ in blocks] == ["heading", "text", "table"]
    table = blocks[2][1]
    assert table["Check"].tolist() == ["a", "b"]
    assert table["Rows"].tolist() == [1234, 0]


def test_threshold_rows_match_metrics_at_chosen_threshold(app_env: dict) -> None:
    summary = d.performance_summary(d.read_json("metrics", app_env))
    curve = d.read_csv("threshold_curve", app_env)
    for split in ("validation", "test"):
        row = d.row_at(d.curve_for(curve, split), summary["threshold"])
        expected = summary["splits"][split]["at_threshold"]
        cm = d.confusion_frame(row).set_index("cell")["count"].to_dict()
        assert cm == expected["confusion_matrix"]
        assert row["precision"] == pytest.approx(expected["precision"], abs=1e-6)
        assert row["recall"] == pytest.approx(expected["recall"], abs=1e-6)
