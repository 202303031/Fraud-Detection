"""Streamlit glue shared by the pages: cached loaders and friendly messages.

Caches are keyed on the file path and its modification time, so re-running ``make evaluate``
shows the new numbers without restarting the app.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st
from sklearn.pipeline import Pipeline

from fraud_detection.dashboard import data as d


def config() -> dict[str, Any]:
    return d.app_config()


@st.cache_data(show_spinner=False)
def _read_json(path: str, mtime_ns: int) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def _read_text(path: str, mtime_ns: int) -> str:
    return Path(path).read_text(encoding="utf-8")


@st.cache_data(show_spinner=False)
def _read_csv(path: str, mtime_ns: int) -> pd.DataFrame:
    return pd.read_csv(path)


@st.cache_resource(show_spinner="Loading model...")
def _load_model(path: str, mtime_ns: int) -> Pipeline:
    return d.load_model(Path(path))


def _key(key: str, cfg: dict[str, Any]) -> tuple[str, int]:
    path = d.artifact_path(key, cfg)
    return str(path), path.stat().st_mtime_ns


def load_json(key: str, cfg: dict[str, Any]) -> dict[str, Any]:
    return _read_json(*_key(key, cfg))


def load_text(key: str, cfg: dict[str, Any]) -> str:
    return _read_text(*_key(key, cfg))


def load_csv(key: str, cfg: dict[str, Any]) -> pd.DataFrame:
    return _read_csv(*_key(key, cfg))


def load_model(cfg: dict[str, Any]) -> Pipeline:
    path = d.model_path(load_json("metrics", cfg), cfg)
    return _load_model(str(path), path.stat().st_mtime_ns)


@contextmanager
def friendly_missing() -> Iterator[None]:
    """Turn a missing report or model into a short instruction and stop the page."""
    try:
        yield
    except d.MissingArtifactError as exc:
        st.info(
            f"**{exc.what.capitalize()}** is not available yet (`{exc.path.name}`).\n\n"
            f"Run `{exc.hint}` first, then reload this page.",
            icon=":material/info:",
        )
        st.stop()
