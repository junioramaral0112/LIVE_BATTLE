# Live Battle — Backend (FastAPI + WebSocket + TikTokLive + SQLite)
# Imagem para RAILWAY (processo persistente — NUNCA serverless).
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    # Caminhos dentro do container (overlay/templates/assets são read-only da imagem)
    ASSETS_DIR=/app/assets \
    TEMPLATES_DIR=/app/templates \
    LOG_DIR_PATH=/app/logs \
    # Dados persistentes SEMPRE no volume do Railway (/data)
    STORAGE_DIR=/data

COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app ./app
COPY assets ./assets
COPY templates ./templates

RUN mkdir -p /app/logs /data/uploads

EXPOSE 8000

# O PORT é injetado pelo Railway (lido em app/config.py → uvicorn)
CMD ["python", "-m", "app.main"]
