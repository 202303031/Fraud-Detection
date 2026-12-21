# Graph Report - Fraud Detection  (2026-12-21)

## Corpus Check
- 56 files · ~31,985 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: (none) 3, .csv 3, .example 1)

## Summary
- 875 nodes · 1732 edges · 38 communities (31 shown, 7 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 44 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `746fb322`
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
- pytest
- _evaluate
- Phase 6 – Evaluation and explainability
- built

## God Nodes (most connected - your core abstractions)
1. `load_config()` - 38 edges
2. `run()` - 24 edges
3. `paths` - 21 edges
4. `score_transactions()` - 18 edges
5. `build_project()` - 17 edges
6. `CheckResult` - 17 edges
7. `run()` - 16 edges
8. `summarize()` - 15 edges
9. `run_etl()` - 15 edges
10. `run()` - 14 edges

## Surprising Connections (you probably didn't know these)
- `D7.1 Logic in `fraud_detection.dashboard`, pages only lay out` --references--> `guard_path()`  [INFERRED]
  docs/DECISIONS.md → src/fraud_detection/dashboard/data.py
- `D7.3 "Amount at risk" is the total amount of fraud transactions, added to the EDA summary` --references--> `amount_totals()`  [INFERRED]
  docs/DECISIONS.md → src/fraud_detection/eda.py
- `Key facts learned (append only)` --references--> `amount_totals()`  [INFERRED]
  docs/PROGRESS.md → src/fraud_detection/eda.py
- `2026-12-21 – Phase 3 (completed)` --references--> `summarize()`  [INFERRED]
  docs/PROGRESS.md → src/fraud_detection/eda.py
- `D6.8 Reproducibility of evaluation outputs` --references--> `load_for_scoring()`  [INFERRED]
  docs/DECISIONS.md → src/fraud_detection/models/train.py

## Import Cycles
- None detected.

## Communities (38 total, 7 thin omitted)

### Community 0 - "pandas"
Cohesion: 0.06
Nodes (20): D6.4 Scoring new CSVs uses a pandas copy of the features, parity-tested against Spark, get_config(), load_config(), _account(), generate(), test_split_boundaries_are_chronological(), test_config_loads_with_fixed_seed(), test_paths_are_absolute_and_inside_repo() (+12 more)

### Community 1 - "download.py"
Cohesion: 0.09
Nodes (14): already_downloaded(), count_fraud(), count_rows(), DatasetVerificationError, download_from_kaggle(), find_csv(), is_auth_error(), KaggleAuthError (+6 more)

### Community 2 - "Transaction Fraud Detection – Audit Anomaly Analytics"
Cohesion: 0.05
Nodes (33): Data, Intended use, Limitations, Model, Model card: transaction fraud scoring, Performance (test split, evaluated once), 1. Project summary, 2. Dataset (+25 more)

### Community 3 - "eda.py"
Cohesion: 0.11
Nodes (22): amount_summary(), amount_totals(), balance_mismatch_by_type(), benford_expected(), benford_test(), class_balance(), first_digit(), flagged_fraud_summary() (+14 more)

### Community 4 - "paths"
Cohesion: 0.10
Nodes (21): paths, clean_parquet, data_quality_report, dataset_info, eda_notebook, eda_summary, features_a, features_b (+13 more)

### Community 5 - "CLAUDE.md – Working rules for this repository"
Cohesion: 0.20
Nodes (9): 1. At the start of EVERY session (before writing any code), 2. Phase discipline, 3. No hallucination rules, 4. Ask the human before you, 5. Never, 6. Before ending a session (even mid-phase), 7. Git and commits – work like a professional engineer, CLAUDE.md – Working rules for this repository (+1 more)

### Community 6 - "evaluate.py"
Cohesion: 0.06
Nodes (27): D7.4 Threshold slider reads an exported table, not the model, at_threshold(), evaluate_model(), leakage_markdown(), _load(), main(), max_f1_threshold(), model_card_markdown() (+19 more)

### Community 7 - "test_quality_checks.py"
Cohesion: 0.09
Nodes (22): CheckResult, fixture_csv(), fixture_pdf(), spark(), affected(), config(), raw(), results() (+14 more)

### Community 12 - "predict.py"
Cohesion: 0.07
Nodes (20): D7.5 Scoring page reuses `predict.score_transactions`, 2026-12-21 – Phase 0, 2026-12-21 – Phase 0 (completed), 2026-12-21 – Phase 1 (completed), 2026-12-21 – Phase 2 (completed), 2026-12-21 – Phase 3 (completed), 2026-12-21 – Phase 4 (completed), 2026-12-21 – Phase 5 (completed) (+12 more)

### Community 14 - "Phase 3 – EDA findings"
Cohesion: 0.05
Nodes (39): D0.1 Java 17 from Homebrew `openjdk@17`, pinned via `JAVA_HOME` in the Makefile, D0.2 `uv` manages the virtual environment, D0.3 Makefile targets for later phases fail loudly, D0.4 graphify graph built with the AST-only CLI, D0.5 Machine-specific Claude Code hooks stay out of git, D1.1 Skip check counts newlines instead of parsing the CSV, D1.2 Exact row count, taken from config, D1.3 Auth failures exit with code 2 and a help message (+31 more)

### Community 16 - "quality_checks.py"
Cohesion: 0.08
Nodes (24): extract(), load(), main(), _rel(), render_report(), run_etl(), transform(), _balance_mismatch_orig() (+16 more)

### Community 17 - "test_build_features.py"
Cohesion: 0.20
Nodes (9): D4.2 History windows cover strictly earlier steps, over all transaction types, as_dict(), history(), test_dest_history_values(), test_is_round(), test_orig_history_values(), test_window_features_use_only_earlier_steps(), test_written_feature_set_a_has_no_leaky_columns() (+1 more)

### Community 18 - "test_download.py"
Cohesion: 0.14
Nodes (14): Current state, Key facts learned (append only), Known issues / open questions, Phase tracker, Progress, test_count_rows_excludes_header(), test_run_auth_failure_prints_help_and_exits_nonzero(), test_run_downloads_verifies_and_writes_info() (+6 more)

### Community 19 - "build_features.py"
Cohesion: 0.09
Nodes (13): get_spark(), add_history_features(), assign_split(), build_feature_frame(), check_feature_sets(), is_round(), main(), past_window() (+5 more)

### Community 20 - "Data quality report"
Cohesion: 0.50
Nodes (3): Checks, Data quality report, Label sanity: fraud by transaction type

### Community 21 - "train.py"
Cohesion: 0.07
Nodes (20): anomaly_score(), base_rates(), build_pipeline(), downsample_negatives(), evaluate(), fit_candidate(), ForbiddenSplitError, load_for_scoring() (+12 more)

### Community 22 - "test_train.py"
Cohesion: 0.06
Nodes (25): D5.1 Drop `day` from the model inputs (owner decision; resolves D4.6), D5.2 The test split cannot be loaded in Phase 5, D5.3 Downsampling, tuning and model choices, D5.4 Results (validation, from reports/metrics.json), D5.5 Leakage measured: set B is perfect on validation, D5.6 Reproducibility, D5.7 Redundant features kept (D4.4), Phase 5 – Modelling (+17 more)

### Community 23 - "grids"
Cohesion: 0.11
Nodes (18): dummy, hist_gradient_boosting, isolation_forest, logistic_regression, random_forest, learning_rate, max_iter, max_leaf_nodes (+10 more)

### Community 24 - "test_eda.py"
Cohesion: 0.20
Nodes (7): test_amount_totals_on_fixture(), test_benford_expected_sums_to_one(), test_benford_test_on_benford_data_conforms(), test_benford_test_on_uniform_digits_does_not_conform(), test_first_digit(), test_first_digit_drops_zero_and_negative(), test_fraud_by_type_on_fixture()

### Community 25 - "data.py"
Cohesion: 0.07
Nodes (24): allowed_roots(), app_config(), artifact_path(), benford_table(), _cells(), confusion_frame(), curve_for(), fraud_by_type_table() (+16 more)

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
Cohesion: 0.10
Nodes (15): app_env(), project(), _run(), test_app_never_opens_data_dir(), spy(), test_data_quality_renders_report_tables(), test_every_page_runs_without_exceptions(), test_missing_artifacts_show_make_hint() (+7 more)

### Community 33 - "charts.py"
Cohesion: 0.25
Nodes (5): benford_chart(), confusion_chart(), fraud_by_type_chart(), pr_curve_chart(), _style()

### Community 34 - "pytest"
Cohesion: 0.23
Nodes (6): test_split_summary_json_matches_written_splits(), test_max_f1_threshold_and_counts(), test_metrics_have_test_section_for_every_model(), test_precision_at_k(), test_recall_at_precision(), test_threshold_curve_matches_at_threshold()

### Community 35 - "_evaluate"
Cohesion: 0.28
Nodes (4): D6.1 The test split is used once, for reporting only, _evaluate(), evaluated(), test_threshold_is_chosen_on_validation_only()

### Community 36 - "Phase 6 – Evaluation and explainability"
Cohesion: 0.29
Nodes (7): D6.2 Threshold: maximise F1 on validation, apply unchanged to test, D6.3 Test PR-AUC is higher than validation mostly because of the base rate, D6.5 Explanations: SHAP in log-odds, twins merged into one reason, D6.6 Leakage, measured on both splits, D6.7 Audit view of the results, D6.8 Reproducibility of evaluation outputs, Phase 6 – Evaluation and explainability

## Knowledge Gaps
- **1 isolated node(s):** `fraud-detection`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 400 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `load_config()` connect `pandas` to `download.py`, `evaluate.py`, `test_quality_checks.py`, `predict.py`, `quality_checks.py`, `test_download.py`, `build_features.py`, `train.py`, `test_train.py`, `data.py`, `test_dashboard.py`, `built`?**
  _High betweenness centrality (0.080) - this node is a cross-community bridge._
- **Are the 14 inferred relationships involving `load_config()` (e.g. with `build_project()` and `built()`) actually correct?**
  _`load_config()` has 14 INFERRED edges - model-reasoned connections that need verification._
- **What connects `fraud-detection` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `pandas` be split into smaller, more focused modules?**
  _Cohesion score 0.06292517006802721 - nodes in this community are weakly interconnected._
- **Why does `Design decisions` connect `Phase 3 – EDA findings` to `test_train.py`, `Phase 6 – Evaluation and explainability`?**
  _High betweenness centrality (0.057) - this node is a cross-community bridge._
- **Should `download.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09388335704125178 - nodes in this community are weakly interconnected._
- **Why does `Phase 7 – Streamlit dashboard` connect `Phase 3 – EDA findings` to `evaluate.py`, `predict.py`?**
  _High betweenness centrality (0.035) - this node is a cross-community bridge._