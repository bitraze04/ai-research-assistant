FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

# Put the default search models in the image, so a new container works at once
# and offline. Keep the names in sync with app/core/Config.py.
RUN python -c "from fastembed import TextEmbedding; from fastembed.rerank.cross_encoder import TextCrossEncoder; \
d = '/app/.cache/models'; \
TextEmbedding('BAAI/bge-small-en-v1.5', cache_dir=d); \
TextCrossEncoder('Xenova/ms-marco-MiniLM-L-6-v2', cache_dir=d)"

COPY alembic.ini .
COPY migrations ./migrations
COPY app ./app

# Writable folders for uploads (mount a volume here) and models. The fixed user
# ID lets Kubernetes give this user access to the volume (fsGroup in k8s/).
RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /app/storage \
    && chown -R appuser /app/storage /app/.cache
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
