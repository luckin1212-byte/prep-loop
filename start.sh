#!/usr/bin/env bash
# Start backend (:8000) and frontend (:3000) together. Ctrl+C stops both.
set -euo pipefail
cd "$(dirname "$0")"
# export .env (e.g. ALLOWED_DEV_ORIGINS) so the frontend sees it too; the backend reads .env itself
if [ -f .env ]; then set -a; . ./.env; set +a; fi
FRONT_PORT="${FRONT_PORT:-3000}"

if [ ! -d backend/.venv ]; then
  python3 -m venv backend/.venv
  backend/.venv/bin/pip install -q -r backend/requirements.txt
fi
if [ ! -d frontend/node_modules ]; then
  (cd frontend && npm install)
fi

for port in 8000 $FRONT_PORT; do
  if lsof -nP -iTCP:$port -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Port $port is already in use (is the app already running?). Free it with:  lsof -ti tcp:$port | xargs kill   (or use another frontend port: FRONT_PORT=3001 ./start.sh)"
    exit 1
  fi
done

(cd backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --reload-dir app) &
BACK=$!
(cd frontend && npm run dev -- --port $FRONT_PORT) &
FRONT=$!
trap 'kill $BACK $FRONT 2>/dev/null' INT TERM EXIT
echo "Backend  → http://localhost:8000/docs"
echo "Frontend → http://localhost:$FRONT_PORT"
wait
