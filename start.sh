#!/bin/sh
# All-in-one: redis + api + workers + bot in a single container (Altare 1 app slot)
set -e
mkdir -p /data/downloads /data/public
redis-server --daemonize yes --dir /data --appendonly yes --protected-mode no
# wait for redis
for i in $(seq 1 30); do
  redis-cli ping >/dev/null 2>&1 && break
  sleep 1
done
uvicorn app.api:app --host 0.0.0.0 --port "${PORT:-8000}" &
python -m app.worker &
python -m app.worker &
exec python -m app.bot
