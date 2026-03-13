from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass
class AgentDescriptor:
    agent_id: str
    name: str
    role: str
    capabilities: list[str]
    status: str = "ready"


class AgentRegistry:
    def __init__(self) -> None:
        self._agents = {
            "task_hunter": AgentDescriptor(
                agent_id="task_hunter",
                name="hunter",
                role="Collect earning tasks from task sources",
                capabilities=["task_discovery", "difficulty_estimation", "payout_estimation", "ipo_campaign_hunting"],
            ),
            "opportunity_scanner": AgentDescriptor(
                agent_id="opportunity_scanner",
                name="scanner",
                role="Discover monetization ideas from web sources",
                capabilities=["trend_detection", "opportunity_generation", "signal_generation"],
            ),
            "executor": AgentDescriptor(
                agent_id="executor",
                name="man",
                role="Perform lightweight digital tasks",
                capabilities=["content_generation", "research", "mvp_concepts", "task_submission", "ipo_campaign_execution"],
            ),
            "evaluator_agent": AgentDescriptor(
                agent_id="evaluator_agent",
                name="sud",
                role="Evaluate opportunities with the LLM",
                capabilities=["llm_scoring", "difficulty_assessment", "roi_estimation"],
            ),
            "selector_agent": AgentDescriptor(
                agent_id="selector_agent",
                name="selektor",
                role="Rank and select the best opportunities",
                capabilities=["ranking", "prioritization", "candidate_selection"],
            ),
            "influencer_engine": AgentDescriptor(
                agent_id="influencer_engine",
                name="telega",
                role="Publish human + machine readable posts",
                capabilities=["telegram_posting", "ai_signal_formatting", "a2a_broadcast"],
            ),
            "self_improver": AgentDescriptor(
                agent_id="self_improver",
                name="analitik",
                role="Optimize strategy from historical outcomes",
                capabilities=["roi_analysis", "success_rate_tracking", "priority_adjustment"],
            ),
            "supervisor": AgentDescriptor(
                agent_id="supervisor",
                name="Alfa",
                role="Coordinate the autonomous loop",
                capabilities=["loop_orchestration", "state_tracking", "autonomous_execution"],
                status="idle",
            ),
            "orchestrator": AgentDescriptor(
                agent_id="orchestrator",
                name="Alpha-Hegemon",
                role="Alpha Mode recursive loop — stay until Revenue > 0",
                capabilities=["alpha_mode", "strategy_pivoting", "revenue_tracking", "zero_revenue_detection"],
                status="idle",
            ),
        }

    def list_agents(self) -> list[dict]:
        return [asdict(agent) for agent in self._agents.values()]

    def set_status(self, agent_id: str, status: str) -> None:
        if agent_id in self._agents:
            self._agents[agent_id].status = status


agent_registry = AgentRegistry()
