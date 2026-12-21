import numpy as np
import pandas as pd
import pytest

from fraud_detection import eda


@pytest.mark.parametrize(
    ("value", "digit"),
    [
        (1.0, 1),
        (9.99, 9),
        (10.0, 1),
        (1000.0, 1),
        (999.99, 9),
        (0.05, 5),
        (123456.78, 1),
        (10_000_000.0, 1),
        (0.3, 3),
        (99_999_999.99, 9),
    ],
)
def test_first_digit(value: float, digit: int) -> None:
    assert eda.first_digit(np.array([value]))[0] == digit


def test_first_digit_drops_zero_and_negative() -> None:
    assert list(eda.first_digit(np.array([0.0, -5.0, 7.0]))) == [7]


def test_benford_expected_sums_to_one() -> None:
    expected = eda.benford_expected()
    assert expected.sum() == pytest.approx(1.0)
    assert expected[1] == pytest.approx(0.30103, abs=1e-5)


def test_benford_test_on_benford_data_conforms() -> None:
    # 10**U with U uniform follows Benford's Law exactly.
    rng = np.random.default_rng(42)
    values = 10 ** rng.uniform(0, 6, size=200_000)
    result = eda.benford_test(values)
    assert result["conformity"] == "close conformity"
    assert result["observed"].sum() == pytest.approx(1.0)


def test_benford_test_on_uniform_digits_does_not_conform() -> None:
    values = np.repeat(np.arange(1, 10), 1_000).astype(float)
    assert eda.benford_test(values)["conformity"] == "nonconformity"


def test_fraud_by_type_on_fixture(fixture_pdf: pd.DataFrame) -> None:
    df = fixture_pdf.rename(columns={"isFraud": "is_fraud"})
    t = eda.fraud_by_type(df)
    assert t["fraud_rows"].sum() == df["is_fraud"].sum()
    assert t["share_of_fraud_pct"].sum() == pytest.approx(100.0)


def test_amount_totals_on_fixture(fixture_pdf: pd.DataFrame) -> None:
    df = fixture_pdf.rename(columns={"isFraud": "is_fraud"})
    got = eda.amount_totals(df)
    assert got["total"] == pytest.approx(df["amount"].sum())
    assert got["fraud_total"] == pytest.approx(df.loc[df["is_fraud"] == 1, "amount"].sum())
    assert 0 < got["fraud_share_pct"] < 100
    assert eda.amount_totals(df.iloc[:0])["fraud_share_pct"] == 0.0
