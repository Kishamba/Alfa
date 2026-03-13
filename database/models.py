from datetime import datetime
from typing import Any, Optional

from sqlalchemy import JSON, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database.db import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class Opportunity(TimestampMixin, Base):
    __tablename__ = "opportunities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source: Mapped[str] = mapped_column(String(120), index=True)
    niche: Mapped[str] = mapped_column(String(120))
    platform: Mapped[str] = mapped_column(String(120))
    title: Mapped[str] = mapped_column(String(255))
    idea: Mapped[str] = mapped_column(Text)
    type: Mapped[str] = mapped_column(String(64), default="opportunity")
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_roi: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_payout: Mapped[float] = mapped_column(Float, default=0.0)
    difficulty: Mapped[str] = mapped_column(String(64), default="medium")
    status: Mapped[str] = mapped_column(String(64), default="discovered")
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class Task(TimestampMixin, Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    opportunity_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    task_type: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(64), default="queued")
    input_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    execution_logs: Mapped[list[str]] = mapped_column(JSON, default=list)
    result: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    revenue_generated: Mapped[float] = mapped_column(Float, default=0.0)
    cost_incurred: Mapped[float] = mapped_column(Float, default=0.0)


class Experiment(TimestampMixin, Base):
    __tablename__ = "experiments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), unique=True)
    channel: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(64), default="active")
    traffic: Mapped[int] = mapped_column(Integer, default=0)
    conversions: Mapped[int] = mapped_column(Integer, default=0)
    revenue: Mapped[float] = mapped_column(Float, default=0.0)
    notes: Mapped[str] = mapped_column(Text, default="")
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class AgentAction(TimestampMixin, Base):
    __tablename__ = "agent_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    action_type: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(64), default="completed")
    message: Mapped[str] = mapped_column(Text)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class RevenueLog(TimestampMixin, Base):
    __tablename__ = "revenue_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source: Mapped[str] = mapped_column(String(120))
    amount: Mapped[float] = mapped_column(Float)
    cost: Mapped[float] = mapped_column(Float, default=0.0)
    roi: Mapped[float] = mapped_column(Float, default=0.0)
    notes: Mapped[str] = mapped_column(Text, default="")


class AirdropCampaign(TimestampMixin, Base):
    """
    Tracks every airdrop campaign the agent discovers, registers for, farms, and harvests.
    Status lifecycle:
      discovered → registered → farming → harvest_ready → harvested
                                        ↓
                                      expired / failed
    """
    __tablename__ = "airdrop_campaigns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Identity
    name: Mapped[str] = mapped_column(String(255), index=True)
    platform: Mapped[str] = mapped_column(String(64), index=True)   # galxe/zealy/layer3/intract/custom
    campaign_url: Mapped[str] = mapped_column(String(512))
    project_name: Mapped[str] = mapped_column(String(120), default="")

    # Wallet & accounts used
    wallet_address: Mapped[str] = mapped_column(String(128), default="")
    account_notes: Mapped[str] = mapped_column(Text, default="")     # email/username if registered

    # Lifecycle status
    status: Mapped[str] = mapped_column(String(64), default="discovered", index=True)
    # discovered | registered | farming | harvest_ready | harvested | expired | failed

    # Tasks tracking
    tasks_total: Mapped[int] = mapped_column(Integer, default=0)
    tasks_done: Mapped[int] = mapped_column(Integer, default=0)
    tasks_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    # Each task: {"id": "...", "name": "...", "type": "follow/discord/onchain/quiz", "done": bool, "proof": "..."}

    # Harvest info
    harvest_token: Mapped[str] = mapped_column(String(32), default="")
    harvest_amount_expected: Mapped[float] = mapped_column(Float, default=0.0)
    harvest_amount_received: Mapped[float] = mapped_column(Float, default=0.0)
    harvest_date_expected: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    harvest_tx_hash: Mapped[str] = mapped_column(String(128), default="")

    # Metadata
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    tier: Mapped[str] = mapped_column(String(32), default="low")  # low/mid/high/gem
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    notes: Mapped[str] = mapped_column(Text, default="")
    last_checked_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    raw_data: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
