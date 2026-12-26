FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl git \
    tesseract-ocr libtesseract-dev \
    poppler-utils \
    libmagic1 \
    && rm -rf /var/lib/apt/lists/*

# Supports build context at repo root (Railway) or backend/ (local compose)
COPY backend/requirements-docker.txt /tmp/req.txt
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -r /tmp/req.txt

COPY backend/app ./app
COPY backend/tests ./tests
COPY backend/alembic.ini ./alembic.ini
COPY backend/alembic ./alembic

RUN mkdir -p /app/data/uploads

ENV PYTHONPATH=/app
EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
