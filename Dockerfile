FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock \
    && useradd --create-home --uid 10001 bot \
    && mkdir -p /app/.runtime && chown bot:bot /app/.runtime
COPY legitbot ./legitbot
USER bot
CMD ["python", "-m", "legitbot"]
