"""Runtime settings, read from environment variables and validated at startup."""

from __future__ import annotations

import math
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

DEFAULT_PRIORITY_THRESHOLD = 0.70
DEFAULT_MODEL_PATH = "models/istidrak_model.joblib"


class ConfigError(ValueError):
    """Raised when a setting is present but invalid. Never silently replaced by a default."""


@dataclass(frozen=True)
class Settings:
    priority_threshold: float
    model_path: Path


def parse_threshold(raw: str | None) -> float:
    """Return the threshold; use the default only when the variable is not set at all."""
    if raw is None:
        return DEFAULT_PRIORITY_THRESHOLD
    try:
        value = float(raw)
    except ValueError:
        raise ConfigError(
            f"PRIORITY_THRESHOLD must be a number between 0 and 1, got {raw!r}"
        ) from None
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ConfigError(f"PRIORITY_THRESHOLD must be between 0 and 1, got {raw!r}")
    return value


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    source = os.environ if env is None else env
    return Settings(
        priority_threshold=parse_threshold(source.get("PRIORITY_THRESHOLD")),
        model_path=Path(source.get("MODEL_PATH", DEFAULT_MODEL_PATH)),
    )
