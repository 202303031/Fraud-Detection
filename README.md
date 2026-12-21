# Fraud-Detection

[![CI](https://github.com/202303031/Fraud-Detection/actions/workflows/ci.yml/badge.svg)](https://github.com/202303031/Fraud-Detection/actions/workflows/ci.yml)

Transaction fraud detection for audit analytics. An auditor cannot review millions of
transactions by hand. This project ingests 6.3 million mobile-money transactions, validates
their quality with PySpark, scores each one for fraud risk with a model that only uses
information available at payment time, and shows the riskiest transactions with a
plain-language reason for every flag.

**Stack:** Python 3.11, PySpark 3.5, pandas, scikit-learn, SHAP, Streamlit, pytest, ruff,
Docker, GitHub Actions.

## The problem

- **Scale:** 6,362,620 transactions, of which 8,213 are fraud.
- **Imbalance:** accuracy is meaningless here (a model that never predicts fraud is almost
  always right), so models are compared on PR-AUC and on precision among the top-K alerts, which is what an
  audit team with a fixed review budget actually works through.
- **Leakage:** the most "predictive" columns describe the account after the fraud happened.
  A model that uses them looks perfect and is useless (see [Leakage](#dataset-and-leakage)).

## Architecture

```mermaid
flowchart LR
    A[Kaggle download<br/>PaySim CSV, row counts verified] --> B[PySpark ETL<br/>explicit schema, snake_case]
    B --> Q[Data-quality checks<br/>data_quality_report.md]
    B --> C[(clean.parquet)]
    C --> D[EDA notebook<br/>figures, Benford test]
    C --> E[PySpark features<br/>past-only windows]
    E --> FA[(Set A: deployable,<br/>no balance columns)]
    E --> FB[(Set B: with balances,<br/>leakage demo)]
    FA --> T[Train 5 models<br/>chronological split]
    FB --> T
    T --> V[Evaluate on test<br/>PR-AUC, precision@K, SHAP]
    V --> P[predict.py<br/>pandas features, no Spark]
    P --> S[Streamlit dashboard]
    V --> S
    Q --> S
```

Training uses PySpark window functions over the full data. Scoring a new CSV rebuilds the
same features in pandas (`features/pandas_features.py`), parity-tested against the Spark
version, so the dashboard and the Docker image need neither Spark nor Java.

## Dataset and leakage

[PaySim](https://www.kaggle.com/datasets/ealaxi/paysim1) is a synthetic simulation of
mobile-money transactions over 743 hourly steps (one month). `make data` downloads it
from Kaggle (public, no credentials needed) and verifies rows, columns and fraud count.

- Fraud occurs only in `TRANSFER` (4,097 rows) and `CASH_OUT` (4,116 rows), so models are
  trained and scored on those two types; other types are reported as "not scored".
- **Leakage warning.** In 97.82% of fraud rows the amount equals the full origin balance,
  and the balance columns are recorded after the transaction. Feature set A (deployable)
  excludes every balance column and `isFlaggedFraud`; feature set B keeps them only to show
  the effect. With the same model, set B reaches a test PR-AUC of 0.999995 against 0.583367
  for set A: a near-perfect score that would not survive deployment.
- The data is split by time (whole steps, no shuffling). Train, validation and test keep
  their natural fraud rates, so test numbers reflect a later period, not a random sample.

<!-- splits-table:start -->
| Split | First step | Last step | Rows | Fraud rows | Fraud rate |
|---|---:|---:|---:|---:|---:|
| train | 1 | 323 | 1,951,895 | 3,643 | 0.00186639 |
| validation | 324 | 377 | 410,437 | 560 | 0.0013644 |
| test | 378 | 743 | 408,077 | 4,010 | 0.00982658 |
<!-- splits-table:end -->

## Results

All numbers come from [`reports/metrics.json`](reports/metrics.json) and are checked by
`tests/test_readme.py`. Thresholds were chosen on validation (max F1) and then applied
unchanged to the test split; the "at threshold" columns use that threshold.

<!-- results-table:start -->
| Model | Features | Validation PR-AUC | Test PR-AUC | Test ROC-AUC | Precision@100 | Precision@1000 | Precision at threshold | Recall at threshold | Alerts per day |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Histogram gradient boosting (best) | A | 0.395798 | 0.583367 | 0.94213 | 1.0 | 0.973 | 0.799801 | 0.400499 | 131.67 |
| Random forest | A | 0.262711 | 0.488712 | 0.936554 | 1.0 | 0.9 | 0.859955 | 0.283292 | 86.62 |
| Logistic regression | A | 0.021707 | 0.256832 | 0.846933 | 0.86 | 0.586 | 0.500332 | 0.18803 | 98.82 |
| Isolation forest (unsupervised) | A | 0.003509 | 0.028554 | 0.790363 | 0.01 | 0.018 | 0.035843 | 0.436658 | 3203.41 |
| Dummy (base rate) | A | 0.001364 | 0.009827 | 0.5 | 0.0 | 0.0 | 0.009827 | 1.0 | 26759.15 |
| Histogram gradient boosting (leaky) | B | 1.0 | 0.999995 | 1.0 | 1.0 | 1.0 | 1.0 | 0.999002 | 262.69 |
<!-- results-table:end -->

How to read it:

- The best deployable model's top 100 alerts on the test period are all fraud, and 973 of
  its top 1,000 are. At the validation threshold it raises 131.67 alerts per day, 80% of
  them fraud, and catches 40% of fraud.
- The test fraud rate is 5.265x the training rate, which lifts PR-AUC and precision. ROC-AUC,
  which does not depend on the base rate, moves much less (0.933185 on validation, 0.94213 on
  test). Details in the [model card](models/model_card.md).
- The leaky set B row shows why balance columns are excluded; see the
  [leakage report](reports/leakage_report.md).

Explanations: every scored row gets its top three reasons from SHAP values, written in plain
language, for example "Transaction amount = 10,000,000.00 (raises risk +4.46)".
[`reports/top_flagged_explanations.csv`](reports/top_flagged_explanations.csv) lists the 20
riskiest test transactions with their reasons.

## Dashboard

`make app` opens a Streamlit dashboard that reads only `models/`, `reports/` and
`tests/fixtures/` (the raw data is not needed). Four pages:

- **Overview**: transactions, fraud rate, amount at risk, fraud by type, Benford test.
- **Data quality**: the ETL checks from `reports/data_quality_report.md`.
- **Model performance**: precision-recall curve, a threshold slider that updates precision,
  recall, alerts per day and the confusion matrix, with the base-rate caveat.
- **Score transactions**: upload a PaySim-format CSV (or use the sample file), see the riskiest
  rows with their top three reasons, download the scored CSV.

| Overview | Model performance |
|---|---|
| ![Overview](reports/figures/app_overview.png) | ![Model performance](reports/figures/app_model_performance.png) |
| **Data quality** | **Score transactions** (sample file) |
| ![Data quality](reports/figures/app_data_quality.png) | ![Score transactions](reports/figures/app_score_transactions.png) |

Pages live in `app/views/`, not `app/pages/`: a `pages/` folder next to the entrypoint
switches Streamlit to its legacy multipage mode (decision D7.2 in
[docs/DECISIONS.md](docs/DECISIONS.md)).

## How to run

Requirements: Python 3.11, [uv](https://docs.astral.sh/uv/), Java 17 for PySpark, `make`.
On macOS the Makefile finds Homebrew's `openjdk@17`; elsewhere set `JAVA_HOME` to a Java 17
JDK.

```bash
git clone https://github.com/202303031/Fraud-Detection.git
cd Fraud-Detection
make setup data all   # venv + deps, download (~470 MB), ETL, features, train, evaluate
make test lint        # pytest (with coverage) and ruff
make app              # dashboard on http://localhost:8501
```

Other targets: `make eda` re-runs the EDA notebook. To score your own file:
`.venv/bin/python -m fraud_detection.models.predict my.csv --output my_scored.csv`.

### Docker

The image runs the dashboard only (python:3.11-slim, no Java). It copies `models/` from the
build context, so train first:

```bash
make setup data all
docker build -t fraud-detection .
docker run --rm -p 8501:8501 fraud-detection   # http://localhost:8501
```

Built without trained models, the app still starts and shows which `make` command to run.

## Quality

- Tests cover the Spark quality checks, the Spark and pandas feature pipelines (including a
  test that perturbs future rows and checks that no feature changes, and a Spark-vs-pandas
  parity test), training, evaluation, prediction, the dashboard (Streamlit `AppTest`) and
  this README's tables.
- Tests use a 2,004-row fixture CSV and small synthetic projects, never the real data, so
  [CI](.github/workflows/ci.yml) runs them on every push without Kaggle.
- `make test` reports line coverage (pytest-cov); `make lint` runs `ruff check` and
  `ruff format --check`.

## Limitations

- **Synthetic data.** PaySim imitates real mobile-money logs; patterns may not carry over to
  real transactions.
- **One time split.** Results come from one train/validation/test cut, and the test period
  has a much higher fraud rate than training, so the exact numbers are period-specific.
- **History at scoring time.** Account-history features in an uploaded CSV only see earlier
  rows of that same file, not the full training history.
- **Redundant inputs.** Two destination-history features are identical on this data; they
  are kept as model inputs and merged into one reason in explanations.
- **No monitoring.** There is no drift detection or retraining schedule.

## Future work

Possible extensions (Phase 9 in [PROJECT_SPEC.md](PROJECT_SPEC.md), each optional):

- FastAPI `/predict` endpoint (JSON in, risk score and reasons out) with Docker Compose.
- MLflow tracking for the training runs.
- LightGBM / XGBoost comparison.
- Power BI report on an exported scored-transactions file.
- Drift monitoring (for example Evidently), first week against last week.
- Rule engine versus ML: compare against `isFlaggedFraud` as a baseline.

## Repository layout

```
src/fraud_detection/   data/ (download), etl/ (Spark ETL + checks), features/, models/, dashboard/
app/                   Streamlit entrypoint and app/views/ pages
notebooks/01_eda.ipynb EDA, calls src/fraud_detection/eda.py
reports/               metrics.json, quality and leakage reports, figures
tests/                 pytest suite and fixtures/sample_transactions.csv
docs/                  PROGRESS.md (status), DECISIONS.md (design choices)
```

See [PROJECT_SPEC.md](PROJECT_SPEC.md) for the full specification.

## Project Status

| Phase | Name | Status |
|---|---|---|
| 0 | Setup and context system | ✅ |
| 1 | Data acquisition | ✅ |
| 2 | PySpark ETL and validation | ✅ |
| 3 | EDA | ✅ |
| 4 | Feature engineering | ✅ |
| 5 | Modelling | ✅ |
| 6 | Evaluation and explainability | ✅ |
| 7 | Streamlit dashboard | ✅ |
| 8 | Quality, packaging, README | ✅ |
