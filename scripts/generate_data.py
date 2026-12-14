"""Generate the synthetic Istidrak dataset (no real people or shipments).

Usage:
    python scripts/generate_data.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_ROWS = 1000
OUTPUT_PATH = Path("data/istidrak_reports.csv")

MAX_DELAY_HOURS = 168.0
MAX_FAILED_ATTEMPTS = 10
ATTEMPT_PROBS = [0.25, 0.22, 0.17, 0.12, 0.08, 0.06, 0.04, 0.03, 0.015, 0.01, 0.005]
ALTERNATIVE_PROB = 0.40

# Labelling rule (documented in docs/data_card.md)
DELAY_WEIGHT = 1 / 24  # one point per full day of delay
ATTEMPT_WEIGHT = 1.5  # each failed attempt adds 1.5 points
ALTERNATIVE_WEIGHT = -2.0  # an alternative option lowers urgency
URGENCY_CUTOFF = 6.0  # points >= cutoff -> "high"
LABEL_NOISE = 0.05  # 5% of labels flipped: simulates reviewer disagreement

COLUMNS = ["delay_hours", "failed_delivery_attempts", "alternative_available", "priority_label"]


def urgency_points(delay_hours: np.ndarray, attempts: np.ndarray, alt: np.ndarray) -> np.ndarray:
    return DELAY_WEIGHT * delay_hours + ATTEMPT_WEIGHT * attempts + ALTERNATIVE_WEIGHT * alt


def generate(seed: int = SEED, n_rows: int = N_ROWS) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    delay = np.round(rng.uniform(0.0, MAX_DELAY_HOURS, n_rows), 1)
    attempts = rng.choice(np.arange(MAX_FAILED_ATTEMPTS + 1), size=n_rows, p=ATTEMPT_PROBS)
    alt = rng.random(n_rows) < ALTERNATIVE_PROB

    is_high = urgency_points(delay, attempts, alt) >= URGENCY_CUTOFF
    flip = rng.random(n_rows) < LABEL_NOISE
    is_high = np.where(flip, ~is_high, is_high)

    return pd.DataFrame(
        {
            "delay_hours": delay,
            "failed_delivery_attempts": attempts.astype(int),
            "alternative_available": alt,
            "priority_label": np.where(is_high, "high", "normal"),
        }
    )


def validate_dataset(df: pd.DataFrame) -> list[str]:
    """Return a list of problems; an empty list means the data is valid."""
    problems: list[str] = []
    if list(df.columns) != COLUMNS:
        return [f"columns must be {COLUMNS}, got {list(df.columns)}"]
    if df.isna().any().any():
        problems.append("missing values found")
    delay = pd.to_numeric(df["delay_hours"], errors="coerce")
    if delay.isna().any() or not delay.between(0, MAX_DELAY_HOURS).all():
        problems.append("delay_hours must be a number from 0 to 168")
    attempts = pd.to_numeric(df["failed_delivery_attempts"], errors="coerce")
    if (
        attempts.isna().any()
        or (attempts % 1 != 0).any()
        or not attempts.between(0, MAX_FAILED_ATTEMPTS).all()
    ):
        problems.append("failed_delivery_attempts must be an integer from 0 to 10")
    if not df["alternative_available"].isin([True, False]).all():
        problems.append("alternative_available must be true or false")
    if not df["priority_label"].isin(["normal", "high"]).all():
        problems.append("priority_label must be 'normal' or 'high'")
    return problems


def main() -> None:
    df = generate()
    problems = validate_dataset(df)
    if problems:
        raise SystemExit("Invalid dataset: " + "; ".join(problems))
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    out = df.copy()
    out["alternative_available"] = out["alternative_available"].map({True: "true", False: "false"})
    out.to_csv(OUTPUT_PATH, index=False)
    print(f"Saved {len(df)} rows to {OUTPUT_PATH} (seed={SEED})")
    print(df["priority_label"].value_counts().to_string())


if __name__ == "__main__":
    main()
