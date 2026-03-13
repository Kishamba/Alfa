from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from services.llm_service import LLMService


ARTIFACTS_DIR = Path("generated_artifacts/ipo_campaigns")


class IPOPipeline:
    def __init__(self, llm_service: Optional[LLMService] = None) -> None:
        self.llm_service = llm_service or LLMService()
        ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    def is_ipo_candidate(self, task_payload: dict[str, Any]) -> bool:
        haystack = " ".join(
            [
                str(task_payload.get("source", "")).lower(),
                str(task_payload.get("title", "")).lower(),
                str(task_payload.get("idea", "")).lower(),
                str(task_payload.get("platform", "")).lower(),
            ]
        )
        triggers = ["ipo", "quest", "points", "point", "airdrop", "testnet", "galxe", "zealy", "layer3", "taskon", "coinlist", "intract"]
        return any(trigger in haystack for trigger in triggers)

    def build_campaign_packet(self, task_payload: dict[str, Any]) -> dict[str, Any]:
        packet = self.llm_service.generate_ipo_campaign_plan(task_payload)
        target_url = self._resolve_target_url(task_payload, packet)
        slug = (
            str(task_payload.get("title", "ipo-campaign"))
            .lower()
            .replace("/", "-")
            .replace(" ", "-")
            .replace(":", "")
        )[:80]
        created_at = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        filename = f"{created_at}-{slug or 'campaign'}.md"
        path = ARTIFACTS_DIR / filename
        path.write_text(self._render_markdown(task_payload, packet), encoding="utf-8")
        return {
            "pipeline": "ipo_collector",
            "campaign_status": "planned",
            "artifact_path": str(path),
            "campaign_packet": packet,
            "target_url": target_url,
            "proof_items_collected": [],
            "reward_status": "pending",
            "reward_notes": "",
        }

    @staticmethod
    def _resolve_target_url(task_payload: dict[str, Any], packet: dict[str, Any]) -> str:
        hints = " ".join(
            [
                str(task_payload.get("idea", "")),
                str(task_payload.get("platform", "")),
                str(task_payload.get("source", "")),
                str(packet.get("execution_notes", "")),
            ]
        ).lower()
        if "galxe" in hints:
            return "https://galxe.com"
        if "zealy" in hints:
            return "https://zealy.io"
        if "layer3" in hints:
            return "https://layer3.xyz"
        if "taskon" in hints:
            return "https://taskon.xyz"
        if "coinlist" in hints:
            return "https://coinlist.co"
        if "intract" in hints:
            return "https://www.intract.io"
        return "https://example.com"

    @staticmethod
    def _render_markdown(task_payload: dict[str, Any], packet: dict[str, Any]) -> str:
        sections = [
            f"# IPO Campaign Plan: {task_payload.get('title', 'Campaign')}",
            "",
            f"- Source: {task_payload.get('source', 'unknown')}",
            f"- Platform: {task_payload.get('platform', 'web')}",
            "",
            "## Goal",
            str(packet.get("goal", "")),
            "",
            "## Required Tasks",
            *[f"- {item}" for item in packet.get("required_tasks", [])],
            "",
            "## Submission Proof",
            *[f"- {item}" for item in packet.get("proof_items", [])],
            "",
            "## Expected Reward",
            str(packet.get("reward_model", "")),
            "",
            "## Execution Notes",
            str(packet.get("execution_notes", "")),
        ]
        return "\n".join(sections)
