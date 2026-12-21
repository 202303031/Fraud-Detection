"""Load the project configuration from ``config/config.yaml``."""

from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)

REPO_ROOT: Path = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH: Path = REPO_ROOT / "config" / "config.yaml"


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Read the YAML config and return it as a dict.

    Every entry under ``paths`` is resolved to an absolute ``Path`` relative to the
    repository root, so callers never depend on the current working directory.
    """
    config_path = Path(path) if path is not None else DEFAULT_CONFIG_PATH
    with config_path.open(encoding="utf-8") as fh:
        config: dict[str, Any] = yaml.safe_load(fh)

    config["paths"] = {
        key: (REPO_ROOT / value).resolve() for key, value in config.get("paths", {}).items()
    }
    logger.debug("Loaded config from %s", config_path)
    return config


@lru_cache(maxsize=1)
def get_config() -> dict[str, Any]:
    """Return the default config, loaded once per process."""
    return load_config()
