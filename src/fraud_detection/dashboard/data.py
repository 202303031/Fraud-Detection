"""Data access and computations for the dashboard. No Streamlit here, so all of it is testable.

The app reads only ``models/``, ``reports/`` and the fixture CSV under ``tests/fixtures/``;
:func:`guard_path` refuses anything else, so the demo never needs the 470 MB raw file.
"""

from __future__ import annotations

import io
import json
import logging
import os
import re
from pathlib import Path
from typing import IO, Any

import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline

from fraud_detection.config import load_config
from fraud_detection.eda import benford_expected
from fraud_detection.features.pandas_features import REQUIRED_RAW_COLUMNS, InvalidInputError
from fraud_detection.models.evaluate import MODEL_LABELS
from fraud_detection.models.predict import score_transactions
from fraud_detection.models.train import load_for_scoring

logger = logging.getLogger(__name__)

# Point the app at another config file (tests use this to run on a throwaway project).
CONFIG_ENV = "FRAUD_DETECTION_CONFIG"
# Query parameter that makes the Score page load the sample file without a click.
SAMPLE_QUERY_PARAM = "sample"

# Which make target produces each artifact, for the "run ... first" message.
MAKE_HINTS = {
    "eda_summary": "make eda",
    "data_quality_report": "make etl",
    "metrics": "make train && make evaluate",
    "threshold_curve": "make evaluate",
    "model": "make train",
    "fixture_csv": "git checkout tests/fixtures",
}


class MissingArtifactError(FileNotFoundError):
    """A report or model the dashboard needs has not been produced yet."""

    def __init__(self, what: str, path: Path, hint: str) -> None:
        self.what, self.path, self.hint = what, path, hint
        super().__init__(f"{what} not found at {path}. Run `{hint}` first.")


# --- config and file access -----------------------------------------------------------------


def app_config() -> dict[str, Any]:
    """The project config, or the file named by the ``FRAUD_DETECTION_CONFIG`` env variable."""
    return load_config(os.environ.get(CONFIG_ENV) or None)


def allowed_roots(config: dict[str, Any]) -> list[Path]:
    """Folders the app may read: models, reports and the test fixtures."""
    paths = config["paths"]
    return [
        Path(paths["models_dir"]).resolve(),
        Path(paths["reports_dir"]).resolve(),
        Path(paths["fixture_csv"]).resolve().parent,
    ]


def guard_path(path: Path, config: dict[str, Any]) -> Path:
    """Return ``path`` resolved, or raise ``PermissionError`` if it is outside the allowed
    roots (in particular anything under ``data/``)."""
    resolved = Path(path).resolve()
    if not any(resolved.is_relative_to(root) for root in allowed_roots(config)):
        raise PermissionError(f"The dashboard may not read {resolved}")
    return resolved


def artifact_path(key: str, config: dict[str, Any]) -> Path:
    """Path of a config ``paths`` entry, checked to exist and to be inside the allowed roots."""
    path = guard_path(config["paths"][key], config)
    if not path.exists():
        raise MissingArtifactError(key.replace("_", " "), path, MAKE_HINTS.get(key, "make all"))
    return path


def read_json(key: str, config: dict[str, Any]) -> dict[str, Any]:
    return json.loads(artifact_path(key, config).read_text(encoding="utf-8"))


def read_text(key: str, config: dict[str, Any]) -> str:
    return artifact_path(key, config).read_text(encoding="utf-8")


def read_csv(key: str, config: dict[str, Any]) -> pd.DataFrame:
    return pd.read_csv(artifact_path(key, config))


def model_path(metrics: dict[str, Any], config: dict[str, Any]) -> Path:
    """File of the best set A model named in ``metrics.json``, checked to exist."""
    entry = metrics["models"]["A"][metrics["best_model"]["name"]]
    path = guard_path(Path(config["paths"]["models_dir"]) / entry["model_file"], config)
    if not path.exists():
        raise MissingArtifactError("model", path, MAKE_HINTS["model"])
    return path


def load_model(path: Path) -> Pipeline:
    return load_for_scoring(path)


# --- overview -------------------------------------------------------------------------------


def overview_kpis(eda: dict[str, Any]) -> dict[str, float]:
    """Headline numbers from ``eda_summary.json``."""
    if "amount_totals" not in eda:
        raise MissingArtifactError(
            "amount totals in eda summary",
            Path("reports/eda_summary.json"),
            MAKE_HINTS["eda_summary"],
        )
    totals = eda["amount_totals"]
    return {
        "transactions": int(eda["rows"]),
        "fraud_rows": int(eda["fraud_rows"]),
        "fraud_rate_pct": float(eda["fraud_rate_pct"]),
        "amount_at_risk": float(totals["fraud_total"]),
        "amount_at_risk_share_pct": float(totals["fraud_share_pct"]),
    }


def fraud_by_type_table(eda: dict[str, Any]) -> pd.DataFrame:
    """One row per transaction type (most fraud first, then most rows): rows, fraud rows,
    fraud rate and share of all fraud."""
    rows = [
        {
            "type": t,
            "rows": int(v["rows"]),
            "fraud_rows": int(v["fraud_rows"]),
            "fraud_rate_pct": float(v["fraud_rate_pct"]),
            "share_of_fraud_pct": float(v["share_of_fraud_pct"]),
        }
        for t, v in eda["fraud_by_type"].items()
    ]
    return pd.DataFrame(rows).sort_values(
        ["fraud_rows", "rows"], ascending=False, ignore_index=True
    )


def benford_table(eda: dict[str, Any]) -> pd.DataFrame:
    """Long table: digit, group (normal / fraud), observed share, Benford expected share,
    plus each group's n, MAD and conformity verdict."""
    expected = benford_expected()
    out = []
    for group in ("normal", "fraud"):
        b = eda["benford"][group]
        for digit, share in b["observed"].items():
            out.append(
                {
                    "digit": int(digit),
                    "group": group,
                    "observed": float(share),
                    "expected": float(expected[int(digit)]),
                    "n": int(b["n"]),
                    "mad": float(b["mad"]),
                    "conformity": b["conformity"],
                }
            )
    return pd.DataFrame(out)


# --- data quality report --------------------------------------------------------------------

_TABLE_SEPARATOR = re.compile(r"^\|\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")


def _cells(line: str) -> list[str]:
    return [c.strip().strip("`") for c in line.strip().strip("|").split("|")]


def _numeric(col: pd.Series) -> pd.Series:
    converted = pd.to_numeric(col.str.replace(",", "", regex=False), errors="coerce")
    return converted if converted.notna().all() else col


def parse_markdown(md: str) -> list[tuple[str, Any]]:
    """Split a Markdown report into blocks: ``("heading", text)``, ``("text", markdown)`` and
    ``("table", DataFrame)``. Table cells with numbers (thousands separators allowed) become
    numeric columns."""
    blocks: list[tuple[str, Any]] = []
    lines, i, text = md.splitlines(), 0, []

    def flush() -> None:
        body = "\n".join(text).strip()
        if body:
            blocks.append(("text", body))
        text.clear()

    while i < len(lines):
        line = lines[i]
        if line.startswith("#"):
            flush()
            blocks.append(("heading", line.lstrip("#").strip()))
        elif line.startswith("|") and i + 1 < len(lines) and _TABLE_SEPARATOR.match(lines[i + 1]):
            flush()
            header, rows = _cells(line), []
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(_cells(lines[i]))
                i += 1
            df = pd.DataFrame(rows, columns=header)
            blocks.append(("table", df.apply(_numeric)))
            continue
        else:
            text.append(line)
        i += 1
    flush()
    return blocks


# --- model performance ----------------------------------------------------------------------


def performance_summary(metrics: dict[str, Any]) -> dict[str, Any]:
    """Best model, its validation-chosen threshold and the base rates behind the caveat."""
    if "evaluation" not in metrics:
        raise MissingArtifactError(
            "evaluation section of metrics.json", Path("reports/metrics.json"), "make evaluate"
        )
    ev = metrics["evaluation"]
    best = ev["best_model"]
    m = ev["models"]["A"][best]
    train_rate = float(metrics["splits"]["train"]["fraud_rate"])
    return {
        "model": best,
        "label": MODEL_LABELS.get(best, best),
        "threshold": float(m["threshold"]["value"]),
        "validation_f1": float(m["threshold"]["validation_f1"]),
        "splits": {s: m[s] for s in ("validation", "test")},
        "train_base_rate": train_rate,
        "test_to_train_base_rate": float(m["test"]["base_rate"]) / train_rate,
        "models_pr_auc": {
            n: {s: float(v[s]["pr_auc"]) for s in ("validation", "test")}
            for n, v in ev["models"]["A"].items()
        },
    }


def curve_for(curve: pd.DataFrame, split: str) -> pd.DataFrame:
    """One split of the threshold table, highest threshold first."""
    part = curve[curve["split"] == split]
    if part.empty:
        raise ValueError(f"No rows for split {split!r} in the threshold table")
    return part.sort_values("threshold", ascending=False, ignore_index=True)


def row_at(curve_split: pd.DataFrame, threshold: float) -> pd.Series:
    """Table row for a threshold that is in the table (the slider only offers those)."""
    hit = curve_split[np.isclose(curve_split["threshold"], threshold, rtol=0, atol=1e-12)]
    if hit.empty:
        raise KeyError(f"Threshold {threshold} is not in the threshold table")
    return hit.iloc[0]


def confusion_frame(row: pd.Series) -> pd.DataFrame:
    """2x2 confusion counts as a long table for the heatmap."""
    cells = [
        ("Normal", "Not flagged", "tn"),
        ("Normal", "Flagged", "fp"),
        ("Fraud", "Not flagged", "fn"),
        ("Fraud", "Flagged", "tp"),
    ]
    return pd.DataFrame(
        [{"actual": a, "predicted": p, "cell": c, "count": int(row[c])} for a, p, c in cells]
    )


# --- scoring --------------------------------------------------------------------------------


def read_upload(source: IO[bytes] | bytes | Path) -> pd.DataFrame:
    """Read an uploaded CSV. Unreadable files raise :class:`InvalidInputError` with a short
    message instead of a parser traceback."""
    if isinstance(source, bytes):
        source = io.BytesIO(source)
    try:
        return pd.read_csv(source)
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as exc:
        raise InvalidInputError(
            f"Could not read the file as CSV ({type(exc).__name__}). Upload a comma-separated "
            f"file with a header row including {REQUIRED_RAW_COLUMNS}."
        ) from exc


def score_upload(
    raw: pd.DataFrame, model: Pipeline, config: dict[str, Any]
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Score with :func:`predict.score_transactions`; return the result and row counts."""
    result = score_transactions(raw, model=model, config=config)
    scored = int(result["scored"].sum())
    counts = {
        "rows_in": len(raw),
        "dropped": int(result.attrs["dropped_rows"]),
        "scored": scored,
        "out_of_scope": len(result) - scored,
    }
    return result, counts


def riskiest(result: pd.DataFrame, n: int) -> pd.DataFrame:
    """The ``n`` highest-risk scored rows, highest first (ties keep input order)."""
    scored = result[result["scored"]]
    return scored.sort_values("risk_score", ascending=False, kind="mergesort").head(n)


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")
