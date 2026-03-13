from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Any
from urllib.parse import quote

import httpx

from agent_core.alpha_hunt import build_alpha_hunt_opportunities


class OpportunityScanner:
    def __init__(self) -> None:
        self.client = httpx.Client(
            timeout=10.0,
            headers={"User-Agent": "AIEnthusiastAgent/0.1 (+opportunity-scanner)"},
        )

    def _scan_reddit_rss(self) -> list[dict[str, Any]]:
        sources = [
            ("artificial", "https://www.reddit.com/r/artificial/.rss"),
            ("OpenAI", "https://www.reddit.com/r/OpenAI/.rss"),
        ]
        opportunities: list[dict[str, Any]] = []
        for community, url in sources:
            response = self.client.get(url)
            response.raise_for_status()
            root = ET.fromstring(response.text)
            entries = root.findall("{http://www.w3.org/2005/Atom}entry")[:3]
            for entry in entries:
                title = entry.findtext("{http://www.w3.org/2005/Atom}title", default="AI discussion")
                link_el = entry.find("{http://www.w3.org/2005/Atom}link")
                link = link_el.attrib.get("href", "") if link_el is not None else ""
                opportunities.append(
                    {
                        "type": "opportunity",
                        "source": "Reddit",
                        "niche": "AI tools",
                        "platform": "Telegram",
                        "title": title,
                        "idea": f"Turn this discussion into a monetizable signal or content brief: {link}",
                        "confidence": 0.64,
                        "estimated_roi": 1.9,
                        "estimated_payout": 120.0,
                        "difficulty": "medium",
                        "metadata_json": {"community": community, "url": link},
                    }
                )
        return opportunities

    def _scan_github_repos(self) -> list[dict[str, Any]]:
        query = quote("AI tools stars:>200 pushed:>2025-01-01")
        url = f"https://api.github.com/search/repositories?q={query}&sort=updated&order=desc&per_page=4"
        response = self.client.get(url)
        response.raise_for_status()
        payload = response.json()
        opportunities: list[dict[str, Any]] = []
        for repo in payload.get("items", []):
            opportunities.append(
                {
                    "type": "opportunity",
                    "source": "GitHub",
                    "niche": "AI tools",
                    "platform": "Web",
                    "title": repo.get("full_name", "AI repo"),
                    "idea": f"Create review content, integration guides, or affiliate-style lead capture around {repo.get('html_url', '')}",
                    "confidence": 0.68,
                    "estimated_roi": 2.1,
                    "estimated_payout": 180.0,
                    "difficulty": "medium",
                    "metadata_json": {
                        "url": repo.get("html_url"),
                        "stars": repo.get("stargazers_count", 0),
                    },
                }
            )
        return opportunities

    def _fallback_opportunities(self) -> list[dict[str, Any]]:
        return [
            {
                "type": "opportunity",
                "source": "Reddit",
                "niche": "AI tools",
                "platform": "Telegram",
                "title": "AI tool review channel",
                "idea": "Launch a Telegram channel reviewing AI tools with affiliate links.",
                "confidence": 0.70,
                "estimated_roi": 2.4,
                "estimated_payout": 300.0,
                "difficulty": "medium",
                "metadata_json": {"community": "r/artificial"},
            },
            {
                "type": "opportunity",
                "source": "Product Hunt",
                "niche": "Developer productivity",
                "platform": "YouTube",
                "title": "Weekly AI launch recap",
                "idea": "Publish AI launch breakdowns and direct viewers to paid templates.",
                "confidence": 0.67,
                "estimated_roi": 2.0,
                "estimated_payout": 250.0,
                "difficulty": "medium",
                "metadata_json": {"product_category": "AI"},
            },
        ]

    def scan(self) -> list[dict[str, Any]]:
        try:
            scanned = self._scan_reddit_rss() + self._scan_github_repos() + build_alpha_hunt_opportunities()
            return scanned if scanned else self._fallback_opportunities()
        except Exception:
            return [*self._fallback_opportunities(), *build_alpha_hunt_opportunities()]
