# Progress

## Current state
- Current phase: 8
- Status: DONE – WAITING FOR HUMAN APPROVAL
- Last updated: 2026-12-21
- Next action: owner approval to push the last Phase 8 commits; Phase 9 only if the owner
  picks an optional extra

## Phase tracker
| Phase | Name | Status | Date done | Commit |
|---|---|---|---|---|
| 0 | Setup and context system | ✅ | 2026-12-21 | 73992ed |
| 1 | Data acquisition | ✅ | 2026-12-21 | ed3deda |
| 2 | PySpark ETL and validation | ✅ | 2026-12-21 | af8592c |
| 3 | EDA | ✅ | 2026-12-21 | 29c791f |
| 4 | Feature engineering | ✅ | 2026-12-21 | f5aecd1 |
| 5 | Modelling | ✅ | 2026-12-21 | 46e0ea4 |
| 6 | Evaluation and explainability | ✅ | 2026-12-21 | 1df320d |
| 7 | Streamlit dashboard | ✅ | 2026-12-21 | b6a531e |
| 8 | Quality, packaging, README | ✅ | 2026-12-21 | 4aaa8aa |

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
- Split (Phase 4, `make features`), in-scope TRANSFER + CASH_OUT rows:

  | Split | Steps | Rows | Share | Fraud rows | Fraud rate |
  |---|---|---:|---:|---:|---:|
  | train | 1-323 | 1,951,895 | 70.46% | 3,643 | 0.1866% |
  | validation | 324-377 | 410,437 | 14.82% | 560 | 0.1364% |
  | test | 378-743 | 408,077 | 14.73% | 4,010 | 0.9827% |

- Origins repeat for 0.1463% of accounts; dest unique-senders equals dest count on every row
  (Phase 4, D4.4).
- `day` is not a model input (owner decision D5.1); set A model inputs are 13 columns (Phase 5).
- Train after 20:1 downsampling: 76,503 rows, 3,643 fraud; validation untouched (Phase 5).
- Validation PR-AUC on set A (`reports/metrics.json`): hist_gradient_boosting 0.395798 (best),
  random_forest 0.262711, logistic_regression 0.021707, isolation_forest 0.003509, dummy
  0.001364 (= validation base rate). Same HGB config on set B: 1.0 (leakage, D5.5) (Phase 5).
- Test base rate is 5.265x train (from `reports/split_summary.json`; test rows not loaded).
- `make train` takes about 19 s and is byte-for-byte reproducible; largest model 8.0 MB (Phase 5).
- Test (from `reports/metrics.json`, hist_gradient_boosting): PR-AUC 0.583367, ROC-AUC 0.94213,
  base rate 0.9827%; at the validation threshold precision 0.799801, recall 0.400499, 131.67
  alerts/day; precision@100/500/1000 = 1.0/0.998/0.973; set B test PR-AUC 0.999995 (Phase 6).
- Validation-to-test PR-AUC rise is mostly the base rate; ROC-AUC 0.933185 vs 0.94213 (D6.3).
- `make evaluate` takes about 40 s, reproducible byte for byte; scoring the 2,004-row fixture
  CSV with `predict.py` takes about 1.3 s, no Spark needed (Phase 6).
- Amount at risk (total amount of fraud rows) is 12,056,415,427.84, 1.0535% of all money moved
  (`reports/eda_summary.json` `amount_totals`, Phase 7, D7.3).
- `reports/threshold_curve.csv` has 1,422 rows (best model, validation + test); `make evaluate`
  stays byte-for-byte reproducible with it (Phase 7, D7.4).
- Streamlit 1.68 runs its legacy multipage mode whenever `pages/` sits next to the entrypoint
  and then ignores `st.navigation`; pages live in `app/views/` (D7.2). Edits under `src/` need
  a restart of `make app` (Streamlit only reloads the page scripts).
- The fixture CSV through the app: 2,004 rows, 864 scored, 1,140 out of scope, 0 dropped
  (Phase 7). 112 tests pass; `make test` takes about 15 s.
- 126 tests pass, line coverage 87% (pytest-cov, `make test` about 21 s); lowest is `eda.py`
  (plots run by `make eda`, not by tests) (Phase 8).
- The app imports pyspark (shared constants) and python-dotenv (via `data.download`) but never
  starts Spark: `requirements-app.txt` + no Java is enough to run it (Phase 8, D8.3).
- CI (GitHub Actions) run 50854971023 on d44d5e2: green, job 1m25s; the uv cache cuts
  install to about 4 s. `gh` is not installed here: runs are read through the public
  GitHub REST API with curl (Phase 8).
- Fresh clone: clone 3 s, `make setup` 3 s, `make data` 19 s (kagglehub cache hit),
  `make all` 172 s, `make test lint` 24 s; outputs byte-identical except the quality-report
  timestamp (Phase 8, D8.5).
- Docker image `fraud-detection` builds in about 2.5 min, 2.24 GB as listed by Docker Desktop;
  health `ok`, container `healthy` (Phase 8). Docker Desktop must be running (`open -a Docker`).

## Known issues / open questions
- Test fraud rate (0.98%) is about 5x train (0.19%): report base rates next to test metrics (D4.6).
- (Resolved in Phase 5, D5.1) `day` dropped from model inputs.
- Redundant twins (`dest_unique_senders_before` == `dest_txn_count_before`, D4.4/D5.7) are still
  model inputs; explanations merge them into one reason (D6.5). Dropping them stays an owner call.
- (Resolved in Phase 3, F3.7) CASH_IN balance mismatches are 100% by definition.
- The Kaggle auth-failure message can't be triggered for real against this public dataset; it
  is covered by `tests/test_download.py::test_run_auth_failure_prints_help_and_exits_nonzero`.
- graphify hooks use an absolute path to `.venv/bin/graphify`, so they live in the
  gitignored `.claude/settings.local.json`; on a fresh clone run `graphify claude install`
  and move its hooks there. The committed `.claude/settings.json` holds only attribution settings.

## Session log (newest first)
### 2026-12-21 – Phase 8 (completed)
- Done: pushed Phase 7; 4 new tests for real gaps (predict out-of-scope-only and dropped
  rows, `check_columns` order, non-numeric amount); pytest-cov added (owner approved),
  `make lint` checks formatting; CI workflow (green); clean-clone check showed no test needs
  `data/` or `models/*.joblib`; Dockerfile + `.dockerignore` + `requirements-app.txt` with a
  pin-sync test, image built, run, health checked, sample scored; final README with Mermaid
  diagram, tested results and split tables (`tests/test_readme.py`); PROJECT_SPEC.md app
  pages line now `app/views/` (owner approved); fresh-clone DoD run; D8.1-D8.5.
- Files changed: tests/test_{predict,quality_checks,pandas_features,readme,packaging}.py,
  .github/workflows/ci.yml, Dockerfile, .dockerignore, requirements-app.txt,
  requirements.txt, Makefile, pyproject.toml, README.md, PROJECT_SPEC.md, docs.
- Not done (owner skipped): screenshot regeneration script.
- Next: owner approval to push; Phase 9 only if the owner picks an item.

### 2026-12-21 – Phase 7 (completed)
- Done: pushed Phase 6; `eda.amount_totals` + re-ran `make eda` (amount at risk);
  `evaluate.threshold_curve` -> `reports/threshold_curve.csv` (log-spaced, chosen threshold
  included), `make evaluate` run twice byte-identical; `fraud_detection.dashboard`
  (data/charts/ui) + `app/streamlit_app.py` with `st.navigation` and 4 pages in `app/views/`
  (owner chose `views/` over `pages/`, D7.2); `make app` wired, `make lint` now covers `app/`;
  light theme pinned; 24 new tests (17 AppTest/dashboard, 6 threshold curve, 1 EDA), 112 total
  pass; 4 screenshots checked and saved.
- Files changed: src/fraud_detection/{eda.py,models/evaluate.py,dashboard/*},
  app/streamlit_app.py, app/views/*.py (app/pages/.gitkeep removed), tests/test_{eda,evaluate,
  dashboard}.py, tests/synthetic.py, config/config.yaml, Makefile, .streamlit/config.toml,
  reports/{eda_summary.json,metrics.json,threshold_curve.csv,figures/app_*.png},
  notebooks/01_eda.ipynb, README.md, docs.
- Next: Phase 8 after owner approval.

### 2026-12-21 – Phase 6 (completed)
- Done: pushed Phase 5; `pandas_features.py` (Spark-parity-tested scoring features),
  `explain.py` (tree + exact linear SHAP, plain-language reasons, twins merged), `evaluate.py`
  (validation-chosen max-F1 thresholds, test metrics incl. precision@K and recall at
  precision >= 0.90, figures 10-14, leakage report, top-20 explanations CSV, generated
  `models/model_card.md`), `predict.py` (CLI + `score_transactions`); `make evaluate` wired;
  forest prediction single-threaded for reproducibility; 17 new tests (88 total pass).
- Files changed: src/fraud_detection/features/pandas_features.py,
  src/fraud_detection/models/{evaluate,explain,predict,train}.py, tests/synthetic.py,
  tests/test_{pandas_features,explain,evaluate,predict,train}.py, config/config.yaml, Makefile,
  reports/metrics.json, reports/figures/1*.png, reports/leakage_report.md,
  reports/top_flagged_explanations.csv, models/model_card.md, docs.
- Next: Phase 7 after owner approval.

### 2026-12-21 – Phase 5 (completed)
- Done: pushed Phase 4; `build_features` now writes `reports/split_summary.json` (counts per
  split); `models/train.py` (pyarrow loader that refuses the test split, train-only seeded
  20:1 downsampling, 5 Pipelines on set A without `day`, config grids chosen by validation
  PR-AUC, best config retrained on set B, joblib models with a size check, metrics.json);
  `make train` wired, run twice with identical metrics.json; 11 new tests (71 total pass),
  lint clean.
- Files changed: src/fraud_detection/models/train.py, src/fraud_detection/features/
  build_features.py, tests/test_train.py, tests/test_build_features.py, config/config.yaml,
  Makefile, reports/metrics.json, reports/split_summary.json, docs.
- Next: Phase 6 after owner approval.

### 2026-12-21 – Phase 4 (completed)
- Done: `build_features.py` (history windows over earlier steps, first-contact distinct counts,
  set A and B, chronological split on whole steps, fraud asserted in every split); `make
  features` on full data in about 17 s; features_A (21 cols) and features_B written, no nulls;
  13 new tests (60 total pass) incl. the no-future-information perturbation test.
- Files changed: src/fraud_detection/features/build_features.py, tests/test_build_features.py,
  config/config.yaml, Makefile, docs.
- Next: Phase 5 after owner approval.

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
