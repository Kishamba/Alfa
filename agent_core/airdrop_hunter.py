"""
airdrop_hunter.py — Finds live airdrop/quest campaigns from multiple sources.

Sources:
  - DeFiLlama airdrops list (confirmed upcoming airdrops)
  - Galxe campaigns GraphQL
  - Layer3 quests API
  - Intract campaigns
  - Curated static list of high-signal projects

Returns normalized AirdropLead dicts for the service to process.
"""
from __future__ import annotations

import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Static curated list — high-quality projects worth always farming
# Updated periodically; agent will discover newer ones via live APIs
# ──────────────────────────────────────────────────────────────────────────────
CURATED_CAMPAIGNS: list[dict[str, Any]] = [
    {
        "name": "Galxe Loyalty Points",
        "platform": "galxe",
        "campaign_url": "https://app.galxe.com/quest",
        "project_name": "Galxe",
        "tier": "high",
        "harvest_token": "GAL",
        "tags": ["social", "onchain", "points"],
        "confidence": 0.85,
        "tasks": [
            {"id": "gal_follow", "name": "Follow Galxe on Twitter", "type": "follow", "done": False},
            {"id": "gal_discord", "name": "Join Galxe Discord", "type": "discord", "done": False},
            {"id": "gal_quest", "name": "Complete daily quests", "type": "onchain", "done": False},
        ],
    },
    {
        "name": "Layer3 XP Season",
        "platform": "layer3",
        "campaign_url": "https://layer3.xyz/quests",
        "project_name": "Layer3",
        "tier": "high",
        "harvest_token": "L3",
        "tags": ["defi", "quests", "points"],
        "confidence": 0.80,
        "tasks": [
            {"id": "l3_connect", "name": "Connect wallet", "type": "onchain", "done": False},
            {"id": "l3_quest", "name": "Complete featured quest", "type": "onchain", "done": False},
            {"id": "l3_twitter", "name": "Follow Layer3 on X", "type": "follow", "done": False},
        ],
    },
    {
        "name": "Intract Campaign Hub",
        "platform": "intract",
        "campaign_url": "https://www.intract.io/explore",
        "project_name": "Intract",
        "tier": "mid",
        "harvest_token": "XP",
        "tags": ["social", "points", "campaigns"],
        "confidence": 0.75,
        "tasks": [
            {"id": "int_signup", "name": "Sign up on Intract", "type": "register", "done": False},
            {"id": "int_campaign", "name": "Join active campaign", "type": "onchain", "done": False},
        ],
    },
    {
        "name": "Zealy Sprint",
        "platform": "zealy",
        "campaign_url": "https://zealy.io/explore",
        "project_name": "Zealy",
        "tier": "mid",
        "harvest_token": "XP",
        "tags": ["community", "social", "sprints"],
        "confidence": 0.72,
        "tasks": [
            {"id": "ze_join", "name": "Join community sprint", "type": "discord", "done": False},
            {"id": "ze_quest", "name": "Complete XP quests", "type": "social", "done": False},
        ],
    },
    {
        "name": "Arbitrum STIP Farms",
        "platform": "custom",
        "campaign_url": "https://arbitrum.io/stip-airdrop",
        "project_name": "Arbitrum",
        "tier": "high",
        "harvest_token": "ARB",
        "tags": ["defi", "liquidity", "incentives"],
        "confidence": 0.78,
        "tasks": [
            {"id": "arb_bridge", "name": "Bridge assets to Arbitrum", "type": "onchain", "done": False},
            {"id": "arb_swap", "name": "Swap on Arbitrum DEX", "type": "onchain", "done": False},
            {"id": "arb_lp", "name": "Provide liquidity", "type": "onchain", "done": False},
        ],
    },
    {
        "name": "zkSync Airdrop Farming",
        "platform": "custom",
        "campaign_url": "https://zksync.io",
        "project_name": "zkSync",
        "tier": "gem",
        "harvest_token": "ZK",
        "tags": ["l2", "zk", "bridge"],
        "confidence": 0.82,
        "tasks": [
            {"id": "zk_bridge", "name": "Bridge ETH to zkSync Era", "type": "onchain", "done": False},
            {"id": "zk_dex", "name": "Swap on SyncSwap", "type": "onchain", "done": False},
            {"id": "zk_nft", "name": "Mint free NFT on zkSync", "type": "onchain", "done": False},
        ],
    },
    {
        "name": "Scroll Airdrop",
        "platform": "custom",
        "campaign_url": "https://scroll.io",
        "project_name": "Scroll",
        "tier": "gem",
        "harvest_token": "SCR",
        "tags": ["l2", "zk", "bridge"],
        "confidence": 0.79,
        "tasks": [
            {"id": "scr_bridge", "name": "Bridge to Scroll", "type": "onchain", "done": False},
            {"id": "scr_swap", "name": "Swap on Scroll DEX", "type": "onchain", "done": False},
        ],
    },
    {
        "name": "Hyperliquid Points",
        "platform": "custom",
        "campaign_url": "https://app.hyperliquid.xyz",
        "project_name": "Hyperliquid",
        "tier": "gem",
        "harvest_token": "HYPE",
        "tags": ["perps", "trading", "points"],
        "confidence": 0.88,
        "tasks": [
            {"id": "hl_trade", "name": "Make 1 trade on Hyperliquid", "type": "onchain", "done": False},
            {"id": "hl_volume", "name": "Reach $1000 trading volume", "type": "onchain", "done": False},
        ],
    },
    {
        "name": "EigenLayer Restaking",
        "platform": "custom",
        "campaign_url": "https://app.eigenlayer.xyz",
        "project_name": "EigenLayer",
        "tier": "high",
        "harvest_token": "EIGEN",
        "tags": ["restaking", "ethereum", "avs"],
        "confidence": 0.83,
        "tasks": [
            {"id": "eigen_stake", "name": "Restake ETH or LST", "type": "onchain", "done": False},
            {"id": "eigen_avs", "name": "Delegate to AVS operator", "type": "onchain", "done": False},
        ],
    },
    {
        "name": "Berachain Testnet",
        "platform": "custom",
        "campaign_url": "https://bartio.berachain.com",
        "project_name": "Berachain",
        "tier": "gem",
        "harvest_token": "BERA",
        "tags": ["testnet", "defi", "novel"],
        "confidence": 0.86,
        "tasks": [
            {"id": "bera_faucet", "name": "Get testnet BERA from faucet", "type": "onchain", "done": False},
            {"id": "bera_swap", "name": "Swap on BEX", "type": "onchain", "done": False},
            {"id": "bera_lend", "name": "Lend on Bend (testnet)", "type": "onchain", "done": False},
        ],
    },
]


class AirdropHunter:
    """Finds new airdrop campaigns from live APIs and curated list."""

    def __init__(self) -> None:
        self._client = httpx.Client(
            timeout=12.0,
            headers={"User-Agent": "AIEnthusiastAgent/1.0 (+airdrop-hunter)"},
        )

    def _fetch_defillama_airdrops(self) -> list[dict[str, Any]]:
        """DeFiLlama tracks confirmed upcoming airdrops."""
        try:
            resp = self._client.get("https://api.llama.fi/airdrops")
            resp.raise_for_status()
            items = resp.json()
            results = []
            for item in (items if isinstance(items, list) else [])[:10]:
                name = item.get("name", "Unknown")
                results.append({
                    "name": f"{name} Airdrop",
                    "platform": "custom",
                    "campaign_url": item.get("twitter", item.get("website", "https://defillama.com/airdrops")),
                    "project_name": name,
                    "tier": "mid",
                    "harvest_token": item.get("symbol", ""),
                    "tags": ["defi", "airdrop"],
                    "confidence": 0.65,
                    "tasks": [
                        {"id": f"dl_{name.lower()[:8]}_interact", "name": f"Interact with {name} protocol", "type": "onchain", "done": False},
                        {"id": f"dl_{name.lower()[:8]}_follow", "name": f"Follow {name} on Twitter", "type": "follow", "done": False},
                    ],
                })
            return results
        except Exception as e:
            logger.debug("DeFiLlama fetch failed: %s", e)
            return []

    def _fetch_galxe_campaigns(self) -> list[dict[str, Any]]:
        """Galxe GraphQL — top trending campaigns."""
        query = """
        {
          campaigns(input: {first: 8, orderBy: PARTICIPANTS_DESC, status: Active}) {
            list {
              id
              name
              thumbnail
              space { name }
              tokenReward { tokenAddress }
            }
          }
        }
        """
        try:
            resp = self._client.post(
                "https://graphigo.prd.galaxy.eco/query",
                json={"query": query},
                timeout=10.0,
            )
            resp.raise_for_status()
            campaigns = resp.json().get("data", {}).get("campaigns", {}).get("list", [])
            results = []
            for c in campaigns:
                results.append({
                    "name": c.get("name", "Galxe Campaign"),
                    "platform": "galxe",
                    "campaign_url": f"https://app.galxe.com/quest/{c.get('id', '')}",
                    "project_name": (c.get("space") or {}).get("name", "Unknown"),
                    "tier": "mid",
                    "harvest_token": "GAL",
                    "tags": ["galxe", "points", "social"],
                    "confidence": 0.70,
                    "tasks": [
                        {"id": f"gx_{c.get('id','')}_complete", "name": f"Complete {c.get('name','campaign')}", "type": "onchain", "done": False},
                    ],
                })
            return results
        except Exception as e:
            logger.debug("Galxe fetch failed: %s", e)
            return []

    def hunt(self) -> list[dict[str, Any]]:
        """Return all discovered campaigns (curated + live)."""
        live: list[dict[str, Any]] = []
        live += self._fetch_defillama_airdrops()
        live += self._fetch_galxe_campaigns()

        # Deduplicate by name against curated
        curated_names = {c["name"].lower() for c in CURATED_CAMPAIGNS}
        new_live = [c for c in live if c["name"].lower() not in curated_names]

        all_campaigns = CURATED_CAMPAIGNS + new_live
        logger.info("[AirdropHunter] Found %d campaigns (%d live, %d curated)",
                    len(all_campaigns), len(new_live), len(CURATED_CAMPAIGNS))
        return all_campaigns


airdrop_hunter = AirdropHunter()
