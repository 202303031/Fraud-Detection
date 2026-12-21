# Transaction Fraud Detection – Audit Anomaly Analytics

> **Master specification.** This file is the single source of truth for WHAT to build.
> `CLAUDE.md` says HOW to work. `docs/PROGRESS.md` says WHERE we are.
> Build in phases. **After each phase: stop and ask the human before starting the next one.**

---

## 1. Project summary

An end-to-end fraud and anomaly detection system for financial transactions, framed for
**audit analytics**: an auditor cannot review millions of transactions, so the system
ingests them, validates data quality, scores every transaction for fraud risk, and shows
the riskiest ones with a reason for each flag.

Pipeline:

```
Kaggle (PaySim CSV, 6.3M rows)
   │  Phase 1: auto-download
   ▼
PySpark ETL + data-quality checks  ──►  clean Parquet + data_quality_report.md
   │  Phase 2
   ▼
EDA (figures, Benford's Law test)                      Phase 3
   ▼
Feature engineering (PySpark window functions, pandas)  Phase 4
   ▼
Models: Logistic Regression, Random Forest, HistGradientBoosting
        + unsupervised Isolation Forest                 Phase 5
   ▼
Evaluation (PR-AUC, precision@K, threshold) + explanations (SHAP)   Phase 6
   ▼
Streamlit dashboard (overview, model performance, score a CSV)      Phase 7
   ▼
Tests, Docker, CI, final README                                     Phase 8
```

**Tech stack:** Python 3.11, PySpark 3.5 (local mode, needs Java 17), pandas, NumPy,
scikit-learn, Matplotlib, SHAP, Streamlit, pytest, Docker, GitHub Actions.
Optional (Phase 9): FastAPI, MLflow, LightGBM, Power BI.

---

## 2. Dataset

| Item | Value |
|---|---|
| Name | Synthetic Financial Datasets For Fraud Detection (PaySim) |
| Kaggle slug | `ealaxi/paysim1` |
| URL | https://www.kaggle.com/datasets/ealaxi/paysim1 |
| Size | ~6.36M rows, 11 columns, ~470 MB CSV |
| Fraud rate | ~0.13% (about 8.2K fraud rows) |
| Time | `step` = 1 hour; 744 steps ≈ 30 days |

Columns: `step, type, amount, nameOrig, oldbalanceOrg, newbalanceOrig, nameDest,
oldbalanceDest, newbalanceDest, isFraud, isFlaggedFraud`.

### ⚠️ Leakage warning (important, read before Phase 4)

The dataset's own description says that transactions detected as fraud are **cancelled**, so
the four balance columns (`oldbalanceOrg, newbalanceOrig, oldbalanceDest, newbalanceDest`)
**must not be used as model features**: they reflect the outcome, not information available
before the decision. `isFlaggedFraud` is the old rule-based system's flag and must not be a
feature either.

Many public notebooks use "balance error" features and report near-perfect scores. That is
leakage. This project handles it explicitly:

- **Balance columns ARE used in ETL** for data-quality checks (that is validation, not modelling).
- **Feature set A ("deployable")**: no balance columns, no `isFlaggedFraud`. **This is the final model.**
- **Feature set B ("leaky")**: A + balance-error features. Trained only to **measure and
  report** how much leakage inflates the score. Documented in the README as a finding.

This is a key interview talking point: "I found the leakage and quantified it."

### Automatic download (Phase 1)

`src/fraud_detection/data/download.py` must:

1. Skip the download if `data/raw/paysim.csv` already exists and its row count matches.
2. Otherwise download with `kagglehub.dataset_download("ealaxi/paysim1")`, find the CSV in
   the returned folder, and copy it to `data/raw/paysim.csv`.
3. If Kaggle authentication fails, print clear instructions and exit with a non-zero code:
   - Kaggle → Settings → API → **Create New Token** → downloads `kaggle.json`
   - Put it at `~/.kaggle/kaggle.json` (Windows: `C:\Users\<you>\.kaggle\kaggle.json`),
     **or** set `KAGGLE_USERNAME` and `KAGGLE_KEY` in `.env`
4. Verify: row count (~6.36M), the 11 expected columns, and fraud count; write
   `data/raw/DATASET_INFO.json` (source, download date, rows, fraud rows, file size, SHA-256).
5. **Never** commit the data, `kaggle.json`, or `.env`. All are in `.gitignore`.

Run with: `make data` (or `python -m fraud_detection.data.download`).

---

## 3. Repository structure

```
Fraud-Detection/
├── CLAUDE.md                      # working rules for Claude Code (auto-loaded each session)
├── README.md                      # public project page + short "Project Status" table
├── PROJECT_SPEC.md                # this file
├── docs/
│   ├── PROGRESS.md                # phase tracker + session log (source of truth for status)
│   └── DECISIONS.md               # why each design choice was made
├── config/config.yaml             # paths, split ratios, random seed, model params
├── data/                          # gitignored
│   ├── raw/                       # paysim.csv, DATASET_INFO.json
│   └── processed/                 # clean.parquet, features_*.parquet
├── src/fraud_detection/
│   ├── __init__.py
│   ├── config.py                  # loads config.yaml
│   ├── data/download.py
│   ├── etl/spark_session.py
│   ├── etl/etl_pipeline.py
│   ├── etl/quality_checks.py
│   ├── features/build_features.py
│   ├── models/train.py
│   ├── models/evaluate.py
│   ├── models/explain.py
│   └── models/predict.py          # load model, score a DataFrame
├── app/streamlit_app.py           # + app/views/*.py (not pages/, see D7.2)
├── notebooks/01_eda.ipynb
├── models/                        # gitignored except model_card.md
├── reports/
│   ├── data_quality_report.md
│   ├── metrics.json               # ONLY source for numbers quoted anywhere
│   └── figures/*.png
├── tests/
│   ├── fixtures/sample_transactions.csv   # ~2,000 rows, made-up but valid; used by CI
│   └── test_*.py
├── graphify-out/                  # knowledge graph (commit GRAPH_REPORT.md + graph.json)
├── requirements.txt
├── Makefile
├── Dockerfile
├── .github/workflows/ci.yml
├── .env.example                   # KAGGLE_USERNAME=, KAGGLE_KEY=
└── .gitignore
```

Makefile targets: `setup, data, etl, eda, features, train, evaluate, app, test, lint, all`.

---

## 4. Phases

Each phase lists **Goal → Tasks → Deliverables → Definition of Done (DoD)**.
A phase is complete only when every DoD item is checked. Then: update `docs/PROGRESS.md`
and the README status table, rebuild the graph, commit, and **STOP and ask the human**.

### Phase 0 – Project setup and context system

**Goal:** an empty but runnable project with the memory system in place.

Tasks:
- Create the folder structure from section 3, `requirements.txt`, `Makefile`, `.gitignore`,
  `.env.example`, `config/config.yaml`, `src/fraud_detection/config.py`.
- Create `docs/PROGRESS.md` from the template in section 7, and `docs/DECISIONS.md`.
- Create the README skeleton with a "Project Status" table (all phases ⬜).
- Check prerequisites and report versions: Python 3.11, Java 17 (`java -version`), pip.
  On Windows recommend WSL2 for PySpark; if native Windows, note the `winutils` requirement.
- Install graphify (section 6), build the first graph, run `graphify claude install`.
- Create `.claude/settings.json` to turn off AI attribution in commits and PRs, and commit it:
  ```json
  {
    "attribution": { "commit": "", "pr": "" }
  }
  ```
- Confirm `git config user.name` and `git config user.email` are the owner's own details
  (ask the human if they are not set; never set them yourself).
- `git init`, first commit: `chore: initial project scaffold`.

DoD:
- [ ] `pip install -r requirements.txt` succeeds in a fresh virtual environment
- [ ] `python -c "import pyspark, sklearn, pandas, shap, streamlit"` works
- [ ] `java -version` shows 17
- [ ] `docs/PROGRESS.md`, `docs/DECISIONS.md`, README status table exist
- [ ] `graphify-out/GRAPH_REPORT.md` exists
- [ ] `.claude/settings.json` exists; `git log -1` shows no `Co-Authored-By` trailer

### Phase 1 – Data acquisition

**Goal:** the dataset downloads itself, reproducibly.

Tasks: implement `download.py` exactly as in section 2; add `make data`.

DoD:
- [ ] `make data` on a clean clone downloads and verifies the CSV
- [ ] Running it again skips the download
- [ ] Missing credentials produce a clear message, not a stack trace
- [ ] `data/raw/DATASET_INFO.json` written; `git status` shows no data files

### Phase 2 – PySpark ETL and data validation

**Goal:** raw CSV → validated, typed, clean Parquet + a data-quality report.

Tasks:
- `spark_session.py`: local mode, driver memory from config (default 4g), shuffle partitions ~8.
- **Extract:** read the CSV with an **explicit schema** (no `inferSchema`).
- **Validate** (`quality_checks.py`), each check reporting count and % of rows affected:
  - required columns present, correct types, no nulls in key columns
  - `amount >= 0`; `type` in the 5 known values; `step` in 1..744
  - duplicate rows
  - balance consistency: `oldbalanceOrg - amount != newbalanceOrig` (report only; do not drop)
  - zero-balance anomalies (amount > 0 but both origin balances are 0)
  - merchant destinations (`nameDest` starts with `M`) have no balance data
  - label sanity: fraud only in `TRANSFER` and `CASH_OUT`? Report the counts by type
- **Transform:** rename to snake_case, add `hour_of_day = step % 24`, `day = step // 24`,
  `is_merchant_dest`; drop rows only for hard failures (nulls, negative amounts), and log how many.
- **Load:** write `data/processed/clean.parquet`, partitioned by `type`.
- Write `reports/data_quality_report.md` (table: check, rows affected, %, action taken).

DoD:
- [ ] `make etl` runs end to end
- [ ] Row count in = row count out + dropped rows (asserted in code)
- [ ] `reports/data_quality_report.md` generated with real numbers
- [ ] Unit tests for each quality check pass on the fixture file

### Phase 3 – Exploratory data analysis

**Goal:** understand the data; every modelling decision later must trace back to a finding here.

Tasks (`notebooks/01_eda.ipynb`, figures saved to `reports/figures/`):
- class imbalance; fraud by transaction type; amount distribution (log scale) fraud vs normal
- fraud vs normal over time (by step, hour of day)
- **Benford's Law test** on transaction amounts (first-digit distribution vs expected).
  Auditors use this forensic technique; compare fraud vs normal
- write 5–8 key findings into `docs/DECISIONS.md`

DoD:
- [ ] Notebook runs top to bottom without errors
- [ ] At least 6 figures saved
- [ ] Findings written to `docs/DECISIONS.md`

### Phase 4 – Feature engineering

**Goal:** leak-free features computed with only past information.

Tasks (`build_features.py`, PySpark for the heavy parts):
- **Scope:** model only `TRANSFER` and `CASH_OUT` if Phase 3 confirms fraud occurs only there
  (justify it in `DECISIONS.md`). This also cuts the data roughly in half.
- **Feature set A (deployable):**
  - `log_amount`, `hour_of_day`, `day`, `type` (one-hot), `is_round_amount`
  - destination history, computed with **PySpark window functions over earlier steps only**:
    `dest_txn_count_before`, `dest_amount_mean_before`, `amount_vs_dest_mean`,
    `dest_unique_senders_before`
  - origin history in the same way (note in DECISIONS.md how often origins repeat)
- **Feature set B (leaky, for comparison only):** A + `error_balance_orig = new + amount - old`,
  `error_balance_dest`, and the raw balance columns.
- **Chronological split** by `step`: train / validation / test = 70 / 15 / 15 of rows,
  ordered by time. Never shuffle across time. Assert every split contains fraud cases.
- Save `features_A.parquet`, `features_B.parquet` with a `split` column.

DoD:
- [ ] A unit test proves window features use only earlier steps (no future information)
- [ ] Feature set A contains no balance column and no `isFlaggedFraud` (asserted in a test)
- [ ] Split sizes and fraud counts per split logged to `docs/PROGRESS.md`

### Phase 5 – Modelling

**Goal:** compare sensible models honestly.

Tasks (`train.py`, scikit-learn `Pipeline` for each):
- **Training data:** downsample normal transactions in the TRAIN split only (ratio in config,
  e.g. 20:1) to make training fast. Validation and test keep the real distribution.
- Models on feature set A:
  1. `DummyClassifier` (baseline: shows why accuracy is useless here)
  2. `LogisticRegression` (scaled, `class_weight="balanced"`)
  3. `RandomForestClassifier` (`class_weight="balanced_subsample"`)
  4. `HistGradientBoostingClassifier` (fast on large data)
  5. `IsolationForest` (unsupervised; trained without labels, scored with labels afterwards)
- Light hyperparameter tuning on the VALIDATION split only (small grid, documented).
- Train the best model on feature set B as well, to measure leakage.
- Save models to `models/`, with all metrics in `reports/metrics.json`.

DoD:
- [ ] `make train` reproduces the results with a fixed random seed
- [ ] `reports/metrics.json` holds validation metrics for every model
- [ ] The test split has **not** been touched yet

### Phase 6 – Evaluation and explainability

**Goal:** audit-relevant evaluation, run once on the untouched test split.

Tasks (`evaluate.py`, `explain.py`):
- Metrics on TEST: **PR-AUC (average precision)** as the main metric, ROC-AUC,
  precision/recall/F1 at the chosen threshold, **precision@K** for K = 100, 500, 1000
  ("if auditors can review only K transactions, how many are fraud?"), recall at precision ≥ 0.90.
- **Threshold selection** on VALIDATION (maximise F1, or a cost-based rule from config),
  then applied to test.
- Figures: PR curves for all models, confusion matrix, feature importance.
- **SHAP**: global summary plot, plus per-transaction explanations for the top flagged ones.
- **Leakage report**: feature set A vs B PR-AUC, side by side.
- `models/model_card.md`: data, intended use, metrics, limitations (synthetic data!).

DoD:
- [ ] `reports/metrics.json` has the test metrics; every number in the README comes from it
- [ ] Figures saved; leakage comparison written up
- [ ] `predict.py` scores a new CSV and returns `risk_score` and the top 3 reasons per row

### Phase 7 – Streamlit dashboard

**Goal:** what an auditor would actually open.

Pages:
1. **Overview:** KPIs (transactions, fraud rate, amount at risk), fraud by type, Benford chart.
2. **Data quality:** renders `data_quality_report.md` as tables.
3. **Model performance:** PR curves, a **threshold slider** that updates precision, recall and
   "alerts per day" live, plus the confusion matrix.
4. **Score transactions:** upload a CSV (same schema), validate it, score it, show the riskiest
   transactions sorted by score with SHAP reasons, and download the results as CSV.

Rules: cache loaded models and data (`st.cache_resource` / `st.cache_data`); the app must run
using only `models/` + `reports/` + `tests/fixtures/` (no 470 MB file needed for the demo).

DoD:
- [ ] `make app` starts the dashboard; every page works with the fixture CSV
- [ ] A bad upload (wrong columns) shows a friendly error
- [ ] Screenshots saved to `reports/figures/app_*.png` for the README

### Phase 8 – Quality, packaging and README

**Goal:** a repo a recruiter can clone and run.

Tasks:
- pytest coverage of quality checks, features, predict; `ruff` lint clean.
- `Dockerfile` for the Streamlit app.
- GitHub Actions: lint + tests on every push (uses the fixture file, no Kaggle needed).
- Final README: problem, architecture diagram (Mermaid), dataset + leakage note, how to run
  (`make all`), results table from `metrics.json`, screenshots, limitations, future work.

DoD:
- [ ] Fresh clone → `make setup data all` works
- [ ] CI is green
- [ ] README results match `reports/metrics.json` exactly

### Phase 9 – Optional extras (only if the human asks; each one is its own mini-phase)

- **FastAPI** `/predict` endpoint (JSON in, risk score + reasons out) + Docker Compose
- **MLflow** experiment tracking for Phase 5 runs
- **LightGBM / XGBoost** comparison
- **Power BI** dashboard built on an exported `scored_transactions.csv`
- **Drift monitoring** (e.g. Evidently): compare the first and last weeks of the data
- **Rule engine vs ML**: compare against `isFlaggedFraud` (the old rule) as a baseline story

---

## 5. Non-negotiable rules for the code

- Config-driven: paths, seed, ratios and parameters live in `config/config.yaml`, not hard-coded.
- Random seed fixed everywhere (default 42).
- Logging via `logging`, not `print`, in `src/`.
- Type hints and short docstrings on public functions.
- No notebook-only logic: notebooks import from `src/`.
- Never commit data, models larger than 50 MB, `.env`, or `kaggle.json`.
- Never write a metric into any document by hand: it must come from `reports/metrics.json`.
- Git: small, meaningful Conventional Commits made when a working unit is done; no AI
  attribution in commits, PRs, comments or docs (full rules in `CLAUDE.md`, section 7).

---

## 6. Context management with graphify

graphify maps the repo into a knowledge graph so a new Claude Code session can understand the
code by reading one report instead of opening every file.

One-time setup (Phase 0):

```bash
pip install graphifyy          # PyPI name has two y's; the command is `graphify`
graphify install               # registers the /graphify skill with Claude Code
# then, inside Claude Code in the repo:
/graphify .                    # builds graphify-out/ (GRAPH_REPORT.md, graph.json, graph.html)
# back in the terminal:
graphify claude install        # adds CLAUDE.md rules + a hook so Claude uses the graph
```

After every phase: rebuild the graph (`/graphify . --update`) before committing.
Commit `graphify-out/GRAPH_REPORT.md` and `graph.json` so a fresh clone has them.

---

## 7. `docs/PROGRESS.md` template

```markdown
# Progress

## Current state
- Current phase: 0
- Status: NOT STARTED | IN PROGRESS | DONE – WAITING FOR HUMAN APPROVAL
- Last updated: YYYY-MM-DD
- Next action: <one line>

## Phase tracker
| Phase | Name | Status | Date done | Commit |
|---|---|---|---|---|
| 0 | Setup and context system | ⬜ | | |
| 1 | Data acquisition | ⬜ | | |
| 2 | PySpark ETL and validation | ⬜ | | |
| 3 | EDA | ⬜ | | |
| 4 | Feature engineering | ⬜ | | |
| 5 | Modelling | ⬜ | | |
| 6 | Evaluation and explainability | ⬜ | | |
| 7 | Streamlit dashboard | ⬜ | | |
| 8 | Quality, packaging, README | ⬜ | | |

## Key facts learned (append only)
- e.g. "Fraud occurs only in TRANSFER and CASH_OUT (Phase 3)."

## Known issues / open questions
-

## Session log (newest first)
### YYYY-MM-DD – Phase N
- Done:
- Files changed:
- Decisions (details in DECISIONS.md):
- Next:
```

---

## 8. Resume bullets (fill in ONLY after Phase 6, from `reports/metrics.json`)

- Built a **PySpark ETL pipeline** over 6.3M transactions with data-quality checks (schema, balance mismatches).
- Trained **scikit-learn** models with a **time-based split**; found and quantified target leakage
  in the balance features (PR-AUC [B] vs [A]).
- Reached PR-AUC = [A] at a 0.13% fraud rate; benchmarked an unsupervised **Isolation Forest**.
- Built a **Streamlit** dashboard that scores transactions and explains each flag with **SHAP**.
