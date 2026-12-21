# Graph Report - Fraud Detection  (2026-12-21)

## Corpus Check
- 35 files · ~18,596 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 4, .example 1, .ipynb 1)

## Summary
- 534 nodes · 970 edges · 24 communities (17 shown, 7 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 20 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `46e0ea49`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- etl_pipeline.py
- download.py
- Transaction Fraud Detection – Audit Anomaly Analytics
- eda.py
- paths
- CLAUDE.md – Working rules for this repository
- Progress
- test_quality_checks.py
- fraud-detection
- Phase 3 – EDA findings
- quality_checks.py
- test_build_features.py
- test_download.py
- build_features.py
- Data quality report
- train.py
- test_train.py
- grids

## God Nodes (most connected - your core abstractions)
1. `load_config()` - 25 edges
2. `paths` - 17 edges
3. `CheckResult` - 17 edges
4. `run()` - 16 edges
5. `run_etl()` - 15 edges
6. `run()` - 14 edges
7. `summarize()` - 14 edges
8. `_save()` - 11 edges
9. `run_all_checks()` - 11 edges
10. `benford_test()` - 11 edges

## Surprising Connections (you probably didn't know these)
- `2026-12-21 – Phase 3 (completed)` --references--> `summarize()`  [INFERRED]
  docs/PROGRESS.md → src/fraud_detection/eda.py
- `D5.2 The test split cannot be loaded in Phase 5` --references--> `ForbiddenSplitError`  [INFERRED]
  docs/DECISIONS.md → src/fraud_detection/models/train.py
- `D5.2 The test split cannot be loaded in Phase 5` --references--> `load_splits()`  [INFERRED]
  docs/DECISIONS.md → src/fraud_detection/models/train.py
- `D4.2 History windows cover strictly earlier steps, over all transaction types` --references--> `test_window_features_use_only_earlier_steps()`  [INFERRED]
  docs/DECISIONS.md → tests/test_build_features.py
- `D5.2 The test split cannot be loaded in Phase 5` --references--> `test_loader_refuses_test_split()`  [INFERRED]
  docs/DECISIONS.md → tests/test_train.py

## Import Cycles
- None detected.

## Communities (24 total, 7 thin omitted)

### Community 0 - "etl_pipeline.py"
Cohesion: 0.06
Nodes (19): get_config(), load_config(), extract(), load(), main(), _rel(), render_report(), run_etl() (+11 more)

### Community 1 - "download.py"
Cohesion: 0.10
Nodes (14): already_downloaded(), count_fraud(), count_rows(), DatasetVerificationError, download_from_kaggle(), find_csv(), is_auth_error(), KaggleAuthError (+6 more)

### Community 2 - "Transaction Fraud Detection – Audit Anomaly Analytics"
Cohesion: 0.08
Nodes (23): 1. Project summary, 2. Dataset, 3. Repository structure, 4. Phases, 5. Non-negotiable rules for the code, 6. Context management with graphify, 7. `docs/PROGRESS.md` template, 8. Resume bullets (fill in ONLY after Phase 6, from `reports/metrics.json`) (+15 more)

### Community 3 - "eda.py"
Cohesion: 0.12
Nodes (21): amount_summary(), balance_mismatch_by_type(), benford_expected(), benford_test(), class_balance(), first_digit(), flagged_fraud_summary(), fraud_by_hour() (+13 more)

### Community 4 - "paths"
Cohesion: 0.05
Nodes (41): dataset, expected_columns, expected_rows, kaggle_slug, max_step, transaction_types, features, round_amount_unit (+33 more)

### Community 5 - "CLAUDE.md – Working rules for this repository"
Cohesion: 0.20
Nodes (9): 1. At the start of EVERY session (before writing any code), 2. Phase discipline, 3. No hallucination rules, 4. Ask the human before you, 5. Never, 6. Before ending a session (even mid-phase), 7. Git and commits – work like a professional engineer, CLAUDE.md – Working rules for this repository (+1 more)

### Community 6 - "Progress"
Cohesion: 0.15
Nodes (12): 2026-12-21 – Phase 0, 2026-12-21 – Phase 0 (completed), 2026-12-21 – Phase 1 (completed), 2026-12-21 – Phase 2 (completed), 2026-12-21 – Phase 3 (completed), 2026-12-21 – Phase 4 (completed), 2026-12-21 – Phase 5 (completed), Current state (+4 more)

### Community 7 - "test_quality_checks.py"
Cohesion: 0.15
Nodes (19): CheckResult, affected(), config(), raw(), results(), test_balance_mismatch_orig(), test_check_columns_rejects_missing_column(), test_check_types_rejects_wrong_type() (+11 more)

### Community 14 - "Phase 3 – EDA findings"
Cohesion: 0.06
Nodes (33): D0.1 Java 17 from Homebrew `openjdk@17`, pinned via `JAVA_HOME` in the Makefile, D0.2 `uv` manages the virtual environment, D0.3 Makefile targets for later phases fail loudly, D0.4 graphify graph built with the AST-only CLI, D0.5 Machine-specific Claude Code hooks stay out of git, D1.1 Skip check counts newlines instead of parsing the CSV, D1.2 Exact row count, taken from config, D1.3 Auth failures exit with code 2 and a help message (+25 more)

### Community 16 - "quality_checks.py"
Cohesion: 0.13
Nodes (16): _balance_mismatch_orig(), check_types(), count_duplicates(), fraud_by_type(), hard_failure_condition(), _merchant_dest_no_balance(), _merchant_dest_with_balance(), _negative_amount() (+8 more)

### Community 17 - "test_build_features.py"
Cohesion: 0.09
Nodes (18): D4.2 History windows cover strictly earlier steps, over all transaction types, as_dict(), built(), history(), test_dest_history_values(), test_is_round(), test_orig_history_values(), test_split_boundaries_are_chronological() (+10 more)

### Community 18 - "test_download.py"
Cohesion: 0.19
Nodes (10): Known issues / open questions, test_count_rows_excludes_header(), test_run_auth_failure_prints_help_and_exits_nonzero(), test_run_downloads_verifies_and_writes_info(), test_run_skips_when_already_downloaded(), test_verify_csv_rejects_wrong_columns(), test_verify_csv_rejects_wrong_row_count(), test_verify_csv_returns_stats() (+2 more)

### Community 19 - "build_features.py"
Cohesion: 0.07
Nodes (17): add_history_features(), assign_split(), build_feature_frame(), check_feature_sets(), is_round(), main(), past_window(), repeat_stats() (+9 more)

### Community 20 - "Data quality report"
Cohesion: 0.50
Nodes (3): Checks, Data quality report, Label sanity: fraud by transaction type

### Community 21 - "train.py"
Cohesion: 0.08
Nodes (15): anomaly_score(), base_rates(), build_pipeline(), downsample_negatives(), evaluate(), fit_candidate(), ForbiddenSplitError, load_splits() (+7 more)

### Community 22 - "test_train.py"
Cohesion: 0.09
Nodes (21): D5.1 Drop `day` from the model inputs (owner decision; resolves D4.6), D5.2 The test split cannot be loaded in Phase 5, D5.3 Downsampling, tuning and model choices, D5.4 Results (validation, from reports/metrics.json), D5.5 Leakage measured: set B is perfect on validation, D5.6 Reproducibility, D5.7 Redundant features kept (D4.4), Phase 5 – Modelling (+13 more)

### Community 23 - "grids"
Cohesion: 0.11
Nodes (18): dummy, hist_gradient_boosting, isolation_forest, logistic_regression, random_forest, learning_rate, max_iter, max_leaf_nodes (+10 more)

## Knowledge Gaps
- **1 isolated node(s):** `fraud-detection`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 265 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `load_config()` connect `etl_pipeline.py` to `download.py`, `test_quality_checks.py`, `test_build_features.py`, `test_download.py`, `build_features.py`, `train.py`, `test_train.py`?**
  _High betweenness centrality (0.091) - this node is a cross-community bridge._
- **Are the 8 inferred relationships involving `load_config()` (e.g. with `built()` and `test_split_boundaries_are_chronological()`) actually correct?**
  _`load_config()` has 8 INFERRED edges - model-reasoned connections that need verification._
- **What connects `fraud-detection` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `etl_pipeline.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06038961038961039 - nodes in this community are weakly interconnected._
- **Why does `Phase 5 – Modelling` connect `test_train.py` to `Phase 3 – EDA findings`?**
  _High betweenness centrality (0.084) - this node is a cross-community bridge._
- **Should `download.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09759759759759759 - nodes in this community are weakly interconnected._
- **Why does `Design decisions` connect `Phase 3 – EDA findings` to `test_train.py`?**
  _High betweenness centrality (0.080) - this node is a cross-community bridge._