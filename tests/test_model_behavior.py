"""Behaviour tests: the REAL trained model on fixed inputs gives specific, repeatable results."""

from __future__ import annotations

from typing import Any

import pytest

from app.model_loader import LoadedModel, load_model
from app.predictor import predict_score
from tests.conftest import MODEL_PATH, VALID_REQUEST

LOW_RISK = {"delay_hours": 2.0, "failed_delivery_attempts": 0, "alternative_available": True}
HIGH_RISK = {"delay_hours": 150.0, "failed_delivery_attempts": 4, "alternative_available": False}


@pytest.fixture(scope="module")
def model() -> LoadedModel:
    return load_model(MODEL_PATH)


def test_model_metadata(model: LoadedModel) -> None:
    assert model.version == "istidrak-lr-1.0.0"
    assert model.features == ["delay_hours", "failed_delivery_attempts", "alternative_available"]


def test_low_risk_case_scores_low(model: LoadedModel) -> None:
    assert predict_score(model, LOW_RISK) < 0.05


def test_high_risk_case_scores_high(model: LoadedModel) -> None:
    assert predict_score(model, HIGH_RISK) > 0.95


def test_reference_case_has_a_fixed_score_between_the_two_thresholds(model: LoadedModel) -> None:
    score = predict_score(model, VALID_REQUEST)
    assert score == pytest.approx(0.6411, abs=1e-3)
    assert 0.50 <= score < 0.70


def test_prediction_is_deterministic(model: LoadedModel) -> None:
    assert predict_score(model, VALID_REQUEST) == predict_score(model, VALID_REQUEST)


def test_more_failed_attempts_raise_the_score(model: LoadedModel) -> None:
    scores = [
        predict_score(model, {**VALID_REQUEST, "failed_delivery_attempts": n}) for n in range(11)
    ]
    assert scores == sorted(scores)


def test_alternative_option_lowers_the_score(model: LoadedModel) -> None:
    with_alt = predict_score(model, {**VALID_REQUEST, "alternative_available": True})
    without_alt = predict_score(model, {**VALID_REQUEST, "alternative_available": False})
    assert with_alt < without_alt


@pytest.mark.parametrize(("threshold", "expected"), [(0.70, "normal"), (0.50, "high")])
def test_real_model_through_api_changes_priority_with_threshold(
    make_client: Any, threshold: float, expected: str
) -> None:
    body = make_client(threshold).post("/v1/predict", json=VALID_REQUEST).json()
    assert body["priority"] == expected
    assert body["threshold_used"] == threshold
    assert body["score"] == pytest.approx(0.6411, abs=1e-3)
