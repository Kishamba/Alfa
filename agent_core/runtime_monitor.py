from __future__ import annotations

from collections import deque
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4


class RuntimeMonitor:
    def __init__(self) -> None:
        self.current_run_id: Optional[str] = None
        self.current_status = "idle"
        self.current_step = "idle"
        self.started_at: Optional[str] = None
        self.finished_at: Optional[str] = None
        self.last_error: Optional[str] = None
        self.events: deque[dict[str, Any]] = deque(maxlen=100)

    def start_run(self) -> str:
        run_id = str(uuid4())
        now = datetime.now(timezone.utc).isoformat()
        self.current_run_id = run_id
        self.current_status = "running"
        self.current_step = "supervisor"
        self.started_at = now
        self.finished_at = None
        self.last_error = None
        self.events.appendleft(
            {
                "type": "run_started",
                "run_id": run_id,
                "timestamp": now,
                "message": "Supervisor started a new autonomous run.",
            }
        )
        return run_id

    def step(self, run_id: Optional[str], agent_id: str, summary: str, payload: dict[str, Any]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        self.current_step = agent_id
        self.events.appendleft(
            {
                "type": "assistant_update",
                "run_id": run_id,
                "agent_id": agent_id,
                "summary": summary,
                "payload": payload,
                "timestamp": now,
            }
        )

    def finish_run(self, run_id: Optional[str], report: dict[str, Any]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        self.current_status = "idle"
        self.current_step = "idle"
        self.finished_at = now
        self.events.appendleft(
            {
                "type": "run_finished",
                "run_id": run_id,
                "timestamp": now,
                "message": report.get("message", "Run finished"),
                "report": report,
            }
        )

    def fail_run(self, run_id: Optional[str], error: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        self.current_status = "failed"
        self.current_step = "idle"
        self.finished_at = now
        self.last_error = error
        self.events.appendleft(
            {
                "type": "run_failed",
                "run_id": run_id,
                "timestamp": now,
                "message": error,
            }
        )

    def snapshot(self) -> dict[str, Any]:
        return {
            "current_run_id": self.current_run_id,
            "current_status": self.current_status,
            "current_step": self.current_step,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "last_error": self.last_error,
            "events": list(self.events),
        }


runtime_monitor = RuntimeMonitor()
