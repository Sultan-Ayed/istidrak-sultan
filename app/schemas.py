"""Request and response contracts for the Istidrak API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PredictRequest(BaseModel):
    """A delivery-exception report at triage time. priority_label is never accepted here."""

    model_config = ConfigDict(extra="forbid", strict=True)

    delay_hours: float = Field(ge=0, le=168, allow_inf_nan=False, examples=[96.5])
    failed_delivery_attempts: int = Field(ge=0, le=10, examples=[2])
    alternative_available: bool = Field(examples=[False])


class PredictResponse(BaseModel):
    priority: Literal["normal", "high"]
    score: float = Field(ge=0, le=1, description="High-priority score from the model")
    model_version: str
    threshold_used: float = Field(ge=0, le=1, description="Threshold actually applied")


class HealthResponse(BaseModel):
    status: Literal["ok"]


class ReadyResponse(BaseModel):
    status: Literal["ready"]
    model_version: str
