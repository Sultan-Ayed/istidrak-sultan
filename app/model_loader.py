"""Load the trained model bundle saved by scripts/train_model.py."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib

REQUIRED_KEYS = {"model", "model_version", "features", "high_class"}


class ModelLoadError(RuntimeError):
    """Raised when the model file is missing or not a valid Istidrak bundle."""


@dataclass(frozen=True)
class LoadedModel:
    estimator: Any
    version: str
    features: list[str]
    high_index: int


def load_model(path: Path) -> LoadedModel:
    if not path.is_file():
        raise ModelLoadError(f"model file not found: {path}")
    try:
        bundle = joblib.load(path)
    except Exception as exc:  # corrupted or incompatible file
        raise ModelLoadError(f"could not load model from {path}: {exc}") from exc
    if not isinstance(bundle, dict) or not REQUIRED_KEYS <= bundle.keys():
        raise ModelLoadError(f"{path} is not a valid Istidrak model bundle")

    estimator = bundle["model"]
    classes = list(estimator.classes_)
    if bundle["high_class"] not in classes:
        raise ModelLoadError(f"high class {bundle['high_class']!r} not in {classes}")
    return LoadedModel(
        estimator=estimator,
        version=str(bundle["model_version"]),
        features=list(bundle["features"]),
        high_index=classes.index(bundle["high_class"]),
    )
