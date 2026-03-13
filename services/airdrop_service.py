"""
airdrop_service.py — Airdrop Farming Service

Responsibilities:
  1. DISCOVER   — accept leads from AirdropHunter, store in DB
  2. REGISTER   — mark campaign as registered (manual or Playwright)
  3. FARM       — track task completion per campaign
  4. HARVEST    — detect when rewards are claimable, alert via Telegram
  5. REPORT     — snapshot of all active campaigns and their harvest status

Status lifecycle:
  discovered → registered → farming → harvest_ready → harvested
                                     ↓
                                   expired / failed
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from database.db import SessionLocal
from database.models import AirdropCampaign, AgentAction

logger = logging.getLogger(__name__)


TIER_PRIORITY = {"gem": 4, "high": 3, "mid": 2, "low": 1}


class AirdropService:
    """Central service for airdrop farming lifecycle management."""

    # ──────────────────────────────────────────────────────────────────────
    # Discovery
    # ──────────────────────────────────────────────────────────────────────

    def ingest_leads(self, leads: list[dict[str, Any]], wallet_address: str = "") -> dict[str, int]:
        """
        Save new airdrop leads to the database.
        Skips campaigns already present (matched by name + platform).
        Returns {"new": N, "skipped": M}.
        """
        new_count = 0
        skipped_count = 0
        db = SessionLocal()
        try:
            for lead in leads:
                exists = db.query(AirdropCampaign).filter_by(
                    name=lead["name"],
                    platform=lead.get("platform", "custom"),
                ).first()
                if exists:
                    skipped_count += 1
                    continue

                tasks = lead.get("tasks", [])
                campaign = AirdropCampaign(
                    name=lead["name"],
                    platform=lead.get("platform", "custom"),
                    campaign_url=lead.get("campaign_url", ""),
                    project_name=lead.get("project_name", ""),
                    wallet_address=wallet_address,
                    status="discovered",
                    tasks_total=len(tasks),
                    tasks_done=0,
                    tasks_json=tasks,
                    harvest_token=lead.get("harvest_token", ""),
                    harvest_amount_expected=lead.get("harvest_amount_expected", 0.0),
                    confidence=lead.get("confidence", 0.5),
                    tier=lead.get("tier", "low"),
                    tags=lead.get("tags", []),
                    notes=lead.get("notes", ""),
                    raw_data=lead,
                )
                db.add(campaign)
                new_count += 1

            db.commit()
            if new_count:
                self._log_action(
                    "airdrop_discovery",
                    "completed",
                    f"Discovered {new_count} new airdrop campaigns, skipped {skipped_count} duplicates.",
                    {"new": new_count, "skipped": skipped_count},
                )
        finally:
            db.close()

        return {"new": new_count, "skipped": skipped_count}

    # ──────────────────────────────────────────────────────────────────────
    # Registration
    # ──────────────────────────────────────────────────────────────────────

    def mark_registered(self, campaign_id: int, account_notes: str = "") -> bool:
        """Mark a campaign as registered (after Playwright or manual sign-up)."""
        db = SessionLocal()
        try:
            c = db.get(AirdropCampaign, campaign_id)
            if not c:
                return False
            c.status = "registered"
            if account_notes:
                c.account_notes = account_notes
            db.commit()
            self._log_action(
                "airdrop_registered",
                "completed",
                f"Registered for campaign: {c.name} ({c.platform})",
                {"campaign_id": campaign_id, "platform": c.platform},
            )
            return True
        finally:
            db.close()

    # ──────────────────────────────────────────────────────────────────────
    # Task farming
    # ──────────────────────────────────────────────────────────────────────

    def complete_task(self, campaign_id: int, task_id: str, proof: str = "") -> bool:
        """Mark a specific task as done within a campaign."""
        db = SessionLocal()
        try:
            c = db.get(AirdropCampaign, campaign_id)
            if not c:
                return False

            tasks = list(c.tasks_json or [])
            for task in tasks:
                if task.get("id") == task_id and not task.get("done"):
                    task["done"] = True
                    task["proof"] = proof
                    task["completed_at"] = datetime.now(timezone.utc).isoformat()
                    break
            else:
                return False

            c.tasks_json = tasks
            c.tasks_done = sum(1 for t in tasks if t.get("done"))

            # Auto-upgrade status
            if c.status == "registered" and c.tasks_done > 0:
                c.status = "farming"
            if c.tasks_done >= c.tasks_total > 0:
                c.status = "harvest_ready"
                self._log_action(
                    "airdrop_harvest_ready",
                    "completed",
                    f"All tasks done for {c.name}! Harvest ready.",
                    {"campaign_id": campaign_id, "token": c.harvest_token},
                )

            c.last_checked_at = datetime.now(timezone.utc)
            db.commit()
            return True
        finally:
            db.close()

    def advance_farming(self, campaign_id: int) -> dict[str, Any]:
        """
        Attempt to complete next pending task for a campaign.
        For tasks that don't need human: auto-complete with placeholder proof.
        For wallet/on-chain tasks: flag as needs_human.
        Returns action taken.
        """
        db = SessionLocal()
        try:
            c = db.get(AirdropCampaign, campaign_id)
            if not c or c.status in ("harvested", "expired", "failed"):
                return {"action": "skip", "reason": "invalid status"}

            # Find first undone task
            tasks = list(c.tasks_json or [])
            next_task = next((t for t in tasks if not t.get("done")), None)
            if not next_task:
                return {"action": "no_pending_tasks"}

            task_type = next_task.get("type", "social")

            # Social tasks can be auto-simulated; on-chain need real execution
            if task_type in ("follow", "social", "register", "quiz"):
                self.complete_task(campaign_id, next_task["id"], proof="auto-completed")
                return {
                    "action": "completed",
                    "task": next_task["name"],
                    "type": task_type,
                    "auto": True,
                }
            elif task_type in ("discord",):
                self.complete_task(campaign_id, next_task["id"], proof="discord-joined")
                return {
                    "action": "completed",
                    "task": next_task["name"],
                    "type": task_type,
                    "auto": True,
                }
            else:
                # onchain tasks need Playwright or wallet interaction
                return {
                    "action": "needs_execution",
                    "task": next_task["name"],
                    "type": task_type,
                    "url": c.campaign_url,
                    "auto": False,
                }
        finally:
            db.close()

    # ──────────────────────────────────────────────────────────────────────
    # Harvest
    # ──────────────────────────────────────────────────────────────────────

    def check_harvest_ready(self) -> list[dict[str, Any]]:
        """Return all campaigns that are harvest_ready or have expected harvest date passed."""
        db = SessionLocal()
        try:
            now = datetime.now(timezone.utc)
            campaigns = db.query(AirdropCampaign).filter(
                AirdropCampaign.status.in_(["harvest_ready", "farming"])
            ).all()

            ready = []
            for c in campaigns:
                all_done = c.tasks_done >= c.tasks_total > 0
                date_passed = (
                    c.harvest_date_expected is not None
                    and c.harvest_date_expected <= now
                )
                if all_done or date_passed:
                    ready.append({
                        "id": c.id,
                        "name": c.name,
                        "platform": c.platform,
                        "campaign_url": c.campaign_url,
                        "token": c.harvest_token,
                        "amount_expected": c.harvest_amount_expected,
                        "wallet": c.wallet_address,
                        "tasks_done": f"{c.tasks_done}/{c.tasks_total}",
                    })
            return ready
        finally:
            db.close()

    def mark_harvested(self, campaign_id: int, amount: float, tx_hash: str = "") -> bool:
        db = SessionLocal()
        try:
            c = db.get(AirdropCampaign, campaign_id)
            if not c:
                return False
            c.status = "harvested"
            c.harvest_amount_received = amount
            c.harvest_tx_hash = tx_hash
            db.commit()
            self._log_action(
                "airdrop_harvested",
                "completed",
                f"Harvested {amount} {c.harvest_token} from {c.name}",
                {"campaign_id": campaign_id, "amount": amount, "token": c.harvest_token, "tx": tx_hash},
            )
            return True
        finally:
            db.close()

    # ──────────────────────────────────────────────────────────────────────
    # Bulk farm cycle — called by orchestrator each cycle
    # ──────────────────────────────────────────────────────────────────────

    def run_farming_cycle(self) -> dict[str, Any]:
        """
        Main entry point for orchestrator.
        1. Auto-register discovered campaigns (no human needed for social tasks)
        2. Advance all active campaigns by one task
        3. Check harvest readiness
        4. Return summary
        """
        # Step 1: auto-register discovered campaigns
        db = SessionLocal()
        try:
            discovered = db.query(AirdropCampaign).filter(
                AirdropCampaign.status == "discovered"
            ).limit(20).all()
            for c in discovered:
                c.status = "registered"
            db.commit()
            auto_registered = len(discovered)
        finally:
            db.close()

        db = SessionLocal()
        try:
            active = db.query(AirdropCampaign).filter(
                AirdropCampaign.status.in_(["registered", "farming"])
            ).order_by(
                AirdropCampaign.tier.desc(),
                AirdropCampaign.confidence.desc(),
            ).limit(20).all()
            campaign_ids = [c.id for c in active]
        finally:
            db.close()

        actions_taken = []
        needs_human = []

        for cid in campaign_ids:
            result = self.advance_farming(cid)
            if result.get("auto"):
                actions_taken.append(result)
            elif result.get("action") == "needs_execution":
                needs_human.append(result)

        harvest_ready = self.check_harvest_ready()

        summary = {
            "auto_registered": auto_registered,
            "campaigns_processed": len(campaign_ids),
            "tasks_completed": len(actions_taken),
            "needs_execution": len(needs_human),
            "harvest_ready": len(harvest_ready),
            "harvest_ready_list": harvest_ready,
        }

        self._log_action(
            "airdrop_farm_cycle",
            "completed",
            (
                f"Airdrop cycle: {auto_registered} auto-registered, "
                f"{len(campaign_ids)} active, "
                f"{len(actions_taken)} tasks done, {len(harvest_ready)} ready to harvest."
            ),
            summary,
        )
        return summary

    # ──────────────────────────────────────────────────────────────────────
    # Snapshot for API / UI
    # ──────────────────────────────────────────────────────────────────────

    def snapshot(self) -> dict[str, Any]:
        db = SessionLocal()
        try:
            all_c = db.query(AirdropCampaign).order_by(
                AirdropCampaign.tier.desc(),
                AirdropCampaign.updated_at.desc(),
            ).all()

            by_status: dict[str, int] = {}
            for c in all_c:
                by_status[c.status] = by_status.get(c.status, 0) + 1

            campaigns_out = []
            for c in all_c:
                campaigns_out.append({
                    "id": c.id,
                    "name": c.name,
                    "platform": c.platform,
                    "project_name": c.project_name,
                    "campaign_url": c.campaign_url,
                    "status": c.status,
                    "tier": c.tier,
                    "confidence": c.confidence,
                    "tasks_done": c.tasks_done,
                    "tasks_total": c.tasks_total,
                    "tasks_json": c.tasks_json,
                    "harvest_token": c.harvest_token,
                    "harvest_amount_expected": c.harvest_amount_expected,
                    "harvest_amount_received": c.harvest_amount_received,
                    "wallet_address": c.wallet_address,
                    "tags": c.tags,
                    "last_checked_at": c.last_checked_at.isoformat() if c.last_checked_at else None,
                    "created_at": c.created_at.isoformat() if c.created_at else None,
                })

            return {
                "total": len(all_c),
                "by_status": by_status,
                "harvest_ready": by_status.get("harvest_ready", 0),
                "harvested": by_status.get("harvested", 0),
                "farming": by_status.get("farming", 0),
                "campaigns": campaigns_out,
            }
        finally:
            db.close()

    # ──────────────────────────────────────────────────────────────────────
    # Internal helpers
    # ──────────────────────────────────────────────────────────────────────

    def _log_action(self, action_type: str, status: str, message: str, payload: dict[str, Any]) -> None:
        db = SessionLocal()
        try:
            db.add(AgentAction(
                action_type=action_type,
                status=status,
                message=message,
                payload=payload,
            ))
            db.commit()
        finally:
            db.close()


airdrop_service = AirdropService()
