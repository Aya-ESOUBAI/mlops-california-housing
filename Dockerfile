FROM python:3.12-slim

ARG GIT_COMMIT=unknown
ARG MODEL_VERSION=unknown
LABEL org.opencontainers.image.source="mlops-california-housing"
LABEL org.opencontainers.image.revision="${GIT_COMMIT}"
LABEL org.opencontainers.image.model.version="${MODEL_VERSION}"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MLFLOW_TRACKING_URI=sqlite:////app/mlflow.db \
    MLFLOW_MODEL_NAME=california-housing \
    MLFLOW_MODEL_ALIAS=production

WORKDIR /app
RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser

COPY requirements.txt .
RUN pip install --no-cache-dir --default-timeout=300 --retries 10 -r requirements.txt

COPY --chown=appuser:appgroup src ./src
COPY --chown=appuser:appgroup scripts ./scripts
COPY --chown=appuser:appgroup configs ./configs
COPY --chown=appuser:appgroup reports ./reports
COPY --chown=appuser:appgroup mlflow.db ./mlflow.db
COPY --chown=appuser:appgroup mlartifacts ./mlartifacts
COPY --chown=appuser:appgroup mlruns ./mlruns

USER appuser
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; raise SystemExit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).status == 200 else 1)"

CMD ["python", "-m", "uvicorn", "src.serving.app:app", "--host", "0.0.0.0", "--port", "8000"]
