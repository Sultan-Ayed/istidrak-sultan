"""Unit tests: the decision rule alone, with scores we control (no model, no API)."""

from __future__ import annotations

import pytest

from app.decision import decide_priority


@pytest.mark.parametrize(
    ("score", "threshold", "expected"),
    [
        (0.60, 0.70, "normal"),  # acceptance case: regular shift
        (0.60, 0.50, "high"),  # acceptance case: same score, early-intervention shift
        (0.70, 0.70, "high"),  # acceptance case: score equals threshold
        (0.6999, 0.70, "normal"),  # just below the threshold
        (0.0, 0.0, "high"),  # edges of the allowed range
        (1.0, 1.0, "high"),
    ],
)
def test_decide_priority(score: float, threshold: float, expected: str) -> None:
    assert decide_priority(score, threshold) == expected


@pytest.mark.parametrize(("score", "threshold"), [(-0.1, 0.7), (1.1, 0.7), (0.5, 1.2)])
def test_decide_priority_rejects_out_of_range_values(score: float, threshold: float) -> None:
    with pytest.raises(ValueError):
        decide_priority(score, threshold)
