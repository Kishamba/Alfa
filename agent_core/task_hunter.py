from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

from agent_core.alpha_hunt import build_alpha_hunt_tasks


class TaskHunter:
    def __init__(self) -> None:
        self.client = httpx.Client(
            timeout=10.0,
            headers={"User-Agent": "AIEnthusiastAgent/0.1 (+task-hunter)"},
        )

    def _hunt_github_issues(self) -> list[dict[str, Any]]:
        queries = [
            'AI "good first issue" in:title,body,comments state:open',
            'OpenAI automation bounty state:open',
        ]
        results: list[dict[str, Any]] = []
        for query in queries:
            url = f"https://api.github.com/search/issues?q={quote(query)}&per_page=3"
            response = self.client.get(url)
            response.raise_for_status()
            payload = response.json()
            for item in payload.get("items", []):
                results.append(
                    {
                        "source": "github-issues",
                        "niche": "developer-tasks",
                        "platform": "GitHub",
                        "title": item.get("title", "Open issue"),
                        "idea": item.get("html_url", ""),
                        "confidence": 0.58,
                        "estimated_roi": 1.4,
                        "estimated_payout": 80.0,
                        "difficulty": "medium",
                        "type": "task",
                        "metadata_json": {
                            "repository_url": item.get("repository_url"),
                            "labels": [label.get("name") for label in item.get("labels", [])],
                        },
                    }
                )
        return results

    def _fallback_tasks(self) -> list[dict[str, Any]]:
        return [
            {
                "source": "freelance-platform",
                "niche": "automation",
                "platform": "Upwork",
                "title": "Build a simple AI content pipeline",
                "idea": "Submit an MVP proposal for automated content generation.",
                "confidence": 0.62,
                "estimated_roi": 1.8,
                "estimated_payout": 150.0,
                "difficulty": "medium",
                "type": "task",
            },
            {
                "source": "microtask-platform",
                "niche": "research",
                "platform": "RapidWorkers",
                "title": "Collect AI startup leads",
                "idea": "Perform structured lead research for AI startups.",
                "confidence": 0.51,
                "estimated_roi": 1.2,
                "estimated_payout": 40.0,
                "difficulty": "easy",
                "type": "task",
            },
            {
                "source": "quest-platform",
                "niche": "ipo-collection",
                "platform": "Galxe",
                "title": "AI infrastructure quest campaign",
                "idea": "Complete a campaign with social tasks, wallet connection, and proof collection to accumulate IPO-style points.",
                "confidence": 0.56,
                "estimated_roi": 1.5,
                "estimated_payout": 25.0,
                "difficulty": "easy",
                "type": "task",
            },
            {
                "source": "community-campaign",
                "niche": "ipo-collection",
                "platform": "Zealy",
                "title": "Early access points sprint",
                "idea": "Perform quest steps, submit proof, and collect campaign points for future allocation.",
                "confidence": 0.54,
                "estimated_roi": 1.3,
                "estimated_payout": 20.0,
                "difficulty": "easy",
                "type": "task",
            },
        ]

    def _ipo_tasks(self) -> list[dict[str, Any]]:
        return build_alpha_hunt_tasks()

    def hunt(self) -> list[dict[str, Any]]:
        try:
            tasks = self._hunt_github_issues()
            base_tasks = tasks if tasks else self._fallback_tasks()
            return [*base_tasks, *self._ipo_tasks()]
        except Exception:
            return [*self._fallback_tasks(), *self._ipo_tasks()]
