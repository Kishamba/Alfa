#!/bin/bash
# Local run script — SQLite + local venv, no Docker needed
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

export DATABASE_URL="sqlite:///$ROOT/local_app.db"
export REDIS_URL="redis://localhost:6379/0"

# Load the real .env for API keys but override DB/Redis
set -o allexport
source .env
set +o allexport

export DATABASE_URL="sqlite:///$ROOT/local_app.db"
export REDIS_URL="redis://localhost:6379/0"

echo "=== Starting AI Enthusiast Agent (local mode) ==="
echo "  Backend:  http://localhost:8000"
echo "  Frontend: http://localhost:3000"
echo "  DB:       SQLite -> local_app.db"
echo ""

# Start API
.venv/bin/uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload &
API_PID=$!
echo "API started (PID $API_PID)"

# Start frontend
cd frontend
npm run dev &
FRONT_PID=$!
echo "Frontend started (PID $FRONT_PID)"
cd ..

echo ""
echo "Press Ctrl+C to stop all services"
wait
