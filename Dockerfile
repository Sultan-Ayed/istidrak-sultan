# Istidrak service image: FastAPI app + the trained model. No training happens here.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MODEL_PATH=/app/models/istidrak_model.joblib

WORKDIR /app

# 1) Dependencies first, so this layer is cached when only the code changes
COPY requirements.txt .
RUN pip install -r requirements.txt

# 2) Application code and the trained model (documented runtime path)
COPY app/ ./app/
COPY models/istidrak_model.joblib ./models/istidrak_model.joblib

# 3) Run as a non-root user
RUN useradd --create-home --uid 10001 istidrak
USER istidrak

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
