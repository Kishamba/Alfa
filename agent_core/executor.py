from __future__ import annotations

from typing import Any, Optional

from agent_core.github_bounty_pipeline import GitHubBountyPipeline
from agent_core.ipo_pipeline import IPOPipeline
from services.llm_service import LLMService


class Executor:
    def __init__(self, llm_service: Optional[LLMService] = None) -> None:
        self.llm_service = llm_service or LLMService()
        self.github_bounty_pipeline = GitHubBountyPipeline(llm_service=self.llm_service)
        self.ipo_pipeline = IPOPipeline(llm_service=self.llm_service)

    def execute(self, task_payload: dict[str, Any]) -> dict[str, Any]:
        execution_logs = [
            "Received task for execution.",
            f"Task type: {task_payload.get('task_type', 'unknown')}",
            "Submitting payload to LLM for structured output.",
        ]
        result = self.llm_service.generate_execution_output(task_payload)
        if self.github_bounty_pipeline.is_bounty_candidate(task_payload):
            pipeline_result = self.github_bounty_pipeline.build_submission_packet(task_payload)
            result = {**result, **pipeline_result}
            execution_logs.append("Generated GitHub bounty submission packet.")
        elif self.ipo_pipeline.is_ipo_candidate(task_payload):
            pipeline_result = self.ipo_pipeline.build_campaign_packet(task_payload)
            result = {**result, **pipeline_result}
            execution_logs.append("Generated IPO campaign execution packet.")
        execution_logs.append("Execution complete.")
        return {
            "status": "completed",
            "execution_logs": execution_logs,
            "result": result,
        }
