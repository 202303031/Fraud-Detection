# Progress

## Current state
- Current phase: 0
- Status: IN PROGRESS
- Last updated: 2026-12-21
- Next action: final DoD check, then ask for Phase 1 approval

## Phase tracker
| Phase | Name | Status | Date done | Commit |
|---|---|---|---|---|
| 0 | Setup and context system | 🟨 | | |
| 1 | Data acquisition | ⬜ | | |
| 2 | PySpark ETL and validation | ⬜ | | |
| 3 | EDA | ⬜ | | |
| 4 | Feature engineering | ⬜ | | |
| 5 | Modelling | ⬜ | | |
| 6 | Evaluation and explainability | ⬜ | | |
| 7 | Streamlit dashboard | ⬜ | | |
| 8 | Quality, packaging, README | ⬜ | | |

## Key facts learned (append only)
- Environment: Python 3.11.15 (`.venv`, managed by `uv`), PySpark 3.5.10, scikit-learn 1.9.1,
  pandas 3.1.2, shap 0.51.0, streamlit 1.68.0 (Phase 0).
- Java 17 is Homebrew `openjdk@17` 17.0.21.1; system default is Java 26, which PySpark 3.5
  does not support. Use `make` targets (they export `JAVA_HOME`) or set
  `JAVA_HOME=$(brew --prefix openjdk@17)` (Phase 0). A local Spark smoke test ran on 17.0.21.1.
- `/usr/libexec/java_home -v 17` returns Java 26 on this machine; don't rely on it (Phase 0).

## Known issues / open questions
- graphify hooks use an absolute path to `.venv/bin/graphify`, so they live in the
  gitignored `.claude/settings.local.json`; on a fresh clone run `graphify claude install`
  and move its hooks there. The committed `.claude/settings.json` holds only attribution settings.
- git `user.name`/`user.email` are not set globally; the owner should set them.

## Session log (newest first)
### 2026-12-21 – Phase 0
- Done: Java 17 available (Homebrew openjdk@17); requirements installed in `.venv` and
  verified in a fresh venv; Makefile; graphify installed, graph built, `graphify claude install`
  run; PROGRESS.md and DECISIONS.md created; `make test` (3 passed) and `make lint` clean.
- Files changed: Makefile, docs/PROGRESS.md, docs/DECISIONS.md, .gitignore, CLAUDE.md
  (graphify section), .claude/settings.json, .claude/settings.local.json (graphify hooks), graphify-out/.
- Decisions (details in DECISIONS.md): D0.1–D0.4.
- Next: set git identity, first commit, final DoD check, then ask for Phase 1 approval.
