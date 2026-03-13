"""
agent_orchestrator.py — Alpha Mode Recursive Orchestrator

The core loop that keeps running until Revenue > 0.
When consecutive runs produce zero revenue, it pivots strategy
and restarts with updated priorities.

Architecture note:
- AgentOrchestrator wraps the LangGraph agent_graph
- Supervisor (supervisor.py) is a simpler fixed-interval loop
- Orchestrator adds: zero-revenue detection, strategy pivots, revenue tracking
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select

from agent_core.agent_registry import agent_registry
from agent_core.runtime_monitor import runtime_monitor
from agent_core.workflow import agent_graph
from database.db import SessionLocal
from database.models import AgentAction, RevenueLog

logger = logging.getLogger(__name__)

# Ordered pivot strategies. When revenue stays 0 the orchestrator cycles through these.
PIVOT_STRATEGIES: list[dict[str, Any]] = [
    {
        "focus": "github_bounty",
        "label": "GitHub Bounty Hunter",
        "instructions": (
            "Search GitHub for open issues tagged 'bounty', 'help wanted', 'good first issue'. "
            "Target repositories with $50+ bounties. Draft and submit a proposal comment."
        ),
        "max_tasks": 3,
        "confidence_floor": 0.55,
    },
    {
        "focus": "ipo_collection",
        "label": "IPO Quest Collector",
        "instructions": (
            "Focus on Galxe, Zealy, and Layer3 quest/points campaigns. "
            "Complete social tasks (follow, retweet, join Discord), collect proof, earn allocation points."
        ),
        "max_tasks": 5,
        "confidence_floor": 0.50,
    },
    {
        "focus": "content_affiliate",
        "label": "AI Content Affiliate",
        "instructions": (
            "Create AI tool review content. Target Telegram channels and YouTube shorts. "
            "Include affiliate angles and direct monetization links."
        ),
        "max_tasks": 2,
        "confidence_floor": 0.60,
    },
    {
        "focus": "microtask",
        "label": "Microtask Sprinter",
        "instructions": (
            "Complete rapid micro-tasks: data research, lead collection, survey completion. "
            "Focus on platforms with instant payout and tasks completable without KYC."
        ),
        "max_tasks": 4,
        "confidence_floor": 0.45,
    },
    {
        "focus": "ai_consulting",
        "label": "AI Consulting Closer",
        "instructions": (
            "Find companies posting AI automation RFPs or needs on freelance platforms. "
            "Draft a short proposal and submit. Target $100–$500 quick-win projects."
        ),
        "max_tasks": 2,
        "confidence_floor": 0.65,
    },
    {
        "focus": "airdrop_farming",
        "label": "Airdrop Farmer",
        "instructions": (
            "Hunt for new airdrop campaigns on Galxe, Layer3, Intract, Zealy. "
            "Register wallets, complete social and on-chain tasks, track harvest dates. "
            "Prioritize gem-tier projects with high confidence scores."
        ),
        "max_tasks": 10,
        "confidence_floor": 0.60,
    },
]


class AgentOrchestrator:
    """
    Alpha Mode Orchestrator.

    Runs the LangGraph agent loop recursively until revenue > $0.
    Once the first dollar is earned the loop continues at normal pace.
    When revenue stays $0 for max_zero_runs consecutive cycles a strategy
    pivot is triggered and the zero-counter resets.
    """

    def __init__(
        self,
        max_zero_runs: int = 3,
        max_total_runs: int = 50,
        interval_seconds: int = 60,
    ) -> None:
        self.max_zero_runs = max_zero_runs
        self.max_total_runs = max_total_runs
        self.interval_seconds = interval_seconds

        self.enabled = False
        self._task: asyncio.Task[None] | None = None

        # State
        self.total_runs = 0
        self.consecutive_zero_runs = 0
        self.current_strategy_index = 0
        self.total_revenue = 0.0
        self.first_dollar_earned = False
        self.last_run_at: str | None = None
        self.last_error: str | None = None
        self.pivot_history: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _db_total_revenue(self) -> float:
        """Read cumulative revenue from the database."""
        db = SessionLocal()
        try:
            result = db.scalar(select(func.coalesce(func.sum(RevenueLog.amount), 0.0)))
            return float(result or 0.0)
        finally:
            db.close()

    def _log_action(
        self,
        action_type: str,
        status: str,
        message: str,
        payload: dict[str, Any],
    ) -> None:
        db = SessionLocal()
        try:
            db.add(
                AgentAction(
                    action_type=action_type,
                    status=status,
                    message=message,
                    payload=payload,
                )
            )
            db.commit()
        finally:
            db.close()

    def _current_strategy(self) -> dict[str, Any]:
        return PIVOT_STRATEGIES[self.current_strategy_index % len(PIVOT_STRATEGIES)]

    def _pivot(self) -> None:
        old = self._current_strategy()
        self.current_strategy_index += 1
        new = self._current_strategy()
        self.consecutive_zero_runs = 0

        record: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "run_number": self.total_runs,
            "from_strategy": old["focus"],
            "to_strategy": new["focus"],
            "reason": "zero_revenue_threshold",
        }
        self.pivot_history.append(record)

        logger.warning(
            "[Orchestrator] PIVOT #%d: %s → %s after %d zero-revenue runs",
            len(self.pivot_history),
            old["label"],
            new["label"],
            self.max_zero_runs,
        )
        self._log_action(
            "alpha_pivot",
            "completed",
            f"Strategy pivot #{len(self.pivot_history)}: {old['label']} → {new['label']}",
            record,
        )

    # ------------------------------------------------------------------
    # Run logic
    # ------------------------------------------------------------------

    async def run_once(self) -> dict[str, Any]:
        """Execute one full agent cycle and return the result."""
        agent_registry.set_status("orchestrator", "running")
        run_id = runtime_monitor.start_run()
        strategy = self._current_strategy()
        revenue_before = self._db_total_revenue()

        try:
            loop = asyncio.get_event_loop()
            state_input = {
                "run_id": run_id,
                "route_trace": [],
                "assistant_updates": [],
                "strategy_focus": strategy["focus"],
                "strategy_instructions": strategy["instructions"],
                "strategy_label": strategy["label"],
            }
            result = await loop.run_in_executor(None, agent_graph.invoke, state_input)
            self.total_runs += 1
            self.last_run_at = datetime.now(timezone.utc).isoformat()
            self.last_error = None

            revenue_after = self._db_total_revenue()
            revenue_delta = revenue_after - revenue_before

            if revenue_delta > 0:
                self.consecutive_zero_runs = 0
                self.total_revenue = revenue_after
                if not self.first_dollar_earned:
                    self.first_dollar_earned = True
                    self._log_action(
                        "alpha_first_dollar",
                        "completed",
                        f"First dollar earned! Total: ${revenue_after:.2f}",
                        {
                            "total_revenue": revenue_after,
                            "total_runs": self.total_runs,
                            "strategy": strategy["focus"],
                        },
                    )
                    logger.info(
                        "[Orchestrator] *** FIRST DOLLAR EARNED! Total: $%.2f after %d runs ***",
                        revenue_after,
                        self.total_runs,
                    )
                else:
                    logger.info(
                        "[Orchestrator] Run #%d: +$%.2f (total $%.2f, strategy: %s)",
                        self.total_runs,
                        revenue_delta,
                        self.total_revenue,
                        strategy["focus"],
                    )
            else:
                self.consecutive_zero_runs += 1
                logger.info(
                    "[Orchestrator] Run #%d: $0 revenue (%d/%d zero runs, strategy: %s)",
                    self.total_runs,
                    self.consecutive_zero_runs,
                    self.max_zero_runs,
                    strategy["focus"],
                )
                if self.consecutive_zero_runs >= self.max_zero_runs:
                    self._pivot()

            runtime_monitor.finish_run(run_id, result.get("report", {}))
            return {**result, "revenue_delta": revenue_delta, "strategy": strategy}

        except Exception as exc:
            self.last_error = str(exc)
            self.consecutive_zero_runs += 1
            runtime_monitor.fail_run(run_id, str(exc))
            raise
        finally:
            agent_registry.set_status(
                "orchestrator", "ready" if self.enabled else "idle"
            )

    # ------------------------------------------------------------------
    # Alpha loop
    # ------------------------------------------------------------------

    async def _alpha_loop(self) -> None:
        """
        Alpha Mode: loop until revenue > 0, then continue as normal.
        If max_total_runs is reached without revenue, log and stop alpha phase.
        """
        logger.info(
            "[Orchestrator] Alpha Mode ON. Will loop until Revenue > $0 (max %d runs).",
            self.max_total_runs,
        )
        self._log_action(
            "alpha_mode_start",
            "started",
            "Alpha Mode activated. Looping until revenue > 0.",
            {
                "max_zero_runs": self.max_zero_runs,
                "max_total_runs": self.max_total_runs,
                "interval_seconds": self.interval_seconds,
            },
        )

        while self.enabled:
            if self.total_runs >= self.max_total_runs and not self.first_dollar_earned:
                logger.warning(
                    "[Orchestrator] Reached max_total_runs (%d) without earning revenue. "
                    "Entering steady-state loop.",
                    self.max_total_runs,
                )
                self._log_action(
                    "alpha_mode_exhausted",
                    "failed",
                    f"Reached {self.max_total_runs} runs without earning revenue.",
                    {"total_runs": self.total_runs, "pivot_count": len(self.pivot_history)},
                )
                break

            try:
                await self.run_once()
            except Exception as exc:
                logger.warning("[Orchestrator] Run failed: %s", exc)

            if self.enabled:
                await asyncio.sleep(self.interval_seconds)

    async def _steady_loop(self) -> None:
        """Steady-state loop after alpha phase is complete."""
        logger.info("[Orchestrator] Steady-state loop started.")
        while self.enabled:
            try:
                await self.run_once()
            except Exception as exc:
                logger.warning("[Orchestrator] Steady run failed: %s", exc)
            if self.enabled:
                await asyncio.sleep(self.interval_seconds)

    async def _run(self) -> None:
        await self._alpha_loop()
        await self._steady_loop()

    # ------------------------------------------------------------------
    # Control
    # ------------------------------------------------------------------

    def start(self) -> bool:
        if self.enabled:
            return False
        self.enabled = True
        self._task = asyncio.create_task(self._run())
        agent_registry.set_status("orchestrator", "ready")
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
        agent_registry.set_status("orchestrator", "idle")
        return True

    def snapshot(self) -> dict[str, Any]:
        strategy = self._current_strategy()
        return {
            "enabled": self.enabled,
            "alpha_mode_active": not self.first_dollar_earned,
            "first_dollar_earned": self.first_dollar_earned,
            "total_runs": self.total_runs,
            "consecutive_zero_runs": self.consecutive_zero_runs,
            "max_zero_runs": self.max_zero_runs,
            "total_revenue": round(self.total_revenue, 2),
            "current_strategy": strategy,
            "pivot_count": len(self.pivot_history),
            "pivot_history": self.pivot_history[-5:],
            "last_run_at": self.last_run_at,
            "last_error": self.last_error,
            "interval_seconds": self.interval_seconds,
        }


# Singleton
agent_orchestrator = AgentOrchestrator()
