FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
# Optional: build with --build-arg WITH_SBERT=1 to install sentence-transformers (large; downloads model on first use)
ARG WITH_SBERT=0
COPY requirements-ml.txt .
RUN if [ "$WITH_SBERT" = "1" ]; then pip install -r requirements-ml.txt; fi
COPY . .
RUN useradd -m app && mkdir -p /app/uploads && chown -R app /app
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:8000/health')"
# Run migrations, seed reference data (idempotent), then serve.
CMD ["sh", "-c", "alembic upgrade head && python -m app.scripts.seed && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
