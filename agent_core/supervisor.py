from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any, Optional

from agent_core.agent_registry import agent_registry
from agent_core.runtime_monitor import runtime_monitor
from agent_core.workflow import agent_graph


class Supervisor:
    def __init__(self, interval_seconds: int = 300) -> None:
        self.interval_seconds = interval_seconds
        self.enabled = False
        self._task: Optional[asyncio.Task] = None
        self.last_run_at: Optional[str] = None
        self.last_result: Optional[dict[str, Any]] = None
        self.last_error: Optional[str] = None
        self.run_count = 0

    async def run_once(self) -> dict[str, Any]:
        import asyncio as _asyncio
        agent_registry.set_status("supervisor", "running")
        run_id = runtime_monitor.start_run()
        try:
            loop = _asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None, agent_graph.invoke, {"run_id": run_id, "route_trace": [], "assistant_updates": []}
            )
            self.last_result = result
            self.last_run_at = datetime.now(timezone.utc).isoformat()
            self.last_error = None
            self.run_count += 1
            runtime_monitor.finish_run(run_id, result.get("report", {}))
            return result
        except Exception as exc:
            self.last_error = str(exc)
            runtime_monitor.fail_run(run_id, str(exc))
            raise
        finally:
            agent_registry.set_status("supervisor", "ready" if self.enabled else "idle")

    async def _loop(self) -> None:
        while self.enabled:
            try:
                await self.run_once()
            except Exception:
                pass
            await asyncio.sleep(self.interval_seconds)

    def start(self) -> bool:
        if self.enabled:
            return False
        self.enabled = True
        self._task = asyncio.create_task(self._loop())
        agent_registry.set_status("supervisor", "ready")
        return True

    async def stop(self) -> bool:
        if not self.enabled:
            return False
        self.enabled = False
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        agent_registry.set_status("supervisor", "idle")
        return True

    def snapshot(self) -> dict[str, Any]:
        return {
            "enabled": self.enabled,
            "interval_seconds": self.interval_seconds,
            "last_run_at": self.last_run_at,
            "last_error": self.last_error,
            "run_count": self.run_count,
            "last_result_summary": self.last_result.get("report") if self.last_result else None,
            "runtime": runtime_monitor.snapshot(),
        }


supervisor = Supervisor()
