"""Shared fixtures: build the app with controlled settings, with or without a model."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

MODEL_PATH = Path("models/istidrak_model.joblib")
MISSING_MODEL_PATH = Path("models/does_not_exist.joblib")

VALID_REQUEST = {
    "delay_hours": 109.6,
    "failed_delivery_attempts": 3,
    "alternative_available": True,
}


@pytest.fixture
def make_client() -> Iterator[Callable[[float, Path], TestClient]]:
    """Factory: start the app with a given threshold and model path; closes clients after."""
    clients: list[TestClient] = []

    def _make(threshold: float = 0.70, model_path: Path = MODEL_PATH) -> TestClient:
        client = TestClient(create_app(Settings(threshold, model_path)))
        client.__enter__()  # runs the lifespan (loads settings and model)
        clients.append(client)
        return client

    yield _make
    for client in clients:
        client.__exit__(None, None, None)


@pytest.fixture
def client(make_client: Callable[..., TestClient]) -> TestClient:
    return make_client(0.70, MODEL_PATH)


@pytest.fixture
def client_without_model(make_client: Callable[..., TestClient]) -> TestClient:
    return make_client(0.70, MISSING_MODEL_PATH)
