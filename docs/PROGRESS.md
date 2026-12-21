# Progress

## Current state
- Current phase: 3
- Status: DONE – WAITING FOR HUMAN APPROVAL
- Last updated: 2026-12-21
- Next action: owner approval to push and start Phase 4 (feature engineering)

## Phase tracker
| Phase | Name | Status | Date done | Commit |
|---|---|---|---|---|
| 0 | Setup and context system | ✅ | 2026-12-21 | 73992ed |
| 1 | Data acquisition | ✅ | 2026-12-21 | ed3deda |
| 2 | PySpark ETL and validation | ✅ | 2026-12-21 | af8592c |
| 3 | EDA | ✅ | 2026-12-21 | 29c791f |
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
- PaySim CSV verified: 6,362,620 rows, 11 columns, 8,213 fraud rows, 493,534,783 bytes
  (from `data/raw/DATASET_INFO.json`, Phase 1).
- Kaggle serves this public dataset anonymously: `make data` works with no credentials, and
  wrong credentials still download instead of failing (Phase 1).
- ETL on the full data: 6,362,620 rows in and out, 0 dropped; no nulls, negative amounts,
  unknown types, out-of-range steps or duplicate rows (Phase 2, `reports/data_quality_report.md`).
- Fraud appears only in CASH_OUT (4,116) and TRANSFER (4,097); `isFlaggedFraud` fires on
  16 TRANSFER rows only (Phase 2).
- Origin balances are unreliable: 79.8050% of rows fail `oldbalanceOrg - amount ==
  newbalanceOrig`, 32.8319% have both origin balances 0 with amount > 0 (Phase 2).
- All 2,151,495 PAYMENT rows go to merchants, and every merchant destination has both
  balances 0 (Phase 2).
- Full ETL runs in about 11 s locally (local[*], 4g driver); clean.parquet is 244 MB (Phase 2).
- Fraud is confined to TRANSFER and CASH_OUT, 2,770,409 rows in scope (Phase 3, F3.2).
- In 97.82% of fraud rows amount == full origin balance: balance features leak (Phase 3, F3.6).
- Fraud rate by hour peaks at 22.30% (hour 5); fraud volume is flat over time (Phase 3, F3.4).
- Benford: fraud amounts conform better (MAD 0.00414) than normal (0.01425) (Phase 3, F3.5).

## Known issues / open questions
- (Resolved in Phase 3, F3.7) CASH_IN balance mismatches are 100% by definition.
- The Kaggle auth-failure message can't be triggered for real against this public dataset; it
  is covered by `tests/test_download.py::test_run_auth_failure_prints_help_and_exits_nonzero`.
- graphify hooks use an absolute path to `.venv/bin/graphify`, so they live in the
  gitignored `.claude/settings.local.json`; on a fresh clone run `graphify claude install`
  and move its hooks there. The committed `.claude/settings.json` holds only attribution settings.

## Session log (newest first)
### 2026-12-21 – Phase 3 (completed)
- Done: `src/fraud_detection/eda.py` (summaries, Benford test with Nigrini MAD, 7 figure
  functions, `summarize`), `notebooks/01_eda.ipynb` (calls eda.py only), `make eda` executes
  the notebook (10/10 cells, no errors, ~6 s); 7 figures; `reports/eda_summary.json`;
  8 findings F3.1-F3.8 in DECISIONS.md; 47 tests pass.
- Files changed: src/fraud_detection/eda.py, tests/test_eda.py, notebooks/01_eda.ipynb,
  reports/figures/0*.png, reports/eda_summary.json, config/config.yaml, Makefile, docs.
- Next: Phase 4 after owner approval.

### 2026-12-21 – Phase 2 (completed)
- Done: `spark_session.py`, `quality_checks.py` (9 row checks in one pass + duplicates +
  fraud by type + schema checks), `etl_pipeline.py` (explicit schema, drop hard failures,
  snake_case, hour_of_day/day/is_merchant_dest, Parquet by type, report, row-count invariant
  with independently counted drops); fixture CSV (2,004 rows, generator script with seed 42);
  32 tests pass; `make etl` run on the full data.
- Files changed: src/fraud_detection/etl/*, tests/conftest.py, tests/test_quality_checks.py,
  tests/test_etl_pipeline.py, tests/fixtures/*, config/config.yaml, Makefile,
  reports/data_quality_report.md, docs.
- Next: Phase 3 after owner approval.

### 2026-12-21 – Phase 1 (completed)
- Done: `download.py` (skip if present, kagglehub download, verify columns/rows/fraud, write
  DATASET_INFO.json with SHA-256, auth-failure help + exit code 2); `make data` wired;
  8 new tests (11 total pass); real run took about 47 s, second run skipped; `git status` shows
  no data files.
- Files changed: src/fraud_detection/data/download.py, tests/test_download.py, Makefile, docs.
- Next: Phase 2 after owner approval.

### 2026-12-21 – Phase 0 (completed)
- Done: all DoD checks verified: fresh-venv install of requirements.txt, core imports,
  Java 17.0.21.1, Spark smoke test (`spark.range(5).count() == 5`), docs and graph present,
  commits have no attribution trailer. graphify hooks moved to `.claude/settings.local.json`;
  `.gitignore` anchored to `/data/` so `src/fraud_detection/data/` is tracked.
- Files changed: docs/PROGRESS.md, docs/DECISIONS.md, README.md, .gitignore, graphify-out/.
- Next: Phase 1.

### 2026-12-21 – Phase 0
- Done: Java 17 available (Homebrew openjdk@17); requirements installed in `.venv` and
  verified in a fresh venv; Makefile; graphify installed, graph built, `graphify claude install`
  run; PROGRESS.md and DECISIONS.md created; `make test` (3 passed) and `make lint` clean.
- Files changed: Makefile, docs/PROGRESS.md, docs/DECISIONS.md, .gitignore, CLAUDE.md
  (graphify section), .claude/settings.json, .claude/settings.local.json (graphify hooks), graphify-out/.
- Decisions (details in DECISIONS.md): D0.1–D0.4.
- Next: set git identity, first commit, final DoD check, then ask for Phase 1 approval.
