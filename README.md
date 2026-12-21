# Fraud-Detection

Transaction fraud detection for audit analytics. The system ingests the PaySim dataset
(6.3M synthetic mobile-money transactions), validates data quality with PySpark, scores every
transaction for fraud risk, and surfaces the riskiest ones with an explanation for each flag.

See [PROJECT_SPEC.md](PROJECT_SPEC.md) for the full specification.

## Results (test split, from `reports/metrics.json`)

Model: histogram gradient boosting on deployable features (no balance columns). Test split:
408,077 TRANSFER/CASH_OUT transactions, 0.9827% fraud. Threshold chosen on validation.

| Metric | Value |
|---|---:|
| PR-AUC (average precision) | 0.5834 |
| ROC-AUC | 0.9421 |
| Precision@100 / @500 / @1000 | 1.000 / 0.998 / 0.973 |
| Precision / recall at the validation threshold | 0.7998 / 0.4005 |
| Alerts per day at that threshold | 131.67 |
| Same model with leaky balance columns (PR-AUC) | 0.999995 |

The test fraud rate is about 5x the training rate, which raises PR-AUC and precision; see
[models/model_card.md](models/model_card.md) and [the leakage report](reports/leakage_report.md).
Data is synthetic (PaySim).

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
| 7 | Streamlit dashboard | ⬜ |
| 8 | Quality, packaging, README | ⬜ |
