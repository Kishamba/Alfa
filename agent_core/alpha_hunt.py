from __future__ import annotations

from typing import Any


ALPHA_HUNT_TARGETS: list[dict[str, Any]] = [
    {
        "source": "launchpad",
        "platform": "CoinList",
        "title": "CoinList token sale and early access watch",
        "registration_url": "https://coinlist.co/",
        "bounty_url": "https://coinlist.co/",
        "whitelisting_url": "https://coinlist.co/",
        "early_access_url": "https://coinlist.co/",
        "trust_score": 0.82,
        "estimated_roi": 3.2,
        "estimated_payout": 400.0,
        "difficulty": "medium",
        "required_actions": ["register account", "pass KYC", "join waitlist", "monitor sale window"],
    },
    {
        "source": "quest-platform",
        "platform": "Galxe",
        "title": "Galxe ecosystem quest and whitelist hunt",
        "registration_url": "https://galxe.com/",
        "bounty_url": "https://galxe.com/quest",
        "whitelisting_url": "https://galxe.com/quest",
        "early_access_url": "https://galxe.com/",
        "trust_score": 0.74,
        "estimated_roi": 2.4,
        "estimated_payout": 120.0,
        "difficulty": "easy",
        "required_actions": ["connect wallet", "complete social quests", "claim points", "join whitelist campaigns"],
    },
    {
        "source": "quest-platform",
        "platform": "Zealy",
        "title": "Zealy early access and ambassador quests",
        "registration_url": "https://zealy.io/",
        "bounty_url": "https://zealy.io/",
        "whitelisting_url": "https://zealy.io/",
        "early_access_url": "https://zealy.io/",
        "trust_score": 0.7,
        "estimated_roi": 2.1,
        "estimated_payout": 90.0,
        "difficulty": "easy",
        "required_actions": ["register", "join community", "complete social tasks", "submit proof"],
    },
    {
        "source": "quest-platform",
        "platform": "Layer3",
        "title": "Layer3 ecosystem drops and early access",
        "registration_url": "https://layer3.xyz/",
        "bounty_url": "https://layer3.xyz/quests",
        "whitelisting_url": "https://layer3.xyz/",
        "early_access_url": "https://layer3.xyz/",
        "trust_score": 0.71,
        "estimated_roi": 2.0,
        "estimated_payout": 85.0,
        "difficulty": "easy",
        "required_actions": ["connect wallet", "do quests", "verify socials", "track reward status"],
    },
    {
        "source": "quest-platform",
        "platform": "Intract",
        "title": "Intract campaign, whitelist, and bounty monitor",
        "registration_url": "https://www.intract.io/",
        "bounty_url": "https://www.intract.io/",
        "whitelisting_url": "https://www.intract.io/",
        "early_access_url": "https://www.intract.io/",
        "trust_score": 0.68,
        "estimated_roi": 1.9,
        "estimated_payout": 70.0,
        "difficulty": "easy",
        "required_actions": ["register", "connect wallet", "complete tasks", "watch reward snapshots"],
    },
    {
        "source": "quest-platform",
        "platform": "TaskOn",
        "title": "TaskOn bounty and early access forms",
        "registration_url": "https://taskon.xyz/",
        "bounty_url": "https://taskon.xyz/",
        "whitelisting_url": "https://taskon.xyz/",
        "early_access_url": "https://taskon.xyz/",
        "trust_score": 0.67,
        "estimated_roi": 1.8,
        "estimated_payout": 65.0,
        "difficulty": "easy",
        "required_actions": ["register", "follow and repost", "submit wallet", "complete quest checklist"],
    },
]


def list_alpha_hunt_targets() -> list[dict[str, Any]]:
    return [dict(item) for item in ALPHA_HUNT_TARGETS]


def get_alpha_hunt_target(platform: str) -> dict[str, Any] | None:
    normalized = platform.strip().lower()
    for item in ALPHA_HUNT_TARGETS:
        if item["platform"].strip().lower() == normalized:
            return dict(item)
    return None


def build_alpha_hunt_tasks() -> list[dict[str, Any]]:
    tasks: list[dict[str, Any]] = []
    for target in ALPHA_HUNT_TARGETS:
        tasks.append(
            {
                "source": target["source"],
                "niche": "ipo-collection",
                "platform": target["platform"],
                "title": f"Register and execute alpha flow on {target['platform']}",
                "idea": (
                    f"Open {target['registration_url']}, complete registration, "
                    f"work through bounty/whitelist/early access steps, and capture proof."
                ),
                "confidence": round(float(target["trust_score"]) - 0.08, 2),
                "estimated_roi": target["estimated_roi"],
                "estimated_payout": target["estimated_payout"],
                "difficulty": target["difficulty"],
                "type": "task",
                "metadata_json": {
                    "registration_url": target["registration_url"],
                    "bounty_url": target["bounty_url"],
                    "whitelisting_url": target["whitelisting_url"],
                    "early_access_url": target["early_access_url"],
                    "required_actions": target["required_actions"],
                    "trust_score": target["trust_score"],
                    "alpha_mode": True,
                },
            }
        )
    return tasks


def build_alpha_hunt_opportunities() -> list[dict[str, Any]]:
    opportunities: list[dict[str, Any]] = []
    for target in ALPHA_HUNT_TARGETS:
        opportunities.append(
            {
                "type": "opportunity",
                "source": target["source"],
                "niche": "ipo-collection",
                "platform": target["platform"],
                "title": target["title"],
                "idea": (
                    f"Target bounty, whitelisting, and early access routes on {target['platform']}: "
                    f"{target['bounty_url']}"
                ),
                "confidence": round(float(target["trust_score"]) - 0.02, 2),
                "estimated_roi": target["estimated_roi"],
                "estimated_payout": target["estimated_payout"],
                "difficulty": target["difficulty"],
                "metadata_json": {
                    "registration_url": target["registration_url"],
                    "bounty_url": target["bounty_url"],
                    "whitelisting_url": target["whitelisting_url"],
                    "early_access_url": target["early_access_url"],
                    "required_actions": target["required_actions"],
                    "trust_score": target["trust_score"],
                    "alpha_mode": True,
                },
            }
        )
    return opportunities
