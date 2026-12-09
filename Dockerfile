# FlashCash: one container serving the React build and the FastAPI backend on $PORT.

# ---- 1. Build the React app -------------------------------------------------
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- 2. Python runtime --------------------------------------------------------
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONIOENCODING=utf-8 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8080 \
    FRONTEND_DIST=/app/frontend_dist \
    HF_HOME=/app/backend/cache/hf
WORKDIR /app/backend

# libgomp1 is the OpenMP runtime LightGBM needs.
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home --uid 10001 flashcash

COPY backend/requirements.txt .
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install -r requirements.txt

COPY --chown=flashcash:flashcash backend/ ./
COPY --from=web /web/dist /app/frontend_dist
RUN mkdir -p cache models snapshot && chown -R flashcash:flashcash /app/backend

# Run as an unprivileged user. API keys arrive at run time (--env-file), never in the image.
USER flashcash
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/api/health' % os.environ.get('PORT', '8080'), timeout=4)" || exit 1

CMD ["sh", "-c", "exec python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers"]
