"""Explanations: SHAP values add up to the model output; twin features share one reason."""

import numpy as np
import pandas as pd
import pytest
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from fraud_detection.models import explain

FEATURES = ["log_amount", "dest_txn_count_before", "dest_unique_senders_before", "hour_of_day"]


@pytest.fixture(scope="module")
def data() -> tuple[pd.DataFrame, np.ndarray]:
    rng = np.random.default_rng(42)
    X = pd.DataFrame(rng.normal(size=(400, len(FEATURES))), columns=FEATURES)
    X["dest_unique_senders_before"] = X["dest_txn_count_before"]  # twins, as in PaySim
    y = (X["log_amount"] + 0.5 * X["dest_txn_count_before"] > 0.8).astype(int).to_numpy()
    return X, y


@pytest.mark.parametrize(
    "steps",
    [
        [("model", HistGradientBoostingClassifier(max_iter=20, random_state=42))],
        [("scale", StandardScaler()), ("model", LogisticRegression(random_state=42))],
    ],
)
def test_shap_values_add_up_to_log_odds(data: tuple, steps: list) -> None:
    X, y = data
    pipe = Pipeline(steps).fit(X, y)
    explainer = explain.make_explainer(pipe)
    values = explain.shap_values(explainer, X)
    base = float(np.asarray(explainer.expected_value).ravel()[-1])
    np.testing.assert_allclose(base + values.sum(axis=1), pipe.decision_function(X), atol=1e-6)


def test_dummy_is_not_explainable(data: tuple) -> None:
    X, y = data
    pipe = Pipeline([("model", DummyClassifier())]).fit(X, y)
    with pytest.raises(explain.UnsupportedModelError):
        explain.make_explainer(pipe)


def test_twins_are_merged_into_one_reason() -> None:
    values = np.array([[0.1, 0.5, 0.4, -0.2]])
    rows = pd.DataFrame([[10.0, 3, 3, 2]], columns=FEATURES)
    reasons = explain.top_reasons(values, rows, FEATURES, k=3)[0]
    assert reasons[0] == "Recipient's earlier transactions = 3 (raises risk +0.90)"
    assert reasons[1].startswith("Transaction amount")  # no amount column -> log value shown
    assert reasons[2] == "Hour of day = 2 (lowers risk -0.20)"
    assert len(explain.grouped_contributions(values, FEATURES).columns) == 3
