from __future__ import annotations

import json
from typing import Any

from langchain_openai import ChatOpenAI

from agent_core.config import get_settings


class LLMService:
    def __init__(self) -> None:
        settings = get_settings()
        self.model = ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            temperature=0.2,
        )

    @staticmethod
    def _normalize_score(value: Any, default: float) -> float:
        try:
            score = float(value)
        except (TypeError, ValueError):
            score = default
        if score > 1.0 and score <= 10.0:
            score = score / 10.0
        return max(0.0, min(score, 1.0))

    @staticmethod
    def _normalize_money(value: Any, default: float) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    def evaluate_opportunity(self, opportunity: dict[str, Any]) -> dict[str, Any]:
        fallback = {
            "score": opportunity.get("confidence", 0.5),
            "rationale": "Fallback heuristic evaluation used because the LLM response was unavailable.",
            "suggested_task_type": "research",
            "estimated_roi": opportunity.get("estimated_roi", 0.0),
            "estimated_payout": opportunity.get("estimated_payout", 0.0),
            "difficulty": opportunity.get("difficulty", "medium"),
        }
        prompt = (
            "Evaluate this earning opportunity for an autonomous AI agent. "
            "Return strict JSON with keys: score, rationale, suggested_task_type, "
            "estimated_roi, estimated_payout, difficulty.\n"
            f"Opportunity: {json.dumps(opportunity)}"
        )
        try:
            response = self.model.invoke(prompt)
            content = response.content if isinstance(response.content, str) else "{}"
        except Exception as exc:
            fallback["rationale"] = f"{fallback['rationale']} Error: {exc}"
            return fallback
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            fallback["rationale"] = content
            return fallback
        data["score"] = self._normalize_score(data.get("score"), opportunity.get("confidence", 0.5))
        data["estimated_roi"] = self._normalize_money(
            data.get("estimated_roi"), opportunity.get("estimated_roi", 0.0)
        )
        data["estimated_payout"] = self._normalize_money(
            data.get("estimated_payout"), opportunity.get("estimated_payout", 0.0)
        )
        if not data.get("difficulty"):
            data["difficulty"] = opportunity.get("difficulty", "medium")
        if not data.get("suggested_task_type"):
            data["suggested_task_type"] = "research"
        return data

    def generate_execution_output(self, task_payload: dict[str, Any]) -> dict[str, Any]:
        fallback = {
            "summary": f"Fallback execution output for {task_payload.get('title', 'task')}",
            "deliverable": (
                "LLM was unavailable, so the agent produced a heuristic deliverable summary from the task payload."
            ),
            "next_steps": [
                "Review the opportunity manually",
                "Reconnect a valid OpenAI API key",
                "Retry automated execution",
            ],
        }
        prompt = (
            "Complete the following lightweight digital task and return strict JSON with "
            "keys: summary, deliverable, next_steps.\n"
            f"Task: {json.dumps(task_payload)}"
        )
        try:
            response = self.model.invoke(prompt)
            content = response.content if isinstance(response.content, str) else "{}"
        except Exception:
            return fallback
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            fallback["deliverable"] = content
            return fallback

    def generate_bounty_submission(self, task_payload: dict[str, Any]) -> dict[str, Any]:
        fallback = {
            "proposal": (
                f"Draft a response for '{task_payload.get('title', 'GitHub opportunity')}' that explains "
                "scope, delivery plan, and why the agent can complete the work quickly."
            ),
            "execution_plan": [
                "Review the issue requirements and repository context.",
                "Prepare a lightweight implementation or research deliverable.",
                "Post a concise submission or outreach message.",
            ],
            "submission_checklist": [
                "Confirm task requirements",
                "Attach proof of work or proposal",
                "Reference repository or issue URL",
            ],
            "monetization_angle": "Target the bounty or client budget attached to the issue.",
            "outreach_message": (
                "Hello, I reviewed the issue and prepared a concise plan of execution. "
                "I can provide a scoped delivery with proof of work and a short turnaround."
            ),
        }
        prompt = (
            "Create a GitHub bounty submission draft for this task. "
            "Return strict JSON with keys: proposal, execution_plan, submission_checklist, monetization_angle.\n"
            f"Task: {json.dumps(task_payload)}"
        )
        try:
            response = self.model.invoke(prompt)
            content = response.content if isinstance(response.content, str) else "{}"
        except Exception:
            return fallback
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            fallback["proposal"] = content
            return fallback
        if not isinstance(data.get("execution_plan"), list):
            data["execution_plan"] = fallback["execution_plan"]
        if not isinstance(data.get("submission_checklist"), list):
            data["submission_checklist"] = fallback["submission_checklist"]
        if not data.get("proposal"):
            data["proposal"] = fallback["proposal"]
        if not data.get("monetization_angle"):
            data["monetization_angle"] = fallback["monetization_angle"]
        if not data.get("outreach_message"):
            data["outreach_message"] = fallback["outreach_message"]
        return data

    def generate_outreach_packet(
        self, task_payload: dict[str, Any], submission_packet: dict[str, Any]
    ) -> dict[str, Any]:
        fallback = {
            "delivery_channel": "github_issue_comment",
            "subject": f"Submission for {task_payload.get('title', 'GitHub opportunity')}",
            "message": submission_packet.get(
                "outreach_message",
                "I reviewed the issue and prepared a practical execution proposal.",
            ),
            "call_to_action": "Reply if you want the draft adapted into a final submission.",
        }
        prompt = (
            "Create a concise outreach packet for a GitHub bounty or issue opportunity. "
            "Return strict JSON with keys: delivery_channel, subject, message, call_to_action.\n"
            f"Task: {json.dumps(task_payload)}\n"
            f"Submission packet: {json.dumps(submission_packet)}"
        )
        try:
            response = self.model.invoke(prompt)
            content = response.content if isinstance(response.content, str) else "{}"
        except Exception:
            return fallback
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            fallback["message"] = content
            return fallback
        if not data.get("delivery_channel"):
            data["delivery_channel"] = fallback["delivery_channel"]
        if not data.get("subject"):
            data["subject"] = fallback["subject"]
        if not data.get("message"):
            data["message"] = fallback["message"]
        if not data.get("call_to_action"):
            data["call_to_action"] = fallback["call_to_action"]
        return data

    def generate_ipo_campaign_plan(self, task_payload: dict[str, Any]) -> dict[str, Any]:
        fallback = {
            "goal": f"Complete the required steps for {task_payload.get('title', 'IPO campaign')}.",
            "required_tasks": [
                "Open the campaign page and review requirements.",
                "Connect the required account or wallet.",
                "Complete social or platform actions in order.",
                "Collect proof links or screenshots.",
            ],
            "proof_items": [
                "Profile URL",
                "Task completion links",
                "Wallet address or account handle",
            ],
            "reward_model": "Points, whitelist access, or future reward allocation.",
            "execution_notes": "Use a checklist-driven flow and keep proof artifacts for every step.",
        }
        prompt = (
            "Create a campaign execution plan for collecting IPO-style rewards by completing required tasks. "
            "Return strict JSON with keys: goal, required_tasks, proof_items, reward_model, execution_notes.\n"
            f"Task: {json.dumps(task_payload)}"
        )
        try:
            response = self.model.invoke(prompt)
            content = response.content if isinstance(response.content, str) else "{}"
        except Exception:
            return fallback
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            fallback["execution_notes"] = content
            return fallback
        if not isinstance(data.get("required_tasks"), list):
            data["required_tasks"] = fallback["required_tasks"]
        if not isinstance(data.get("proof_items"), list):
            data["proof_items"] = fallback["proof_items"]
        if not data.get("goal"):
            data["goal"] = fallback["goal"]
        if not data.get("reward_model"):
            data["reward_model"] = fallback["reward_model"]
        if not data.get("execution_notes"):
            data["execution_notes"] = fallback["execution_notes"]
        return data
