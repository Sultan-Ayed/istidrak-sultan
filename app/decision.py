"""Priority decision rule. Knows nothing about FastAPI or the model."""

from __future__ import annotations

from typing import Literal

Priority = Literal["normal", "high"]


def decide_priority(score: float, threshold: float) -> Priority:
    """Return "high" when score >= threshold, otherwise "normal"."""
    if not 0.0 <= score <= 1.0:
        raise ValueError(f"score must be between 0 and 1, got {score}")
    if not 0.0 <= threshold <= 1.0:
        raise ValueError(f"threshold must be between 0 and 1, got {threshold}")
    return "high" if score >= threshold else "normal"
