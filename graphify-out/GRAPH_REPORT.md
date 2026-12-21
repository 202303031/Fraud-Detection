# Graph Report - Fraud Detection  (2026-12-21)

## Corpus Check
- 59 files · ~34,826 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: (none) 5, .csv 3, .example 1)

## Summary
- 939 nodes · 1819 edges · 41 communities (33 shown, 8 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 48 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `4aaa8aaf`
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
- json
- test_download.py
- build_features.py
- Data quality report
- train.py
- test_train.py
- grids
- test_eda.py
- data.py
- config.yaml
- evaluation
- dataset
- spark
- split
- ui.py
- test_dashboard.py
- charts.py
- ci.yml
- _evaluate
- Phase 6 – Evaluation and explainability
- test_explain.py
- conftest.py
- test_packaging.py
- generate_sample_transactions.py

## God Nodes (most connected - your core abstractions)
1. `load_config()` - 39 edges
2. `run()` - 24 edges
3. `paths` - 21 edges
4. `score_transactions()` - 19 edges
5. `CheckResult` - 17 edges
6. `build_project()` - 17 edges
7. `run()` - 16 edges
8. `run_etl()` - 15 edges
9. `summarize()` - 15 edges
10. `run()` - 14 edges

## Surprising Connections (you probably didn't know these)
- `D6.8 Reproducibility of evaluation outputs` --references--> `load_for_scoring()`  [INFERRED]
  docs/DECISIONS.md → src/fraud_detection/models/train.py
- `D7.1 Logic in `fraud_detection.dashboard`, pages only lay out` --references--> `guard_path()`  [INFERRED]
  docs/DECISIONS.md → src/fraud_detection/dashboard/data.py
- `2026-12-21 – Phase 6 (completed)` --references--> `score_transactions()`  [INFERRED]
  docs/PROGRESS.md → src/fraud_detection/models/predict.py
- `D6.4 Scoring new CSVs uses a pandas copy of the features, parity-tested against Spark` --references--> `test_pandas_features_match_spark()`  [INFERRED]
  docs/DECISIONS.md → tests/test_pandas_features.py
- `D4.2 History windows cover strictly earlier steps, over all transaction types` --references--> `test_window_features_use_only_earlier_steps()`  [INFERRED]
  docs/DECISIONS.md → tests/test_build_features.py

## Import Cycles
- None detected.

## Communities (41 total, 8 thin omitted)

### Community 0 - "pandas"
Cohesion: 0.18
Nodes (11): D6.4 Scoring new CSVs uses a pandas copy of the features, parity-tested against Spark, load_config(), test_split_boundaries_are_chronological(), test_config_loads_with_fixed_seed(), test_paths_are_absolute_and_inside_repo(), test_split_ratios_sum_to_one(), test_bad_rows_are_dropped_and_counted(), test_history_uses_only_earlier_steps_within_file() (+3 more)

### Community 1 - "download.py"
Cohesion: 0.10
Nodes (13): already_downloaded(), count_fraud(), count_rows(), DatasetVerificationError, download_from_kaggle(), find_csv(), is_auth_error(), KaggleAuthError (+5 more)

### Community 2 - "Transaction Fraud Detection – Audit Anomaly Analytics"
Cohesion: 0.04
Nodes (42): Data, Intended use, Limitations, Model, Model card: transaction fraud scoring, Performance (test split, evaluated once), 1. Project summary, 2. Dataset (+34 more)

### Community 3 - "eda.py"
Cohesion: 0.07
Nodes (36): D7.3 "Amount at risk" is the total amount of fraud transactions, added to the EDA summary, 2026-12-21 – Phase 0, 2026-12-21 – Phase 0 (completed), 2026-12-21 – Phase 1 (completed), 2026-12-21 – Phase 2 (completed), 2026-12-21 – Phase 3 (completed), 2026-12-21 – Phase 4 (completed), 2026-12-21 – Phase 5 (completed) (+28 more)

### Community 4 - "paths"
Cohesion: 0.10
Nodes (21): paths, clean_parquet, data_quality_report, dataset_info, eda_notebook, eda_summary, features_a, features_b (+13 more)

### Community 5 - "CLAUDE.md – Working rules for this repository"
Cohesion: 0.20
Nodes (9): 1. At the start of EVERY session (before writing any code), 2. Phase discipline, 3. No hallucination rules, 4. Ask the human before you, 5. Never, 6. Before ending a session (even mid-phase), 7. Git and commits – work like a professional engineer, CLAUDE.md – Working rules for this repository (+1 more)

### Community 6 - "evaluate.py"
Cohesion: 0.05
Nodes (28): D7.4 Threshold slider reads an exported table, not the model, at_threshold(), evaluate_model(), leakage_markdown(), _load(), main(), max_f1_threshold(), model_card_markdown() (+20 more)

### Community 7 - "test_quality_checks.py"
Cohesion: 0.15
Nodes (20): CheckResult, affected(), config(), raw(), results(), test_balance_mismatch_orig(), test_check_columns_rejects_missing_column(), test_check_columns_rejects_reordered_columns() (+12 more)

### Community 12 - "predict.py"
Cohesion: 0.12
Nodes (9): D7.5 Scoring page reuses `predict.score_transactions`, add_history(), build_features_a(), clean_raw(), _earlier(), InvalidInputError, validate_raw(), load_model() (+1 more)

### Community 14 - "Phase 3 – EDA findings"
Cohesion: 0.05
Nodes (43): D0.1 Java 17 from Homebrew `openjdk@17`, pinned via `JAVA_HOME` in the Makefile, D0.2 `uv` manages the virtual environment, D0.3 Makefile targets for later phases fail loudly, D0.4 graphify graph built with the AST-only CLI, D0.5 Machine-specific Claude Code hooks stay out of git, D1.1 Skip check counts newlines instead of parsing the CSV, D1.2 Exact row count, taken from config, D1.3 Auth failures exit with code 2 and a help message (+35 more)

### Community 16 - "quality_checks.py"
Cohesion: 0.07
Nodes (27): D8.1 Test gaps filled, coverage measured with pytest-cov (owner approved), 2026-12-21 – Phase 8 (completed), read_header(), extract(), load(), main(), _rel(), render_report() (+19 more)

### Community 17 - "json"
Cohesion: 0.08
Nodes (18): D4.2 History windows cover strictly earlier steps, over all transaction types, as_dict(), built(), history(), test_dest_history_values(), test_is_round(), test_orig_history_values(), test_split_summary_json_matches_written_splits() (+10 more)

### Community 18 - "test_download.py"
Cohesion: 0.19
Nodes (10): Known issues / open questions, test_count_rows_excludes_header(), test_run_auth_failure_prints_help_and_exits_nonzero(), test_run_downloads_verifies_and_writes_info(), test_run_skips_when_already_downloaded(), test_verify_csv_rejects_wrong_columns(), test_verify_csv_rejects_wrong_row_count(), test_verify_csv_returns_stats() (+2 more)

### Community 19 - "build_features.py"
Cohesion: 0.06
Nodes (19): get_config(), get_spark(), add_history_features(), assign_split(), build_feature_frame(), check_feature_sets(), is_round(), main() (+11 more)

### Community 20 - "Data quality report"
Cohesion: 0.50
Nodes (3): Checks, Data quality report, Label sanity: fraud by transaction type

### Community 21 - "train.py"
Cohesion: 0.10
Nodes (17): anomaly_score(), base_rates(), build_pipeline(), downsample_negatives(), evaluate(), fit_candidate(), ForbiddenSplitError, load_for_scoring() (+9 more)

### Community 22 - "test_train.py"
Cohesion: 0.06
Nodes (27): D5.1 Drop `day` from the model inputs (owner decision; resolves D4.6), D5.2 The test split cannot be loaded in Phase 5, D5.3 Downsampling, tuning and model choices, D5.4 Results (validation, from reports/metrics.json), D5.5 Leakage measured: set B is perfect on validation, D5.6 Reproducibility, D5.7 Redundant features kept (D4.4), Phase 5 – Modelling (+19 more)

### Community 23 - "grids"
Cohesion: 0.11
Nodes (18): dummy, hist_gradient_boosting, isolation_forest, logistic_regression, random_forest, learning_rate, max_iter, max_leaf_nodes (+10 more)

### Community 24 - "test_eda.py"
Cohesion: 0.22
Nodes (9): test_amount_totals_on_fixture(), test_benford_expected_sums_to_one(), test_benford_test_on_benford_data_conforms(), test_benford_test_on_uniform_digits_does_not_conform(), test_first_digit(), test_first_digit_drops_zero_and_negative(), test_fraud_by_type_on_fixture(), test_recall_at_precision() (+1 more)

### Community 25 - "data.py"
Cohesion: 0.07
Nodes (25): allowed_roots(), app_config(), artifact_path(), benford_table(), _cells(), confusion_frame(), curve_for(), fraud_by_type_table() (+17 more)

### Community 26 - "config.yaml"
Cohesion: 0.20
Nodes (9): features, round_amount_unit, scope_types, project, name, random_seed, quality, balance_tolerance (+1 more)

### Community 27 - "evaluation"
Cohesion: 0.20
Nodes (10): evaluation, curve_points, min_precision, permutation_repeats, precision_at_k, reasons_per_row, shap_sample_size, threshold_rule (+2 more)

### Community 28 - "dataset"
Cohesion: 0.33
Nodes (6): dataset, expected_columns, expected_rows, kaggle_slug, max_step, transaction_types

### Community 29 - "spark"
Cohesion: 0.40
Nodes (5): spark, app_name, driver_memory, master, shuffle_partitions

### Community 30 - "split"
Cohesion: 0.50
Nodes (4): split, test, train, validation

### Community 31 - "ui.py"
Cohesion: 0.10
Nodes (12): delta(), config(), friendly_missing(), _key(), load_csv(), load_json(), load_model(), _load_model() (+4 more)

### Community 32 - "test_dashboard.py"
Cohesion: 0.09
Nodes (16): app_env(), project(), _run(), test_app_never_opens_data_dir(), spy(), test_data_quality_renders_report_tables(), test_every_page_runs_without_exceptions(), test_guard_path_refuses_data_dir() (+8 more)

### Community 33 - "charts.py"
Cohesion: 0.25
Nodes (5): benford_chart(), confusion_chart(), fraud_by_type_chart(), pr_curve_chart(), _style()

### Community 34 - "ci.yml"
Cohesion: 0.08
Nodes (25): concurrency, cancel-in-progress, group, SPARK_LOCAL_IP, jobs, lint-and-test, env, runs-on (+17 more)

### Community 35 - "_evaluate"
Cohesion: 0.15
Nodes (7): D6.1 The test split is used once, for reporting only, _evaluate(), evaluated(), test_max_f1_threshold_and_counts(), test_precision_at_k(), test_threshold_curve_matches_at_threshold(), test_threshold_is_chosen_on_validation_only()

### Community 36 - "Phase 6 – Evaluation and explainability"
Cohesion: 0.29
Nodes (7): D6.2 Threshold: maximise F1 on validation, apply unchanged to test, D6.3 Test PR-AUC is higher than validation mostly because of the base rate, D6.5 Explanations: SHAP in log-odds, twins merged into one reason, D6.6 Leakage, measured on both splits, D6.7 Audit view of the results, D6.8 Reproducibility of evaluation outputs, Phase 6 – Evaluation and explainability

### Community 37 - "test_explain.py"
Cohesion: 0.14
Nodes (3): data(), test_dummy_is_not_explainable(), test_shap_values_add_up_to_log_odds()

### Community 38 - "conftest.py"
Cohesion: 0.22
Nodes (3): fixture_csv(), fixture_pdf(), spark()

## Knowledge Gaps
- **1 isolated node(s):** `fraud-detection`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 435 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Design decisions` connect `Phase 3 – EDA findings` to `test_train.py`, `Phase 6 – Evaluation and explainability`?**
  _High betweenness centrality (0.179) - this node is a cross-community bridge._
- **Are the 15 inferred relationships involving `load_config()` (e.g. with `build_project()` and `built()`) actually correct?**
  _`load_config()` has 15 INFERRED edges - model-reasoned connections that need verification._
- **What connects `fraud-detection` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `download.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09841269841269841 - nodes in this community are weakly interconnected._
- **Why does `load_config()` connect `pandas` to `download.py`, `evaluate.py`, `test_quality_checks.py`, `predict.py`, `quality_checks.py`, `json`, `test_download.py`, `build_features.py`, `train.py`, `test_train.py`, `data.py`, `test_dashboard.py`?**
  _High betweenness centrality (0.083) - this node is a cross-community bridge._
- **Should `Transaction Fraud Detection – Audit Anomaly Analytics` be split into smaller, more focused modules?**
  _Cohesion score 0.043478260869565216 - nodes in this community are weakly interconnected._
- **Why does `Phase 7 – Streamlit dashboard` connect `Phase 3 – EDA findings` to `eda.py`, `evaluate.py`, `predict.py`?**
  _High betweenness centrality (0.076) - this node is a cross-community bridge._