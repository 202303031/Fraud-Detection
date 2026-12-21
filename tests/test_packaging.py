"""The Docker image's requirements stay in step with the pinned project requirements."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_pins(path: Path) -> dict[str, str]:
    pins = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            name, version = line.split("==")
            pins[name.lower()] = version
    return pins


def test_app_requirements_are_pinned_like_requirements_txt() -> None:
    app = read_pins(ROOT / "requirements-app.txt")
    full = read_pins(ROOT / "requirements.txt")
    assert app, "requirements-app.txt is empty"
    assert {name: full.get(name) for name in app} == app


def test_dockerignore_excludes_data_and_secrets() -> None:
    ignored = set((ROOT / ".dockerignore").read_text(encoding="utf-8").split())
    assert {"data", ".env", "kaggle.json", ".venv", ".git"} <= ignored
    assert not {"models", "reports"} & ignored
