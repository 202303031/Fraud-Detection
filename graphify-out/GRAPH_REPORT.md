# Graph Report - Fraud Detection  (2026-12-21)

## Corpus Check
- 29 files · ~12,500 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 4, .example 1, .ipynb 1)

## Summary
- 378 nodes · 663 edges · 21 communities (14 shown, 7 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 7 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `29c791fa`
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
- numpy
- test_download.py
- pathlib
- Data quality report

## God Nodes (most connected - your core abstractions)
1. `CheckResult` - 17 edges
2. `paths` - 16 edges
3. `load_config()` - 16 edges
4. `summarize()` - 14 edges
5. `run_etl()` - 14 edges
6. `_save()` - 11 edges
7. `benford_test()` - 11 edges
8. `run_all_checks()` - 11 edges
9. `run()` - 10 edges
10. `verify_csv()` - 9 edges

## Surprising Connections (you probably didn't know these)
- `2026-12-21 – Phase 3 (completed)` --references--> `summarize()`  [INFERRED]
  docs/PROGRESS.md → src/fraud_detection/eda.py
- `Known issues / open questions` --references--> `test_run_auth_failure_prints_help_and_exits_nonzero()`  [EXTRACTED]
  docs/PROGRESS.md → tests/test_download.py
- `tmp_config()` --calls--> `load_config()`  [INFERRED]
  tests/test_download.py → src/fraud_detection/config.py
- `config()` --calls--> `load_config()`  [INFERRED]
  tests/test_quality_checks.py → src/fraud_detection/config.py
- `etl_run()` --calls--> `load_config()`  [INFERRED]
  tests/test_etl_pipeline.py → src/fraud_detection/config.py

## Import Cycles
- None detected.

## Communities (21 total, 7 thin omitted)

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
Cohesion: 0.14
Nodes (18): amount_summary(), balance_mismatch_by_type(), class_balance(), flagged_fraud_summary(), fraud_by_hour(), fraud_by_step(), fraud_by_type(), fraud_empties_origin() (+10 more)

### Community 4 - "paths"
Cohesion: 0.05
Nodes (39): dataset, expected_columns, expected_rows, kaggle_slug, max_step, transaction_types, paths, clean_parquet (+31 more)

### Community 5 - "CLAUDE.md – Working rules for this repository"
Cohesion: 0.20
Nodes (9): 1. At the start of EVERY session (before writing any code), 2. Phase discipline, 3. No hallucination rules, 4. Ask the human before you, 5. Never, 6. Before ending a session (even mid-phase), 7. Git and commits – work like a professional engineer, CLAUDE.md – Working rules for this repository (+1 more)

### Community 6 - "Progress"
Cohesion: 0.18
Nodes (10): 2026-12-21 – Phase 0, 2026-12-21 – Phase 0 (completed), 2026-12-21 – Phase 1 (completed), 2026-12-21 – Phase 2 (completed), 2026-12-21 – Phase 3 (completed), Current state, Key facts learned (append only), Phase tracker (+2 more)

### Community 7 - "test_quality_checks.py"
Cohesion: 0.15
Nodes (19): CheckResult, affected(), config(), raw(), results(), test_balance_mismatch_orig(), test_check_columns_rejects_missing_column(), test_check_types_rejects_wrong_type() (+11 more)

### Community 14 - "Phase 3 – EDA findings"
Cohesion: 0.07
Nodes (27): D0.1 Java 17 from Homebrew `openjdk@17`, pinned via `JAVA_HOME` in the Makefile, D0.2 `uv` manages the virtual environment, D0.3 Makefile targets for later phases fail loudly, D0.4 graphify graph built with the AST-only CLI, D0.5 Machine-specific Claude Code hooks stay out of git, D1.1 Skip check counts newlines instead of parsing the CSV, D1.2 Exact row count, taken from config, D1.3 Auth failures exit with code 2 and a help message (+19 more)

### Community 16 - "quality_checks.py"
Cohesion: 0.13
Nodes (16): _balance_mismatch_orig(), check_types(), count_duplicates(), fraud_by_type(), hard_failure_condition(), _merchant_dest_no_balance(), _merchant_dest_with_balance(), _negative_amount() (+8 more)

### Community 17 - "numpy"
Cohesion: 0.12
Nodes (11): benford_expected(), benford_test(), first_digit(), _account(), generate(), test_benford_expected_sums_to_one(), test_benford_test_on_benford_data_conforms(), test_benford_test_on_uniform_digits_does_not_conform() (+3 more)

### Community 18 - "test_download.py"
Cohesion: 0.19
Nodes (10): Known issues / open questions, test_count_rows_excludes_header(), test_run_auth_failure_prints_help_and_exits_nonzero(), test_run_downloads_verifies_and_writes_info(), test_run_skips_when_already_downloaded(), test_verify_csv_rejects_wrong_columns(), test_verify_csv_rejects_wrong_row_count(), test_verify_csv_returns_stats() (+2 more)

### Community 19 - "pathlib"
Cohesion: 0.20
Nodes (3): fixture_csv(), fixture_pdf(), spark()

### Community 20 - "Data quality report"
Cohesion: 0.50
Nodes (3): Checks, Data quality report, Label sanity: fraud by transaction type

## Knowledge Gaps
- **1 isolated node(s):** `fraud-detection`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 188 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `load_config()` connect `etl_pipeline.py` to `download.py`, `test_quality_checks.py`, `test_download.py`?**
  _High betweenness centrality (0.038) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `load_config()` (e.g. with `tmp_config()` and `etl_run()`) actually correct?**
  _`load_config()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `fraud-detection` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `etl_pipeline.py` be split into smaller, more focused modules?**
  _Cohesion score 0.060496067755595885 - nodes in this community are weakly interconnected._
- **Why does `summarize()` connect `eda.py` to `Progress`, `numpy`?**
  _High betweenness centrality (0.029) - this node is a cross-community bridge._
- **Should `download.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0953058321479374 - nodes in this community are weakly interconnected._
- **Should `Transaction Fraud Detection – Audit Anomaly Analytics` be split into smaller, more focused modules?**
  _Cohesion score 0.08 - nodes in this community are weakly interconnected._