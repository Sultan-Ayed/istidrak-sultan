"""HTTP routes. Validation lives in schemas, scoring in predictor, the rule in decision."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, status

from app.config import Settings
from app.decision import decide_priority
from app.model_loader import LoadedModel
from app.predictor import predict_score
from app.schemas import HealthResponse, PredictRequest, PredictResponse, ReadyResponse

router = APIRouter()

MODEL_NOT_READY = "Model is not loaded; the service cannot score requests."


def _get_model(request: Request) -> LoadedModel | None:
    model: LoadedModel | None = request.app.state.model
    return model


@router.get("/health")
def health() -> HealthResponse:
    """The API process is up. Does not depend on the model."""
    return HealthResponse(status="ok")


@router.get("/ready", responses={503: {"description": "Model not loaded"}})
def ready(request: Request) -> ReadyResponse:
    model = _get_model(request)
    if model is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail=MODEL_NOT_READY)
    return ReadyResponse(status="ready", model_version=model.version)


@router.post(
    "/v1/predict",
    responses={503: {"description": "Model not loaded; no default classification"}},
)
def predict(payload: PredictRequest, request: Request) -> PredictResponse:
    model = _get_model(request)
    if model is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail=MODEL_NOT_READY)
    settings: Settings = request.app.state.settings
    score = predict_score(model, payload.model_dump())
    priority = decide_priority(score, settings.priority_threshold)
    return PredictResponse(
        priority=priority,
        score=score,
        model_version=model.version,
        threshold_used=settings.priority_threshold,
    )
