# FlashCash: one container serving the React build and the FastAPI backend on $PORT.
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONIOENCODING=utf-8 PORT=8080 FRONTEND_DIST=/app/frontend_dist HF_HOME=/app/backend/cache/hf
WORKDIR /app/backend
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt .
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=web /web/dist /app/frontend_dist
EXPOSE 8080
CMD exec python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT}
