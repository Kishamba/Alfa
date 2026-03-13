from __future__ import annotations

import re
from typing import Any, Optional

import httpx

from agent_core.config import get_settings


ISSUE_URL_PATTERN = re.compile(r"https://github\.com/([^/]+)/([^/]+)/issues/(\d+)")


class GitHubService:
    def __init__(self) -> None:
        settings = get_settings()
        self.token = settings.github_token
        self.client = httpx.Client(
            timeout=20.0,
            headers={
                "User-Agent": "AIEnthusiastAgent/0.1 (+github-dispatch)",
                "Accept": "application/vnd.github+json",
                **({"Authorization": f"Bearer {self.token}"} if self.token else {}),
            },
        )

    @staticmethod
    def parse_issue_url(url: str) -> Optional[dict[str, str]]:
        match = ISSUE_URL_PATTERN.search(url)
        if not match:
            return None
        owner, repo, issue_number = match.groups()
        return {"owner": owner, "repo": repo, "issue_number": issue_number}

    def post_issue_comment(self, issue_url: str, message: str) -> dict[str, Any]:
        if not self.token:
            raise RuntimeError("GITHUB_TOKEN is not configured")
        parsed = self.parse_issue_url(issue_url)
        if parsed is None:
            raise RuntimeError("Task does not contain a valid GitHub issue URL")
        api_url = (
            f"https://api.github.com/repos/{parsed['owner']}/{parsed['repo']}"
            f"/issues/{parsed['issue_number']}/comments"
        )
        response = self.client.post(api_url, json={"body": message})
        response.raise_for_status()
        payload = response.json()
        return {
            "comment_url": payload.get("html_url"),
            "api_url": payload.get("url"),
            "issue_url": issue_url,
        }
