from pathlib import Path

from fraud_detection.config import REPO_ROOT, load_config


def test_config_loads_with_fixed_seed() -> None:
    config = load_config()
    assert config["project"]["random_seed"] == 42


def test_paths_are_absolute_and_inside_repo() -> None:
    config = load_config()
    for path in config["paths"].values():
        assert isinstance(path, Path)
        assert path.is_absolute()
        assert REPO_ROOT in path.parents


def test_split_ratios_sum_to_one() -> None:
    split = load_config()["split"]
    assert abs(split["train"] + split["validation"] + split["test"] - 1.0) < 1e-9
