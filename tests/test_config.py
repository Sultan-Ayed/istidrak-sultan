"""Unit tests: PRIORITY_THRESHOLD is read, validated, and never silently replaced."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.config import DEFAULT_PRIORITY_THRESHOLD, ConfigError, load_settings
from app.main import create_app


def test_default_threshold_is_070_when_not_set() -> None:
    assert load_settings({}).priority_threshold == DEFAULT_PRIORITY_THRESHOLD == 0.70


@pytest.mark.parametrize(
    ("raw", "expected"), [("0.70", 0.70), ("0.50", 0.50), ("0", 0.0), ("1", 1.0)]
)
def test_valid_threshold_is_used(raw: str, expected: float) -> None:
    assert load_settings({"PRIORITY_THRESHOLD": raw}).priority_threshold == expected


def test_threshold_1_20_is_a_clear_configuration_error() -> None:
    expected = r"PRIORITY_THRESHOLD must be between 0 and 1, got '1\.20'"
    with pytest.raises(ConfigError, match=expected):
        load_settings({"PRIORITY_THRESHOLD": "1.20"})


@pytest.mark.parametrize("raw", ["abc", "", "-0.1", "-1", "nan", "inf", "0,5"])
def test_non_numeric_negative_and_invalid_thresholds_are_rejected(raw: str) -> None:
    with pytest.raises(ConfigError, match="PRIORITY_THRESHOLD"):
        load_settings({"PRIORITY_THRESHOLD": raw})


def test_app_refuses_to_start_with_invalid_threshold(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PRIORITY_THRESHOLD", "1.20")
    with pytest.raises(ConfigError), TestClient(create_app()):
        pass
