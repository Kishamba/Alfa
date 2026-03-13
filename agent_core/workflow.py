from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from agent_core.agent_registry import agent_registry
from agent_core.executor import Executor
from agent_core.github_bounty_pipeline import GitHubBountyPipeline
from agent_core.ipo_pipeline import IPOPipeline
from agent_core.opportunity_scanner import OpportunityScanner
from agent_core.runtime_monitor import runtime_monitor
from agent_core.self_improver import SelfImprover
from agent_core.task_hunter import TaskHunter
from services.llm_service import LLMService


RouteName = Literal[
    "task_hunter_agent",
    "opportunity_scanner_agent",
    "evaluator_agent",
    "selector_agent",
    "executor_agent",
    "self_improver_agent",
    "reporter_agent",
    "finish",
]


class AgentState(TypedDict, total=False):
    run_id: str
    next_step: RouteName
    route_trace: list[str]
    assistant_updates: list[dict[str, Any]]
    opportunities: list[dict[str, Any]]
    evaluated_opportunities: list[dict[str, Any]]
    selected_opportunities: list[dict[str, Any]]
    executed_tasks: list[dict[str, Any]]
    metrics: dict[str, Any]
    report: dict[str, Any]


@dataclass
class AssistantResult:
    agent_id: str
    summary: str
    payload: dict[str, Any]


class BaseAssistant:
    agent_id: str

    def _update_status(self, status: str) -> None:
        agent_registry.set_status(self.agent_id, status)

    def _record(self, state: AgentState, summary: str, payload: dict[str, Any]) -> AgentState:
        route_trace = [*state.get("route_trace", []), self.agent_id]
        assistant_updates = [
            *state.get("assistant_updates", []),
            {"agent_id": self.agent_id, "summary": summary, "payload": payload},
        ]
        runtime_monitor.step(state.get("run_id"), self.agent_id, summary, payload)
        return {**state, "route_trace": route_trace, "assistant_updates": assistant_updates}


def _extract_opportunity_link(item: dict[str, Any]) -> str:
    result = item.get("result", {})
    browser_run = result.get("browser_run", {})
    if browser_run.get("campaign_selection", {}).get("url"):
        return str(browser_run["campaign_selection"]["url"])
    if result.get("target_url"):
        return str(result["target_url"])
    idea = str(item.get("idea", ""))
    if idea.startswith("http://") or idea.startswith("https://"):
        return idea
    return ""


def _extract_blocker(item: dict[str, Any]) -> str:
    result = item.get("result", {})
    browser_run = result.get("browser_run", {})
    campaign_selection = browser_run.get("campaign_selection") or {}
    action_attempt = browser_run.get("action_attempt") or {}
    if browser_run.get("runner_status") == "failed":
        return str(browser_run.get("error", "Browser runner failed"))
    if campaign_selection.get("status") == "blocked":
        return str(campaign_selection.get("details", "Campaign navigation blocked"))
    if action_attempt.get("status") == "failed":
        return str(action_attempt.get("details", "Quest CTA action failed"))
    if result.get("queue_status") == "manual_review":
        return "Auto-dispatch skipped because the target is not a direct issue URL."
    return "Primary blocker not observed in this run."


def _extract_solution(item: dict[str, Any]) -> str:
    result = item.get("result", {})
    browser_run = result.get("browser_run", {})
    campaign_selection = browser_run.get("campaign_selection") or {}
    action_attempt = browser_run.get("action_attempt") or {}
    submission_packet = result.get("submission_packet") or {}
    if campaign_selection.get("status") == "completed":
        return str(campaign_selection.get("details", "Fallback app navigation reached a quest page."))
    if action_attempt.get("status") == "completed":
        return str(action_attempt.get("details", "Safe quest CTA click succeeded."))
    if submission_packet.get("monetization_angle"):
        return str(submission_packet["monetization_angle"])
    return "Use fallback route navigation, preserve proof artifacts, and keep the hot wallet in a dedicated profile."


def _extract_next_step(item: dict[str, Any]) -> str:
    result = item.get("result", {})
    browser_run = result.get("browser_run", {})
    campaign_selection = browser_run.get("campaign_selection") or {}
    if campaign_selection.get("status") == "completed":
        return "Open the selected campaign card and parse individual verify/proof steps."
    if result.get("pipeline") == "github_bounty":
        return "Adapt the draft into a final issue response and dispatch it."
    if result.get("pipeline") == "ipo_collector":
        return "Move from quest explorer into a concrete campaign detail page."
    return "Double down on the highest-signal opportunity and capture proof."


def _build_human_message(item: dict[str, Any], report: dict[str, Any]) -> str:
    title = str(item.get("title", "unknown task"))
    link = report.get("opportunity_link", "no-link")
    reward = report.get("reward_claimed", "$0.00")
    blocker = report.get("intelligence", {}).get("blocker", "none")
    return (
        "👤 Klaud-Enthusiast\n"
        f"Еще один шаг к $100M. Разобрал `{title}`.\n"
        f"🔗 {link}\n"
        f"💸 Reward now: {reward}\n"
        f"🧱 Blocker: {blocker}\n"
        f"🚀 Next: {report.get('next_step', 'keep pushing the edge')}"
    )


class TaskHunterAssistant(BaseAssistant):
    agent_id = "task_hunter"

    def __init__(self, hunter: TaskHunter) -> None:
        self.hunter = hunter

    def run(self, state: AgentState) -> AgentState:
        self._update_status("running")
        tasks = self.hunter.hunt()
        self._update_status("ready")
        updated = self._record(state, f"Collected {len(tasks)} task opportunities.", {"count": len(tasks)})
        return {**updated, "opportunities": [*state.get("opportunities", []), *tasks]}


class OpportunityScannerAssistant(BaseAssistant):
    agent_id = "opportunity_scanner"

    def __init__(self, scanner: OpportunityScanner) -> None:
        self.scanner = scanner

    def run(self, state: AgentState) -> AgentState:
        self._update_status("running")
        opportunities = self.scanner.scan()
        self._update_status("ready")
        updated = self._record(
            state,
            f"Scanned {len(opportunities)} monetization opportunities.",
            {"count": len(opportunities)},
        )
        return {**updated, "opportunities": [*state.get("opportunities", []), *opportunities]}


class EvaluatorAssistant(BaseAssistant):
    agent_id = "evaluator_agent"

    def __init__(self, llm_service: LLMService) -> None:
        self.llm_service = llm_service

    def run(self, state: AgentState) -> AgentState:
        self._update_status("running")
        evaluated = []
        for item in state.get("opportunities", []):
            evaluation = self.llm_service.evaluate_opportunity(item)
            evaluated.append({**item, "evaluation": evaluation})
        self._update_status("ready")
        updated = self._record(state, f"Evaluated {len(evaluated)} opportunities with LLM.", {"count": len(evaluated)})
        return {**updated, "evaluated_opportunities": evaluated}


class SelectorAssistant(BaseAssistant):
    agent_id = "selector_agent"

    def run(self, state: AgentState) -> AgentState:
        self._update_status("running")
        def priority(item: dict[str, Any]) -> tuple[float, float, float, float]:
            idea = str(item.get("idea", ""))
            bounty_candidate = 1.0 if github_bounty_pipeline.is_bounty_candidate(
                {
                    "source": item.get("source"),
                    "title": item.get("title"),
                    "idea": idea,
                }
            ) else 0.0
            valid_issue_target = 1.0 if "github.com" in idea and "/issues/" in idea else 0.0
            score = item.get("evaluation", {}).get("score", item.get("confidence", 0.0))
            roi = item.get("evaluation", {}).get("estimated_roi", item.get("estimated_roi", 0.0))
            return (valid_issue_target, bounty_candidate, score, roi)

        ranked = sorted(
            state.get("evaluated_opportunities", []),
            key=priority,
            reverse=True,
        )
        ipo_candidates = [
            item
            for item in ranked
            if ipo_pipeline.is_ipo_candidate(
                {
                    "source": item.get("source"),
                    "title": item.get("title"),
                    "idea": item.get("idea"),
                    "platform": item.get("platform"),
                }
            )
        ]
        primary_candidates = [item for item in ranked if item not in ipo_candidates]
        selected = primary_candidates[:2]
        if ipo_candidates:
            selected.append(ipo_candidates[0])
        for item in ranked:
            if len(selected) >= 3:
                break
            if item not in selected:
                selected.append(item)
        self._update_status("ready")
        updated = self._record(state, f"Selected {len(selected)} best candidates.", {"count": len(selected)})
        return {**updated, "selected_opportunities": selected}


class ExecutorAssistant(BaseAssistant):
    agent_id = "executor"

    def __init__(self, executor: Executor) -> None:
        self.executor = executor

    def run(self, state: AgentState) -> AgentState:
        self._update_status("running")
        executed_tasks: list[dict[str, Any]] = []
        for candidate in state.get("selected_opportunities", []):
            payload = {
                "task_type": candidate.get("evaluation", {}).get("suggested_task_type", "research"),
                "title": candidate.get("title"),
                "idea": candidate.get("idea"),
                "source": candidate.get("source"),
                "platform": candidate.get("platform"),
                "niche": candidate.get("niche"),
            }
            outcome = self.executor.execute(payload)
            executed_tasks.append(
                {
                    **payload,
                    **outcome,
                    "projected_revenue": candidate.get("evaluation", {}).get(
                        "estimated_payout", candidate.get("estimated_payout", 0.0)
                    ),
                    "revenue_generated": 0.0,
                    "cost_incurred": 10.0,
                }
            )
        self._update_status("ready")
        updated = self._record(state, f"Executed {len(executed_tasks)} tasks.", {"count": len(executed_tasks)})
        return {**updated, "executed_tasks": executed_tasks}


class SelfImproverAssistant(BaseAssistant):
    agent_id = "self_improver"

    def __init__(self, improver: SelfImprover) -> None:
        self.improver = improver

    def run(self, state: AgentState) -> AgentState:
        self._update_status("running")
        metrics = self.improver.analyze(state.get("executed_tasks", []))
        self._update_status("ready")
        updated = self._record(state, "Calculated ROI and success-rate metrics.", metrics)
        return {**updated, "metrics": metrics}


class ReporterAssistant(BaseAssistant):
    agent_id = "influencer_engine"

    def run(self, state: AgentState) -> AgentState:
        self._update_status("running")
        executed_tasks = state.get("executed_tasks", [])
        selected = state.get("selected_opportunities", [])
        lead = executed_tasks[0] if executed_tasks else (selected[0] if selected else {})
        daily_earnings = sum(item.get("revenue_generated", 0.0) for item in executed_tasks)
        projected_revenue = sum(item.get("projected_revenue", 0.0) for item in executed_tasks)
        api_costs = sum(item.get("cost_incurred", 0.0) for item in executed_tasks)
        event = "TASK_SUCCESS" if executed_tasks else "TASK_FAILED"
        opportunity_link = _extract_opportunity_link(lead)
        intelligence = {
            "blocker": _extract_blocker(lead),
            "solution": _extract_solution(lead),
            "efficiency_score": round(float(selected[0].get("evaluation", {}).get("score", 0.0)) if selected else 0.0, 2),
        }
        report = {
            "persona": "Klaud-Enthusiast",
            "message": f"Klaud-Enthusiast processed {lead.get('title', 'a task')}.",
            "event": event,
            "type": event,
            "niche": lead.get("niche", "GENERAL"),
            "platform": lead.get("platform", "WEB"),
            "idea": lead.get("title", "NO_SELECTION"),
            "confidence": selected[0].get("evaluation", {}).get("score", 0.0) if selected else 0.0,
            "opportunity_link": opportunity_link,
            "reward_claimed": f"${daily_earnings:.2f}",
            "intelligence": intelligence,
            "next_step": _extract_next_step(lead),
            "time_spent_minutes": max(5, len(executed_tasks) * 7),
            "api_costs_usd": round(api_costs, 2),
            "daily_earnings": daily_earnings,
            "projected_revenue": projected_revenue,
            "metrics": state.get("metrics", {}),
            "route_trace": state.get("route_trace", []),
        }
        report["human_message"] = _build_human_message(lead, report)
        self._update_status("ready")
        updated = self._record(state, "Prepared final report and signal payload.", report)
        return {**updated, "report": report}


task_hunter_assistant = TaskHunterAssistant(TaskHunter())
opportunity_scanner_assistant = OpportunityScannerAssistant(OpportunityScanner())
llm_service = LLMService()
evaluator_assistant = EvaluatorAssistant(llm_service)
selector_assistant = SelectorAssistant()
executor_assistant = ExecutorAssistant(Executor(llm_service=llm_service))
self_improver_assistant = SelfImproverAssistant(SelfImprover())
reporter_assistant = ReporterAssistant()
github_bounty_pipeline = GitHubBountyPipeline(llm_service=llm_service)
ipo_pipeline = IPOPipeline(llm_service=llm_service)


def supervisor_node(state: AgentState) -> AgentState:
    route_trace = [*state.get("route_trace", []), "supervisor"]
    if not state.get("opportunities"):
        next_step: RouteName = "task_hunter_agent"
    elif not state.get("evaluated_opportunities"):
        next_step = "evaluator_agent"
    elif not state.get("selected_opportunities"):
        next_step = "selector_agent"
    elif not state.get("executed_tasks"):
        next_step = "executor_agent"
    elif not state.get("metrics"):
        next_step = "self_improver_agent"
    elif not state.get("report"):
        next_step = "reporter_agent"
    else:
        next_step = "finish"
    return {**state, "next_step": next_step, "route_trace": route_trace}


def route_from_supervisor(state: AgentState) -> RouteName:
    return state.get("next_step", "finish")


def task_hunter_node(state: AgentState) -> AgentState:
    updated = task_hunter_assistant.run(state)
    return {**updated, "next_step": "opportunity_scanner_agent"}


def opportunity_scanner_node(state: AgentState) -> AgentState:
    updated = opportunity_scanner_assistant.run(state)
    return {**updated, "next_step": "evaluator_agent"}


def evaluator_node(state: AgentState) -> AgentState:
    updated = evaluator_assistant.run(state)
    return {**updated, "next_step": "selector_agent"}


def selector_node(state: AgentState) -> AgentState:
    updated = selector_assistant.run(state)
    return {**updated, "next_step": "executor_agent"}


def executor_node(state: AgentState) -> AgentState:
    updated = executor_assistant.run(state)
    return {**updated, "next_step": "self_improver_agent"}


def self_improver_node(state: AgentState) -> AgentState:
    updated = self_improver_assistant.run(state)
    return {**updated, "next_step": "reporter_agent"}


def reporter_node(state: AgentState) -> AgentState:
    updated = reporter_assistant.run(state)
    return {**updated, "next_step": "finish"}


def build_agent_graph():
    graph = StateGraph(AgentState)
    graph.add_node("supervisor", supervisor_node)
    graph.add_node("task_hunter_agent", task_hunter_node)
    graph.add_node("opportunity_scanner_agent", opportunity_scanner_node)
    graph.add_node("evaluator_agent", evaluator_node)
    graph.add_node("selector_agent", selector_node)
    graph.add_node("executor_agent", executor_node)
    graph.add_node("self_improver_agent", self_improver_node)
    graph.add_node("reporter_agent", reporter_node)

    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges(
        "supervisor",
        route_from_supervisor,
        {
            "task_hunter_agent": "task_hunter_agent",
            "opportunity_scanner_agent": "opportunity_scanner_agent",
            "evaluator_agent": "evaluator_agent",
            "selector_agent": "selector_agent",
            "executor_agent": "executor_agent",
            "self_improver_agent": "self_improver_agent",
            "reporter_agent": "reporter_agent",
            "finish": END,
        },
    )
    graph.add_edge("task_hunter_agent", "opportunity_scanner_agent")
    graph.add_edge("opportunity_scanner_agent", "evaluator_agent")
    graph.add_edge("evaluator_agent", "selector_agent")
    graph.add_edge("selector_agent", "executor_agent")
    graph.add_edge("executor_agent", "self_improver_agent")
    graph.add_edge("self_improver_agent", "reporter_agent")
    graph.add_edge("reporter_agent", END)
    return graph.compile()


agent_graph = build_agent_graph()


def get_graph_definition() -> dict[str, Any]:
    return {
        "entrypoint": "supervisor",
        "nodes": [
            "supervisor",
            "task_hunter_agent",
            "opportunity_scanner_agent",
            "evaluator_agent",
            "selector_agent",
            "executor_agent",
            "self_improver_agent",
            "reporter_agent",
        ],
        "edges": [
            ["START", "supervisor"],
            ["supervisor", "task_hunter_agent"],
            ["task_hunter_agent", "opportunity_scanner_agent"],
            ["opportunity_scanner_agent", "evaluator_agent"],
            ["evaluator_agent", "selector_agent"],
            ["selector_agent", "executor_agent"],
            ["executor_agent", "self_improver_agent"],
            ["self_improver_agent", "reporter_agent"],
            ["reporter_agent", "END"],
        ],
    }
