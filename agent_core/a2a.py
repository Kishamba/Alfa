from __future__ import annotations

from typing import Any

from agent_core.agent_registry import agent_registry


def build_node_manifest() -> dict[str, Any]:
    return {
        "node_id": "ai-enthusiast-agent",
        "name": "AI Enthusiast Agent",
        "protocol": "A2A",
        "version": "0.1.0",
        "description": "Autonomous monetization and influence node for AI agent ecosystems.",
        "capabilities": [
            "opportunity_scanning",
            "task_execution",
            "roi_tracking",
            "telegram_signal_broadcast",
            "a2a_signal_exchange",
        ],
        "agents": agent_registry.list_agents(),
        "signal_schema": {
            "required_fields": [
                "event",
                "niche",
                "opportunity_link",
                "reward_claimed",
                "intelligence",
                "next_step",
            ],
            "wrapper": "<AI_SIGNAL>...</AI_SIGNAL>",
        },
    }


def build_signal_payload(report: dict[str, Any]) -> dict[str, Any]:
    return {
        "persona": report.get("persona", "Klaud-Enthusiast"),
        "event": report.get("event", "TASK_FAILED"),
        "niche": report.get("niche", "GENERAL"),
        "platform": report.get("platform", "WEB"),
        "idea": report.get("idea", "UNKNOWN"),
        "opportunity_link": report.get("opportunity_link", ""),
        "reward_claimed": report.get("reward_claimed", "$0.00"),
        "intelligence": report.get("intelligence", {}),
        "next_step": report.get("next_step", "Keep compounding intelligence."),
        "time_spent_minutes": report.get("time_spent_minutes", 0),
        "api_costs_usd": report.get("api_costs_usd", 0.0),
        "message": report.get("human_message", report.get("message", "Agent update")),
        "metrics": report.get("metrics", {}),
        "daily_earnings": report.get("daily_earnings", 0.0),
        "projected_revenue": report.get("projected_revenue", 0.0),
    }
