# Graph Report - Fraud Detection  (2026-12-21)

## Corpus Check
- 46 files · ~26,744 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 8 file(s) not represented in the graph (top: (none) 4, .csv 2, .example 1)

## Summary
- 717 nodes · 1393 edges · 31 communities (25 shown, 6 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 30 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `c190e730`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- pandas
- download.py
- Transaction Fraud Detection – Audit Anomaly Analytics
- eda.py
- paths
- CLAUDE.md – Working rules for this repository
- evaluate.py
- test_quality_checks.py
- fraud-detection
- predict.py
- Phase 3 – EDA findings
- quality_checks.py
- test_build_features.py
- test_download.py
- build_features.py
- Data quality report
- train.py
- test_train.py
- grids
- numpy
- conftest.py
- config.yaml
- evaluation
- dataset
- spark
- split

## God Nodes (most connected - your core abstractions)
1. `load_config()` - 34 edges
2. `run()` - 23 edges
3. `paths` - 20 edges
4. `CheckResult` - 17 edges
5. `run()` - 16 edges
6. `score_transactions()` - 15 edges
7. `build_project()` - 15 edges
8. `run_etl()` - 15 edges
9. `run()` - 14 edges
10. `summarize()` - 14 edges

## Surprising Connections (you probably didn't know these)
- `2026-12-21 – Phase 6 (completed)` --references--> `score_transactions()`  [INFERRED]
  docs/PROGRESS.md → src/fraud_detection/models/predict.py
- `D6.8 Reproducibility of evaluation outputs` --references--> `load_for_scoring()`  [INFERRED]
  docs/DECISIONS.md → src/fraud_detection/models/train.py
- `D6.4 Scoring new CSVs uses a pandas copy of the features, parity-tested against Spark` --references--> `test_pandas_features_match_spark()`  [INFERRED]
  docs/DECISIONS.md → tests/test_pandas_features.py
- `D4.2 History windows cover strictly earlier steps, over all transaction types` --references--> `test_window_features_use_only_earlier_steps()`  [INFERRED]
  docs/DECISIONS.md → tests/test_build_features.py
- `2026-12-21 – Phase 3 (completed)` --references--> `summarize()`  [INFERRED]
  docs/PROGRESS.md → src/fraud_detection/eda.py

## Import Cycles
- None detected.

## Communities (31 total, 6 thin omitted)

### Community 0 - "pandas"
Cohesion: 0.07
Nodes (17): get_config(), load_config(), test_split_boundaries_are_chronological(), test_config_loads_with_fixed_seed(), test_paths_are_absolute_and_inside_repo(), test_split_ratios_sum_to_one(), etl_run(), test_output_columns_and_derived_values() (+9 more)

### Community 1 - "download.py"
Cohesion: 0.10
Nodes (14): already_downloaded(), count_fraud(), count_rows(), DatasetVerificationError, download_from_kaggle(), find_csv(), is_auth_error(), KaggleAuthError (+6 more)

### Community 2 - "Transaction Fraud Detection – Audit Anomaly Analytics"
Cohesion: 0.06
Nodes (32): Data, Intended use, Limitations, Model, Model card: transaction fraud scoring, Performance (test split, evaluated once), 1. Project summary, 2. Dataset (+24 more)

### Community 3 - "eda.py"
Cohesion: 0.11
Nodes (21): amount_summary(), balance_mismatch_by_type(), benford_expected(), benford_test(), class_balance(), first_digit(), flagged_fraud_summary(), fraud_by_hour() (+13 more)

### Community 4 - "paths"
Cohesion: 0.10
Nodes (20): paths, clean_parquet, data_quality_report, dataset_info, eda_notebook, eda_summary, features_a, features_b (+12 more)

### Community 5 - "CLAUDE.md – Working rules for this repository"
Cohesion: 0.20
Nodes (9): 1. At the start of EVERY session (before writing any code), 2. Phase discipline, 3. No hallucination rules, 4. Ask the human before you, 5. Never, 6. Before ending a session (even mid-phase), 7. Git and commits – work like a professional engineer, CLAUDE.md – Working rules for this repository (+1 more)

### Community 6 - "evaluate.py"
Cohesion: 0.06
Nodes (25): at_threshold(), evaluate_model(), leakage_markdown(), _load(), main(), max_f1_threshold(), model_card_markdown(), plot_confusion() (+17 more)

### Community 7 - "test_quality_checks.py"
Cohesion: 0.15
Nodes (19): CheckResult, affected(), config(), raw(), results(), test_balance_mismatch_orig(), test_check_columns_rejects_missing_column(), test_check_types_rejects_wrong_type() (+11 more)

### Community 12 - "predict.py"
Cohesion: 0.11
Nodes (9): add_history(), build_features_a(), clean_raw(), _earlier(), InvalidInputError, validate_raw(), load_model(), main() (+1 more)

### Community 14 - "Phase 3 – EDA findings"
Cohesion: 0.06
Nodes (34): D0.1 Java 17 from Homebrew `openjdk@17`, pinned via `JAVA_HOME` in the Makefile, D0.2 `uv` manages the virtual environment, D0.3 Makefile targets for later phases fail loudly, D0.4 graphify graph built with the AST-only CLI, D0.5 Machine-specific Claude Code hooks stay out of git, D1.1 Skip check counts newlines instead of parsing the CSV, D1.2 Exact row count, taken from config, D1.3 Auth failures exit with code 2 and a help message (+26 more)

### Community 16 - "quality_checks.py"
Cohesion: 0.07
Nodes (25): extract(), load(), main(), _rel(), render_report(), run_etl(), transform(), _balance_mismatch_orig() (+17 more)

### Community 17 - "test_build_features.py"
Cohesion: 0.16
Nodes (9): as_dict(), built(), history(), test_dest_history_values(), test_is_round(), test_orig_history_values(), test_window_features_use_only_earlier_steps(), test_written_feature_set_a_has_no_leaky_columns() (+1 more)

### Community 18 - "test_download.py"
Cohesion: 0.09
Nodes (23): 2026-12-21 – Phase 0, 2026-12-21 – Phase 0 (completed), 2026-12-21 – Phase 1 (completed), 2026-12-21 – Phase 2 (completed), 2026-12-21 – Phase 3 (completed), 2026-12-21 – Phase 4 (completed), 2026-12-21 – Phase 5 (completed), 2026-12-21 – Phase 6 (completed) (+15 more)

### Community 19 - "build_features.py"
Cohesion: 0.12
Nodes (12): add_history_features(), assign_split(), build_feature_frame(), check_feature_sets(), is_round(), main(), past_window(), repeat_stats() (+4 more)

### Community 20 - "Data quality report"
Cohesion: 0.50
Nodes (3): Checks, Data quality report, Label sanity: fraud by transaction type

### Community 21 - "train.py"
Cohesion: 0.10
Nodes (17): anomaly_score(), base_rates(), build_pipeline(), downsample_negatives(), evaluate(), fit_candidate(), ForbiddenSplitError, load_for_scoring() (+9 more)

### Community 22 - "test_train.py"
Cohesion: 0.06
Nodes (26): D5.1 Drop `day` from the model inputs (owner decision; resolves D4.6), D5.2 The test split cannot be loaded in Phase 5, D5.3 Downsampling, tuning and model choices, D5.4 Results (validation, from reports/metrics.json), D5.5 Leakage measured: set B is perfect on validation, D5.6 Reproducibility, D5.7 Redundant features kept (D4.4), Phase 5 – Modelling (+18 more)

### Community 23 - "grids"
Cohesion: 0.11
Nodes (18): dummy, hist_gradient_boosting, isolation_forest, logistic_regression, random_forest, learning_rate, max_iter, max_leaf_nodes (+10 more)

### Community 24 - "numpy"
Cohesion: 0.06
Nodes (26): D6.1 The test split is used once, for reporting only, D6.2 Threshold: maximise F1 on validation, apply unchanged to test, D6.3 Test PR-AUC is higher than validation mostly because of the base rate, D6.4 Scoring new CSVs uses a pandas copy of the features, parity-tested against Spark, D6.5 Explanations: SHAP in log-odds, twins merged into one reason, D6.6 Leakage, measured on both splits, D6.7 Audit view of the results, D6.8 Reproducibility of evaluation outputs (+18 more)

### Community 25 - "conftest.py"
Cohesion: 0.22
Nodes (3): fixture_csv(), fixture_pdf(), spark()

### Community 26 - "config.yaml"
Cohesion: 0.20
Nodes (9): features, round_amount_unit, scope_types, project, name, random_seed, quality, balance_tolerance (+1 more)

### Community 27 - "evaluation"
Cohesion: 0.22
Nodes (9): evaluation, min_precision, permutation_repeats, precision_at_k, reasons_per_row, shap_sample_size, threshold_rule, top_flagged (+1 more)

### Community 28 - "dataset"
Cohesion: 0.33
Nodes (6): dataset, expected_columns, expected_rows, kaggle_slug, max_step, transaction_types

### Community 29 - "spark"
Cohesion: 0.40
Nodes (5): spark, app_name, driver_memory, master, shuffle_partitions

### Community 30 - "split"
Cohesion: 0.50
Nodes (4): split, test, train, validation

## Knowledge Gaps
- **1 isolated node(s):** `fraud-detection`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 341 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `load_config()` connect `pandas` to `download.py`, `evaluate.py`, `test_quality_checks.py`, `predict.py`, `quality_checks.py`, `test_build_features.py`, `test_download.py`, `build_features.py`, `train.py`, `test_train.py`?**
  _High betweenness centrality (0.090) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `load_config()` (e.g. with `build_project()` and `built()`) actually correct?**
  _`load_config()` has 12 INFERRED edges - model-reasoned connections that need verification._
- **What connects `fraud-detection` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `pandas` be split into smaller, more focused modules?**
  _Cohesion score 0.06866002214839424 - nodes in this community are weakly interconnected._
- **Why does `Design decisions` connect `Phase 3 – EDA findings` to `test_train.py`, `numpy`?**
  _High betweenness centrality (0.063) - this node is a cross-community bridge._
- **Should `download.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09759759759759759 - nodes in this community are weakly interconnected._
- **Why does `Phase 6 – Evaluation and explainability` connect `numpy` to `Phase 3 – EDA findings`?**
  _High betweenness centrality (0.054) - this node is a cross-community bridge._