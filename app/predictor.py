"""Turn validated input values into a high-priority score using the loaded model."""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np

from app.model_loader import LoadedModel


def predict_score(model: LoadedModel, values: Mapping[str, float | int | bool]) -> float:
    """Return the probability of the "high" class, between 0 and 1."""
    row = np.array([[float(values[name]) for name in model.features]], dtype=float)
    probabilities = model.estimator.predict_proba(row)
    return float(probabilities[0][model.high_index])
