"""Download the PaySim dataset from Kaggle and verify it.

Run with ``make data`` or ``python -m fraud_detection.data.download``.
"""

from __future__ import annotations

import hashlib
import json
import logging
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
from dotenv import load_dotenv

from fraud_detection.config import REPO_ROOT, load_config

logger = logging.getLogger(__name__)

AUTH_HELP = """
Kaggle authentication failed. To fix it, do ONE of the following:

  1. Kaggle -> Settings -> API -> "Create New Token". This downloads kaggle.json.
     Move it to ~/.kaggle/kaggle.json
     (Windows: C:\\Users\\<you>\\.kaggle\\kaggle.json), then run: chmod 600 ~/.kaggle/kaggle.json

  2. Or copy .env.example to .env and fill in KAGGLE_USERNAME and KAGGLE_KEY.

Then run `make data` again.
"""


class KaggleAuthError(RuntimeError):
    """Raised when Kaggle rejects or is missing credentials."""


class DatasetVerificationError(RuntimeError):
    """Raised when the CSV does not match the expected shape."""


def count_rows(csv_path: Path, chunk_size: int = 1 << 24) -> int:
    """Count data rows (excluding the header) by counting newlines in binary chunks."""
    newlines = 0
    last_byte = b"\n"
    with csv_path.open("rb") as fh:
        while chunk := fh.read(chunk_size):
            newlines += chunk.count(b"\n")
            last_byte = chunk[-1:]
    if last_byte != b"\n":  # final line has no trailing newline
        newlines += 1
    return max(newlines - 1, 0)


def read_header(csv_path: Path) -> list[str]:
    """Return the column names from the CSV header line."""
    with csv_path.open(encoding="utf-8") as fh:
        return fh.readline().strip().split(",")


def count_fraud(csv_path: Path, label_column: str = "isFraud") -> int:
    """Count rows whose label column equals 1, reading the file in chunks."""
    total = 0
    for chunk in pd.read_csv(csv_path, usecols=[label_column], chunksize=1_000_000):
        total += int(chunk[label_column].sum())
    return total


def sha256_file(path: Path, chunk_size: int = 1 << 24) -> str:
    """Return the SHA-256 hex digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def find_csv(folder: Path) -> Path:
    """Return the single CSV inside a downloaded dataset folder."""
    csvs = sorted(folder.rglob("*.csv"))
    if not csvs:
        raise FileNotFoundError(f"No CSV file found in {folder}")
    if len(csvs) > 1:
        logger.warning("Several CSVs found, using the largest: %s", [c.name for c in csvs])
    return max(csvs, key=lambda p: p.stat().st_size)


def is_auth_error(exc: BaseException) -> bool:
    """True if an exception from kagglehub means missing or rejected credentials."""
    from kagglehub import exceptions as kh_exc

    if isinstance(exc, kh_exc.UnauthenticatedError | kh_exc.CredentialError):
        return True
    response = getattr(exc, "response", None)
    return getattr(response, "status_code", None) in (401, 403)


def download_from_kaggle(slug: str) -> Path:
    """Download a Kaggle dataset with kagglehub and return the path of its CSV."""
    import kagglehub

    logger.info("Downloading %s from Kaggle (about 470 MB, this can take a few minutes)", slug)
    try:
        folder = Path(kagglehub.dataset_download(slug))
    except Exception as exc:
        if is_auth_error(exc):
            raise KaggleAuthError(str(exc)) from exc
        raise
    return find_csv(folder)


def verify_csv(csv_path: Path, config: dict[str, Any]) -> dict[str, Any]:
    """Check columns and row count against the config; return dataset statistics."""
    dataset = config["dataset"]
    expected_columns: list[str] = dataset["expected_columns"]
    expected_rows: int = dataset["expected_rows"]

    columns = read_header(csv_path)
    if columns != expected_columns:
        raise DatasetVerificationError(
            f"Unexpected columns.\n  expected: {expected_columns}\n  found:    {columns}"
        )

    rows = count_rows(csv_path)
    if rows != expected_rows:
        raise DatasetVerificationError(f"Expected {expected_rows:,} rows, found {rows:,}")

    fraud_rows = count_fraud(csv_path)
    if fraud_rows == 0:
        raise DatasetVerificationError("No fraud rows found (isFraud == 1)")

    logger.info("Verified: %d rows, %d columns, %d fraud rows", rows, len(columns), fraud_rows)
    return {"rows": rows, "columns": columns, "fraud_rows": fraud_rows}


def write_dataset_info(csv_path: Path, stats: dict[str, Any], config: dict[str, Any]) -> Path:
    """Write DATASET_INFO.json next to the raw CSV."""
    slug = config["dataset"]["kaggle_slug"]
    info = {
        "source": f"https://www.kaggle.com/datasets/{slug}",
        "kaggle_slug": slug,
        "download_date": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "file": str(csv_path.relative_to(REPO_ROOT)),
        "rows": stats["rows"],
        "columns": stats["columns"],
        "fraud_rows": stats["fraud_rows"],
        "fraud_rate": stats["fraud_rows"] / stats["rows"],
        "file_size_bytes": csv_path.stat().st_size,
        "sha256": sha256_file(csv_path),
    }
    info_path: Path = config["paths"]["dataset_info"]
    info_path.write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    logger.info("Wrote %s", info_path)
    return info_path


def already_downloaded(csv_path: Path, config: dict[str, Any]) -> bool:
    """True if the CSV exists and its row count matches the expected count."""
    if not csv_path.exists():
        return False
    rows = count_rows(csv_path)
    expected = config["dataset"]["expected_rows"]
    if rows == expected:
        return True
    logger.warning("%s has %d rows, expected %d: downloading again", csv_path, rows, expected)
    return False


def run(config: dict[str, Any] | None = None) -> int:
    """Download (if needed) and verify the dataset. Returns a process exit code."""
    config = config or load_config()
    csv_path: Path = config["paths"]["raw_csv"]
    info_path: Path = config["paths"]["dataset_info"]

    have_csv = already_downloaded(csv_path, config)
    if have_csv and info_path.exists():
        logger.info("%s already present with the expected row count: skipping", csv_path)
        return 0

    if not have_csv:
        try:
            source = download_from_kaggle(config["dataset"]["kaggle_slug"])
        except KaggleAuthError as exc:
            logger.error("Kaggle said: %s", exc)
            print(AUTH_HELP, file=sys.stderr)
            return 2
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        logger.info("Copying %s -> %s", source, csv_path)
        shutil.copyfile(source, csv_path)

    try:
        stats = verify_csv(csv_path, config)
    except DatasetVerificationError as exc:
        logger.error("Dataset verification failed: %s", exc)
        return 1
    write_dataset_info(csv_path, stats, config)
    return 0


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    load_dotenv(REPO_ROOT / ".env")
    sys.exit(run())


if __name__ == "__main__":
    main()
