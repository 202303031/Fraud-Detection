"""Generate tests/fixtures/sample_transactions.csv: ~2,000 made-up but valid PaySim-style rows.

The file is committed; re-run this script only to change it:
    python tests/fixtures/generate_sample_transactions.py

It deliberately contains, like the real data: fraud only in TRANSFER and CASH_OUT, merchant
destinations with zero balances, origin balance mismatches, zero-balance origins, a few exact
duplicate rows, and repeated destination accounts (for history features). It contains no
hard failures (nulls, negative amounts, unknown types, out-of-range steps).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_ROWS = 2_000
N_DUPLICATES = 4
OUT = Path(__file__).with_name("sample_transactions.csv")

TYPES = ["CASH_IN", "CASH_OUT", "DEBIT", "PAYMENT", "TRANSFER"]
TYPE_P = [0.22, 0.35, 0.01, 0.34, 0.08]


def _account(rng: np.random.Generator, prefix: str) -> str:
    return f"{prefix}{rng.integers(10**8, 10**10)}"


def generate(seed: int = SEED, n_rows: int = N_ROWS) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dest_pool = [_account(rng, "C") for _ in range(250)]
    merchant_pool = [_account(rng, "M") for _ in range(400)]
    origin_pool = [_account(rng, "C") for _ in range(int(n_rows * 0.9))]

    rows = []
    steps = np.sort(rng.integers(1, 745, size=n_rows))
    for step in steps:
        tx_type = str(rng.choice(TYPES, p=TYPE_P))
        is_fraud = int(tx_type in ("TRANSFER", "CASH_OUT") and rng.random() < 0.03)
        amount = round(float(rng.lognormal(mean=10.5 if is_fraud else 9.5, sigma=1.2)), 2)
        if rng.random() < 0.05:  # some round amounts
            amount = float(round(amount, -3) or 1000.0)

        old_org = round(float(rng.lognormal(10, 1.5)), 2)
        if is_fraud:
            old_org = amount  # fraud typically empties the origin account
        if tx_type == "CASH_IN":
            new_org = round(old_org + amount, 2)
        else:
            new_org = round(max(old_org - amount, 0.0), 2)
        if rng.random() < 0.08:  # zero-balance origin anomaly
            old_org, new_org = 0.0, 0.0

        if tx_type == "PAYMENT":
            name_dest = str(rng.choice(merchant_pool))
            old_dest = new_dest = 0.0
        else:
            name_dest = str(rng.choice(dest_pool))
            old_dest = round(float(rng.lognormal(11, 1.5)), 2)
            new_dest = round(old_dest + amount, 2)
            if is_fraud and rng.random() < 0.5:
                old_dest = new_dest = 0.0

        flagged = int(is_fraud and tx_type == "TRANSFER" and amount > 200_000)
        rows.append(
            {
                "step": int(step),
                "type": tx_type,
                "amount": amount,
                "nameOrig": str(rng.choice(origin_pool)),
                "oldbalanceOrg": old_org,
                "newbalanceOrig": new_org,
                "nameDest": name_dest,
                "oldbalanceDest": old_dest,
                "newbalanceDest": new_dest,
                "isFraud": is_fraud,
                "isFlaggedFraud": flagged,
            }
        )

    df = pd.DataFrame(rows)
    dup_idx = rng.choice(len(df), size=N_DUPLICATES, replace=False)
    df = pd.concat([df, df.iloc[dup_idx]], ignore_index=True)
    return df.sort_values("step", kind="stable").reset_index(drop=True)


if __name__ == "__main__":
    data = generate()
    data.to_csv(OUT, index=False)
    print(f"Wrote {len(data)} rows ({int(data['isFraud'].sum())} fraud) to {OUT}")
