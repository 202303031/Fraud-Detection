# Graph Report - Fraud Detection  (2026-12-21)

## Corpus Check
- 16 files · ~5,061 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 6, .example 1)

## Summary
- 111 nodes · 105 edges · 16 communities (9 shown, 7 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `58f971fb`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- config.py
- paths
- Transaction Fraud Detection – Audit Anomaly Analytics
- 4. Phases
- config.yaml
- CLAUDE.md – Working rules for this repository
- Progress
- spark
- fraud-detection
- Phase 0 – Setup

## God Nodes (most connected - your core abstractions)
1. `paths` - 14 edges
2. `load_config()` - 9 edges
3. `dataset` - 5 edges
4. `spark` - 5 edges
5. `get_config()` - 4 edges
6. `split` - 4 edges
7. `project` - 3 edges
8. `test_config_loads_with_fixed_seed()` - 2 edges
9. `test_paths_are_absolute_and_inside_repo()` - 2 edges
10. `test_split_ratios_sum_to_one()` - 2 edges

## Surprising Connections (you probably didn't know these)
- `test_config_loads_with_fixed_seed()` --calls--> `load_config()`  [EXTRACTED]
  tests/test_config.py → src/fraud_detection/config.py
- `test_paths_are_absolute_and_inside_repo()` --calls--> `load_config()`  [EXTRACTED]
  tests/test_config.py → src/fraud_detection/config.py
- `test_split_ratios_sum_to_one()` --calls--> `load_config()`  [EXTRACTED]
  tests/test_config.py → src/fraud_detection/config.py

## Import Cycles
- None detected.

## Communities (16 total, 7 thin omitted)

### Community 0 - "config.py"
Cohesion: 0.17
Nodes (5): get_config(), load_config(), test_config_loads_with_fixed_seed(), test_paths_are_absolute_and_inside_repo(), test_split_ratios_sum_to_one()

### Community 1 - "paths"
Cohesion: 0.14
Nodes (14): paths, clean_parquet, data_quality_report, dataset_info, features_a, features_b, figures_dir, fixture_csv (+6 more)

### Community 2 - "Transaction Fraud Detection – Audit Anomaly Analytics"
Cohesion: 0.14
Nodes (12): 1. Project summary, 2. Dataset, 3. Repository structure, 5. Non-negotiable rules for the code, 6. Context management with graphify, 7. `docs/PROGRESS.md` template, 8. Resume bullets (fill in ONLY after Phase 6, from `reports/metrics.json`), Automatic download (Phase 1) (+4 more)

### Community 3 - "4. Phases"
Cohesion: 0.18
Nodes (11): 4. Phases, Phase 0 – Project setup and context system, Phase 1 – Data acquisition, Phase 2 – PySpark ETL and data validation, Phase 3 – Exploratory data analysis, Phase 4 – Feature engineering, Phase 5 – Modelling, Phase 6 – Evaluation and explainability (+3 more)

### Community 4 - "config.yaml"
Cohesion: 0.13
Nodes (14): dataset, expected_columns, expected_rows, kaggle_slug, max_step, project, name, random_seed (+6 more)

### Community 5 - "CLAUDE.md – Working rules for this repository"
Cohesion: 0.20
Nodes (9): 1. At the start of EVERY session (before writing any code), 2. Phase discipline, 3. No hallucination rules, 4. Ask the human before you, 5. Never, 6. Before ending a session (even mid-phase), 7. Git and commits – work like a professional engineer, CLAUDE.md – Working rules for this repository (+1 more)

### Community 6 - "Progress"
Cohesion: 0.22
Nodes (8): 2026-12-21 – Phase 0, 2026-12-21 – Phase 0 (completed), Current state, Key facts learned (append only), Known issues / open questions, Phase tracker, Progress, Session log (newest first)

### Community 7 - "spark"
Cohesion: 0.40
Nodes (5): spark, app_name, driver_memory, master, shuffle_partitions

### Community 14 - "Phase 0 – Setup"
Cohesion: 0.25
Nodes (7): D0.1 Java 17 from Homebrew `openjdk@17`, pinned via `JAVA_HOME` in the Makefile, D0.2 `uv` manages the virtual environment, D0.3 Makefile targets for later phases fail loudly, D0.4 graphify graph built with the AST-only CLI, D0.5 Machine-specific Claude Code hooks stay out of git, Design decisions, Phase 0 – Setup

## Knowledge Gaps
- **1 isolated node(s):** `fraud-detection`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 83 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `paths` connect `paths` to `config.yaml`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **What connects `fraud-detection` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `paths` be split into smaller, more focused modules?**
  _Cohesion score 0.14285714285714285 - nodes in this community are weakly interconnected._
- **Why does `Transaction Fraud Detection – Audit Anomaly Analytics` connect `Transaction Fraud Detection – Audit Anomaly Analytics` to `4. Phases`?**
  _High betweenness centrality (0.035) - this node is a cross-community bridge._
- **Should `Transaction Fraud Detection – Audit Anomaly Analytics` be split into smaller, more focused modules?**
  _Cohesion score 0.14285714285714285 - nodes in this community are weakly interconnected._
- **Why does `4. Phases` connect `4. Phases` to `Transaction Fraud Detection – Audit Anomaly Analytics`?**
  _High betweenness centrality (0.031) - this node is a cross-community bridge._
- **Should `config.yaml` be split into smaller, more focused modules?**
  _Cohesion score 0.13333333333333333 - nodes in this community are weakly interconnected._