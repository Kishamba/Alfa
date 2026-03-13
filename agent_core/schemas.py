from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class OpportunityCreate(BaseModel):
    source: str
    niche: str
    platform: str
    title: str
    idea: str
    type: str = "opportunity"
    confidence: float = 0.0
    estimated_roi: float = 0.0
    estimated_payout: float = 0.0
    difficulty: str = "medium"
    status: str = "discovered"
    metadata_json: dict[str, Any] = Field(default_factory=dict)


class OpportunityRead(OpportunityCreate):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TaskCreate(BaseModel):
    opportunity_id: Optional[int] = None
    task_type: str
    status: str = "queued"
    input_payload: dict[str, Any] = Field(default_factory=dict)
    execution_logs: list[str] = Field(default_factory=list)
    result: dict[str, Any] = Field(default_factory=dict)
    revenue_generated: float = 0.0
    cost_incurred: float = 0.0


class TaskRead(TaskCreate):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ExperimentRead(BaseModel):
    id: int
    name: str
    channel: str
    status: str
    traffic: int
    conversions: int
    revenue: float
    notes: str
    metadata_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AgentActionRead(BaseModel):
    id: int
    action_type: str
    status: str
    message: str
    payload: dict[str, Any]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class RevenueLogRead(BaseModel):
    id: int
    source: str
    amount: float
    cost: float
    roi: float
    notes: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
