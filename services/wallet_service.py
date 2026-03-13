"""
wallet_service.py — Wallet Balance & Revenue Tracker

Tracks balance changes across Solana and TON wallets.
Success condition: balance_after > balance_before (first dollar logic).

Supported backends:
  - Solana: via public Helius/RPC endpoint (no API key required for basic balance)
  - TON:    via toncenter.com public API
  - EVM:    via etherscan-compatible JSON-RPC

All calls are best-effort: if the RPC fails the service returns the last
known balance so the rest of the agent loop is not blocked.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal

import httpx

from agent_core.config import get_settings

logger = logging.getLogger(__name__)

WalletChain = Literal["solana", "ton", "evm", "unknown"]

_SOL_LAMPORTS = 1_000_000_000
_TON_NANOTONS = 1_000_000_000


@dataclass
class BalanceSnapshot:
    chain: WalletChain
    address: str
    balance: float          # in native token (SOL / TON / ETH / etc.)
    balance_usd: float      # best-effort USD estimate (0.0 if price unavailable)
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    raw: dict[str, Any] = field(default_factory=dict)


class WalletService:
    """
    Thin wrapper around public blockchain RPC endpoints.
    Detects wallet type from address format and routes accordingly.
    """

    SOL_RPC = "https://api.mainnet-beta.solana.com"
    TON_API = "https://toncenter.com/api/v2"
    ETH_RPC = "https://cloudflare-eth.com"

    def __init__(self) -> None:
        settings = get_settings()
        self.address = settings.wallet_address
        self.label = settings.wallet_label
        self._last_snapshot: BalanceSnapshot | None = None
        self._client = httpx.Client(timeout=10.0)

    # ------------------------------------------------------------------
    # Chain detection
    # ------------------------------------------------------------------

    @staticmethod
    def detect_chain(address: str) -> WalletChain:
        addr = address.strip()
        if not addr:
            return "unknown"
        # Solana: base58, 32–44 chars, starts with typical chars
        if 32 <= len(addr) <= 44 and not addr.startswith("0x") and not addr.startswith("EQ"):
            return "solana"
        # TON: base64url starting with EQ or UQ
        if addr.startswith(("EQ", "UQ")) and len(addr) in (48, 66):
            return "ton"
        # EVM: 0x prefixed, 42 chars
        if addr.startswith("0x") and len(addr) == 42:
            return "evm"
        return "unknown"

    # ------------------------------------------------------------------
    # Balance fetchers
    # ------------------------------------------------------------------

    def _get_sol_balance(self, address: str) -> BalanceSnapshot:
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "getBalance",
            "params": [address],
        }
        resp = self._client.post(self.SOL_RPC, json=payload)
        resp.raise_for_status()
        data = resp.json()
        lamports = data.get("result", {}).get("value", 0)
        sol_balance = lamports / _SOL_LAMPORTS
        return BalanceSnapshot(
            chain="solana",
            address=address,
            balance=round(sol_balance, 6),
            balance_usd=0.0,
            raw=data,
        )

    def _get_ton_balance(self, address: str) -> BalanceSnapshot:
        resp = self._client.get(
            f"{self.TON_API}/getAddressBalance",
            params={"address": address},
        )
        resp.raise_for_status()
        data = resp.json()
        nanotons = int(data.get("result", 0))
        ton_balance = nanotons / _TON_NANOTONS
        return BalanceSnapshot(
            chain="ton",
            address=address,
            balance=round(ton_balance, 6),
            balance_usd=0.0,
            raw=data,
        )

    def _get_evm_balance(self, address: str) -> BalanceSnapshot:
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "eth_getBalance",
            "params": [address, "latest"],
        }
        resp = self._client.post(self.ETH_RPC, json=payload)
        resp.raise_for_status()
        data = resp.json()
        wei = int(data.get("result", "0x0"), 16)
        eth_balance = wei / 1e18
        return BalanceSnapshot(
            chain="evm",
            address=address,
            balance=round(eth_balance, 8),
            balance_usd=0.0,
            raw=data,
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_balance(self, address: str | None = None) -> BalanceSnapshot:
        """
        Fetch current balance for the configured (or provided) address.
        Returns last known snapshot on error.
        """
        addr = (address or self.address).strip()
        if not addr:
            return BalanceSnapshot(
                chain="unknown",
                address="",
                balance=0.0,
                balance_usd=0.0,
            )

        chain = self.detect_chain(addr)
        try:
            if chain == "solana":
                snapshot = self._get_sol_balance(addr)
            elif chain == "ton":
                snapshot = self._get_ton_balance(addr)
            elif chain == "evm":
                snapshot = self._get_evm_balance(addr)
            else:
                snapshot = BalanceSnapshot(chain="unknown", address=addr, balance=0.0, balance_usd=0.0)

            self._last_snapshot = snapshot
            return snapshot
        except Exception as exc:
            logger.warning("[WalletService] Balance fetch failed for %s (%s): %s", addr, chain, exc)
            if self._last_snapshot:
                return self._last_snapshot
            return BalanceSnapshot(chain=chain, address=addr, balance=0.0, balance_usd=0.0)

    def check_revenue(self, baseline: BalanceSnapshot) -> dict[str, Any]:
        """
        Compare current balance against a baseline snapshot.
        Returns a structured revenue check result.

        Success = balance_after > balance_before  (first dollar logic from ТЗ)
        """
        current = self.get_balance(baseline.address)
        delta = current.balance - baseline.balance
        success = delta > 0

        return {
            "success": success,
            "chain": current.chain,
            "address": current.address,
            "balance_before": baseline.balance,
            "balance_after": current.balance,
            "delta": round(delta, 8),
            "delta_usd": 0.0,
            "timestamp": current.timestamp,
        }

    def snapshot(self) -> dict[str, Any]:
        """Return the last known balance as a plain dict for API responses."""
        if self._last_snapshot is None:
            snap = self.get_balance()
        else:
            snap = self._last_snapshot
        return {
            "chain": snap.chain,
            "address": snap.address,
            "label": self.label,
            "balance": snap.balance,
            "balance_usd": snap.balance_usd,
            "timestamp": snap.timestamp,
        }


# Singleton
wallet_service = WalletService()
