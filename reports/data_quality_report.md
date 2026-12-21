# Data quality report

- Generated: 2026-12-21 15:22 UTC by `make etl`
- Source: `data/raw/paysim.csv`
- Output: `data/processed/clean.parquet` (partitioned by `type`)
- Rows in: 6,362,620 | rows out: 6,362,620 | rows dropped: 0

## Checks

| Check | Description | Rows affected | % of rows | Action taken |
|---|---|---:|---:|---|
| `null_key_columns` | Null (or unparseable) value in a key column | 0 | 0.0000 | dropped |
| `negative_amount` | amount < 0 | 0 | 0.0000 | dropped |
| `unknown_type` | type not one of the 5 known values | 0 | 0.0000 | reported only |
| `step_out_of_range` | step outside 1..max_step | 0 | 0.0000 | reported only |
| `null_balance` | Null (or unparseable) balance value | 0 | 0.0000 | reported only |
| `balance_mismatch_orig` | oldbalanceOrg - amount != newbalanceOrig (beyond tolerance) | 5,077,691 | 79.8050 | reported only |
| `zero_balance_orig` | amount > 0 but both origin balances are 0 | 2,088,969 | 32.8319 | reported only |
| `merchant_dest_no_balance` | Merchant destination (nameDest starts with M) with both balances 0 | 2,151,495 | 33.8146 | reported only |
| `merchant_dest_with_balance` | Merchant destination with a non-zero balance (expected 0) | 0 | 0.0000 | reported only |
| `duplicate_rows` | Exact duplicate rows | 0 | 0.0000 | reported only |

Schema checks (required columns present, explicit types) passed; the ETL stops with an
error otherwise.

## Label sanity: fraud by transaction type

| Type | Rows | Fraud rows | Fraud % | isFlaggedFraud rows |
|---|---:|---:|---:|---:|
| CASH_IN | 1,399,284 | 0 | 0.0000 | 0 |
| CASH_OUT | 2,237,500 | 4,116 | 0.1840 | 0 |
| DEBIT | 41,432 | 0 | 0.0000 | 0 |
| PAYMENT | 2,151,495 | 0 | 0.0000 | 0 |
| TRANSFER | 532,909 | 4,097 | 0.7688 | 16 |

Fraud occurs in: CASH_OUT, TRANSFER.
