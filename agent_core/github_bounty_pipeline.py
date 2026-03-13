from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from services.github_service import GitHubService
from services.llm_service import LLMService


ARTIFACTS_DIR = Path("generated_artifacts/github_bounties")


class GitHubBountyPipeline:
    def __init__(self, llm_service: Optional[LLMService] = None) -> None:
        self.llm_service = llm_service or LLMService()
        ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    def is_bounty_candidate(self, task_payload: dict[str, Any]) -> bool:
        source = str(task_payload.get("source", "")).lower()
        title = str(task_payload.get("title", "")).lower()
        idea = str(task_payload.get("idea", "")).lower()
        return "github" in source or "bounty" in title or "github.com" in idea

    def build_submission_packet(self, task_payload: dict[str, Any]) -> dict[str, Any]:
        artifact = self.llm_service.generate_bounty_submission(task_payload)
        outreach = self.llm_service.generate_outreach_packet(task_payload, artifact)
        issue_target = GitHubService.parse_issue_url(str(task_payload.get("idea", "")))
        queue_status = "queued" if issue_target is not None else "manual_review"
        delivery_channel = outreach.get("delivery_channel", "github_issue_comment")
        if issue_target is None:
            delivery_channel = "manual_review"
        slug = (
            str(task_payload.get("title", "github-bounty"))
            .lower()
            .replace("/", "-")
            .replace(" ", "-")
            .replace(":", "")
        )[:80]
        created_at = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        filename = f"{created_at}-{slug or 'submission'}.md"
        path = ARTIFACTS_DIR / filename
        path.write_text(self._render_markdown(task_payload, artifact), encoding="utf-8")
        return {
            "pipeline": "github_bounty",
            "submission_status": "drafted",
            "queue_status": queue_status,
            "delivery_channel": delivery_channel,
            "artifact_path": str(path),
            "submission_packet": artifact,
            "outreach_packet": outreach,
        }

    @staticmethod
    def _render_markdown(task_payload: dict[str, Any], artifact: dict[str, Any]) -> str:
        sections = [
            f"# Submission Draft: {task_payload.get('title', 'GitHub Opportunity')}",
            "",
            f"- Source: {task_payload.get('source', 'unknown')}",
            f"- Platform: {task_payload.get('platform', 'GitHub')}",
            f"- Niche: {task_payload.get('niche', 'general')}",
            "",
            "## Issue / Opportunity",
            str(task_payload.get("idea", "")),
            "",
            "## Proposed Response",
            str(artifact.get("proposal", "")),
            "",
            "## Execution Plan",
            *[f"- {item}" for item in artifact.get("execution_plan", [])],
            "",
            "## Submission Checklist",
            *[f"- {item}" for item in artifact.get("submission_checklist", [])],
            "",
            "## Monetization Angle",
            str(artifact.get("monetization_angle", "")),
            "",
            "## Outreach Message",
            str(artifact.get("outreach_message", "")),
        ]
        return "\n".join(sections)
