FROM python:3.12-slim
# Deno: JS runtime yt-dlp needs to solve YouTube's n challenge (EJS solver)
COPY --from=denoland/deno:bin /deno /usr/local/bin/deno
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg curl ca-certificates nodejs redis-server && rm -rf /var/lib/apt/lists/*
WORKDIR /code
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir -U yt-dlp
COPY app ./app
COPY start.sh ./start.sh
RUN chmod +x start.sh
ENV PYTHONUNBUFFERED=1 \
    REDIS_URL=redis://localhost:6379/0 \
    DATABASE_PATH=/data/jobs.db \
    DOWNLOAD_DIR=/data/downloads \
    PUBLIC_DIR=/data/public
EXPOSE 8000
CMD ["./start.sh"]
