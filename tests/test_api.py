"""Integration tests: FastAPI routes, status codes and the response contract."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.conftest import VALID_REQUEST

EXPECTED_FIELDS = {"priority", "score", "model_version", "threshold_used"}


def with_change(**changes: Any) -> dict[str, Any]:
    return {**VALID_REQUEST, **changes}


# ---------- 200: valid request with a ready model ----------


def test_valid_request_returns_agreed_structure(client: TestClient) -> None:
    response = client.post("/v1/predict", json=VALID_REQUEST)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == EXPECTED_FIELDS
    assert body["priority"] in {"normal", "high"}
    assert 0.0 <= body["score"] <= 1.0
    assert body["model_version"] == "istidrak-lr-1.0.0"
    assert body["threshold_used"] == 0.70


def test_threshold_used_reports_the_configured_threshold(make_client: Any) -> None:
    response = make_client(0.50).post("/v1/predict", json=VALID_REQUEST)
    assert response.status_code == 200
    assert response.json()["threshold_used"] == 0.50


def test_health_and_ready_with_model(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
    ready = client.get("/ready")
    assert ready.status_code == 200
    assert ready.json() == {"status": "ready", "model_version": "istidrak-lr-1.0.0"}


# ---------- 422: invalid input ----------


def test_negative_delay_is_rejected(client: TestClient) -> None:
    assert client.post("/v1/predict", json=with_change(delay_hours=-1)).status_code == 422


def test_delay_above_168_is_rejected(client: TestClient) -> None:
    assert client.post("/v1/predict", json=with_change(delay_hours=168.1)).status_code == 422


def test_fractional_attempts_are_rejected(client: TestClient) -> None:
    response = client.post("/v1/predict", json=with_change(failed_delivery_attempts=2.5))
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "failed_delivery_attempts"]


@pytest.mark.parametrize("attempts", [-1, 11])
def test_attempts_out_of_range_are_rejected(client: TestClient, attempts: int) -> None:
    payload = with_change(failed_delivery_attempts=attempts)
    assert client.post("/v1/predict", json=payload).status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        with_change(delay_hours="10"),  # number sent as text
        with_change(alternative_available="yes"),  # not a boolean
        with_change(priority_label="high"),  # training label must never be sent
        {"delay_hours": 10, "failed_delivery_attempts": 1},  # missing field
        {},  # empty body
    ],
    ids=["delay-as-text", "alt-not-bool", "priority-label-sent", "missing-field", "empty"],
)
def test_invalid_inputs_return_422(client: TestClient, payload: dict[str, Any]) -> None:
    assert client.post("/v1/predict", json=payload).status_code == 422


def test_boundary_values_are_accepted(client: TestClient) -> None:
    for payload in (
        with_change(delay_hours=0, failed_delivery_attempts=0),
        with_change(delay_hours=168, failed_delivery_attempts=10),
    ):
        assert client.post("/v1/predict", json=payload).status_code == 200


# ---------- model missing ----------


def test_health_is_200_even_without_model(client_without_model: TestClient) -> None:
    response = client_without_model.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_is_503_without_model(client_without_model: TestClient) -> None:
    assert client_without_model.get("/ready").status_code == 503


def test_predict_is_503_without_model_and_returns_no_priority(
    client_without_model: TestClient,
) -> None:
    response = client_without_model.post("/v1/predict", json=VALID_REQUEST)
    assert response.status_code == 503
    assert "priority" not in response.json()
