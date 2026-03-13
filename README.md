# AI Enthusiast Agent

AI Enthusiast Agent is a modular prototype for an autonomous A2A node that scans for earning opportunities, evaluates them with an LLM, executes lightweight digital tasks, tracks ROI, and publishes structured Telegram signals.

## Stack

- Backend: Python, FastAPI, LangGraph
- LLM: OpenAI API
- Browser automation: Playwright
- Database: PostgreSQL with SQLAlchemy
- Queue: Redis
- Frontend: Next.js, React, TailwindCSS
- Deployment: Docker and Docker Compose

## Project Structure

```text
agent_core/
  config.py
  task_hunter.py
  opportunity_scanner.py
  executor.py
  self_improver.py
  influencer_engine.py
  workflow.py
api/
  main.py
  routes.py
database/
  db.py
  models.py
services/
  llm_service.py
  telegram_service.py
  queue_service.py
  browser_service.py
frontend/
  app/
  components/
  lib/
docker/
  Dockerfile
  docker-compose.yml
```

## Features

- `Task Hunter` collects prototype task opportunities from task platforms.
- `Opportunity Scanner` emits structured opportunity objects from trend sources.
- `Executor` uses OpenAI to generate task deliverables and logs every run.
- `Self Improver` computes success rate and ROI-driven priority adjustments.
- `Influencer Engine` formats Telegram posts with machine-readable `<AI_SIGNAL>` blocks.
- `LangGraph workflow` runs the scan -> evaluate -> select -> execute -> improve loop.
- `FastAPI API` exposes dashboard, opportunities, tasks, experiments, logs, and agent-run endpoints.
- `Supervisor loop` exposes autonomous mode with start/stop state management.
- `A2A manifest` exposes node capabilities and internal agent roles.
- `Next.js dashboard` renders responsive views for desktop and mobile browsers.

## Local Run

1. Copy `.env.example` to `.env` and fill in OpenAI and Telegram credentials.
2. Start the full stack:

```bash
cd docker
docker compose up --build
```

3. Open the apps:

- Frontend: `http://localhost:3000`
- Backend docs: `http://localhost:8000/docs`

## Wallet Session Bootstrap

Use a dedicated hot MetaMask wallet for quest automation. Do not use your cold wallet.

Recommended `.env` fields:

```env
WALLET_ADDRESS=0x...
WALLET_LABEL=man-hot-wallet
QUEST_LIVE_MODE=false
PLAYWRIGHT_STORAGE_STATE_PATH=
PLAYWRIGHT_USER_DATA_DIR=playwright_profiles/man
```

To create a persistent browser profile for `man`:

```bash
./.venv/bin/python scripts/bootstrap_wallet_session.py --headed --url https://galxe.com
```

Then:

1. Sign in to the target platform manually.
2. Connect the hot MetaMask wallet in that browser profile.
3. Finish any CAPTCHA or human verification.
4. Return to the terminal and press `Enter`.

After that, point `PLAYWRIGHT_USER_DATA_DIR` at the saved profile and switch `QUEST_LIVE_MODE=true` only when you want real interaction attempts.

## API Highlights

- `GET /api/dashboard`
- `GET /api/agents`
- `GET /api/a2a/manifest`
- `GET /api/supervisor`
- `POST /api/supervisor/start`
- `POST /api/supervisor/stop`
- `GET /api/opportunities`
- `POST /api/opportunities/{id}/approve`
- `POST /api/opportunities/{id}/reject`
- `GET /api/tasks`
- `GET /api/experiments`
- `GET /api/influencer-feed`
- `GET /api/logs`
- `POST /api/agent/run`
- `POST /api/agent/run-local`

## Agent Loop

1. Scan the web and task sources.
2. Evaluate each opportunity using the OpenAI-backed LLM service.
3. Select the highest-scoring opportunities.
4. Execute simple digital tasks.
5. Log revenue, cost, and execution outputs.
6. Recompute ROI and success metrics.
7. Publish a Telegram-ready report and AI-readable signal block.

## Notes

- This prototype seeds opportunity discovery with static source adapters so the repository is runnable without third-party scraping logic.
- `services/browser_service.py` provides a Playwright entry point for future browser automation tasks.
- `Base.metadata.create_all()` is used for bootstrap simplicity; Alembic can be added once the schema stabilizes.
