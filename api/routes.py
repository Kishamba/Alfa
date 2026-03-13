from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from agent_core.a2a import build_node_manifest, build_signal_payload
from agent_core.agent_orchestrator import agent_orchestrator
from agent_core.airdrop_hunter import airdrop_hunter
from agent_core.alpha_hunt import get_alpha_hunt_target, list_alpha_hunt_targets
from agent_core.ipo_pipeline import IPOPipeline
from agent_core.agent_registry import agent_registry
from agent_core.config import get_settings
from agent_core.influencer_engine import InfluencerEngine
from agent_core.runtime_monitor import runtime_monitor
from agent_core.schemas import OpportunityCreate, OpportunityRead, TaskCreate, TaskRead
from agent_core.supervisor import supervisor
from agent_core.workflow import agent_graph, get_graph_definition
from database.db import get_db
from services.browser_service import BrowserService
from services.github_service import GitHubService
from services.wallet_service import wallet_service
from services.airdrop_service import airdrop_service
from database.models import AgentAction, AirdropCampaign, Experiment, Opportunity, RevenueLog, Task


router = APIRouter()
influencer_engine = InfluencerEngine()
settings = get_settings()
github_service = GitHubService()
browser_service = BrowserService()
ipo_pipeline_service = IPOPipeline()


def summarize_manual_blocker(raw_blocker: str) -> str:
    lowered = raw_blocker.lower()
    if "w3m-modal" in lowered or "wallet connect error" in lowered:
        return "Сайт уперся в ручное подтверждение кошелька через Web3/MetaMask."
    if "log in" in lowered or "sign in" in lowered:
        return "Нужен ручной вход или завершение регистрации на площадке."
    if "connect" in lowered and "wallet" in lowered:
        return "Нужно вручную подключить кошелек к площадке."
    if "forbidden" in lowered:
        return "Платформа отклонила автоматический доступ, нужен ручной вход."
    first_line = raw_blocker.splitlines()[0].strip()
    return first_line[:220] if first_line else "Automation stopped at a manual registration step."


def build_user_registration_request(row: Task, runner_result: dict[str, Any]) -> dict[str, Any] | None:
    browser_run = runner_result or {}
    quest_detail = browser_run.get("quest_detail") or {}
    platform_login_attempt = browser_run.get("platform_login_attempt") or {}
    task_action_attempt = browser_run.get("task_action_attempt") or {}
    blocker_text = " ".join(
        [
            str(quest_detail.get("detail_blockers", [])),
            str(platform_login_attempt.get("details", "")),
            str(task_action_attempt.get("details", "")),
        ]
    ).lower()
    if not any(token in blocker_text for token in ["log in", "wallet", "connect", "registration", "w3m-modal"]):
        return None

    url = (
        quest_detail.get("detail_url")
        or browser_run.get("campaign_selection", {}).get("url")
        or row.result.get("target_url")
        or row.input_payload.get("idea")
        or ""
    )
    blocker = (
        task_action_attempt.get("details")
        or platform_login_attempt.get("details")
        or "Automation stopped at a manual registration step."
    )
    steps = [
        "Открой ссылку и заверши регистрацию или вход на платформе.",
        "Подключи нужный кошелек или профиль, если сайт это просит.",
        "Если появится подтверждение Web3/MetaMask, одобри его.",
        "После успешного входа напиши в чат, что регистрация завершена.",
    ]
    return {
        "title": row.input_payload.get("title", "IPO / quest platform"),
        "url": str(url),
        "blocker": summarize_manual_blocker(str(blocker)),
        "steps": steps,
    }


@router.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/agents")
def list_agents() -> list[dict[str, Any]]:
    return agent_registry.list_agents()


@router.get("/a2a/manifest")
def get_a2a_manifest() -> dict[str, Any]:
    return build_node_manifest()


@router.get("/graph")
def get_agent_graph() -> dict[str, Any]:
    return get_graph_definition()


@router.get("/alpha-hunt/targets")
def get_alpha_hunt_targets() -> list[dict[str, Any]]:
    return list_alpha_hunt_targets()


@router.post("/alpha-hunt/targets/{platform}/activate")
def activate_alpha_hunt_target(platform: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    target = get_alpha_hunt_target(platform)
    if target is None:
        raise HTTPException(status_code=404, detail="Alpha hunt target not found")

    payload = {
        "task_type": "alpha_hunt_registration",
        "title": target["title"],
        "idea": (
            f"Register on {target['platform']}, inspect bounty/whitelist/early access routes, "
            f"and perform the first safe registration or social steps."
        ),
        "source": target["source"],
        "platform": target["platform"],
        "niche": "ipo-collection",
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
    pipeline_result = ipo_pipeline_service.build_campaign_packet(
        {
            "title": payload["title"],
            "idea": target["registration_url"],
            "source": payload["source"],
            "platform": payload["platform"],
            "metadata_json": payload["metadata_json"],
        }
    )
    task = Task(
        task_type=payload["task_type"],
        status="completed",
        input_payload={
            "title": payload["title"],
            "idea": target["registration_url"],
            "source": payload["source"],
            "platform": payload["platform"],
            "metadata_json": payload["metadata_json"],
        },
        execution_logs=[
            "Alpha hunt target activated.",
            f"Platform: {target['platform']}",
            "IPO campaign execution packet created.",
        ],
        result={
            **pipeline_result,
            "target_url": target["registration_url"],
            "alpha_target": target,
            "projected_revenue": target["estimated_payout"],
        },
        revenue_generated=0.0,
        cost_incurred=5.0,
    )
    db.add(task)
    db.add(
        AgentAction(
            action_type="alpha_hunt_activate",
            status="completed",
            message=f"Activated alpha hunt target {target['platform']}",
            payload={"platform": target["platform"], "registration_url": target["registration_url"]},
        )
    )
    db.commit()
    db.refresh(task)
    return {
        "task_id": task.id,
        "platform": target["platform"],
        "registration_url": target["registration_url"],
        "campaign_status": task.result.get("campaign_status", "planned"),
    }


@router.get("/supervisor")
def get_supervisor_state() -> dict[str, Any]:
    return supervisor.snapshot()


@router.get("/runtime")
def get_runtime_state() -> dict[str, Any]:
    return runtime_monitor.snapshot()


@router.post("/supervisor/start")
def start_supervisor() -> dict[str, Any]:
    return {"started": supervisor.start(), "state": supervisor.snapshot()}


@router.post("/supervisor/stop")
async def stop_supervisor() -> dict[str, Any]:
    return {"stopped": await supervisor.stop(), "state": supervisor.snapshot()}


@router.get("/dashboard")
def get_dashboard(db: Session = Depends(get_db)) -> dict[str, Any]:
    daily_earnings = db.scalar(select(func.coalesce(func.sum(RevenueLog.amount), 0.0))) or 0.0
    total_cost = db.scalar(select(func.coalesce(func.sum(RevenueLog.cost), 0.0))) or 0.0
    avg_roi = db.scalar(select(func.coalesce(func.avg(RevenueLog.roi), 0.0))) or 0.0

    active_tasks = db.scalars(
        select(Task).where(Task.status.in_(["queued", "running"])).order_by(desc(Task.created_at)).limit(5)
    ).all()
    recent_actions = db.scalars(select(AgentAction).order_by(desc(AgentAction.created_at)).limit(10)).all()

    return {
        "agent_status": "autonomous" if supervisor.enabled else "manual",
        "daily_earnings": round(float(daily_earnings), 2),
        "roi_metrics": {"average_roi": round(float(avg_roi), 2), "total_cost": round(float(total_cost), 2)},
        "supervisor": supervisor.snapshot(),
        "runtime": runtime_monitor.snapshot(),
        "graph": get_graph_definition(),
        "active_tasks": [TaskRead.model_validate(task).model_dump() for task in active_tasks],
        "recent_actions": [
            {
                "id": action.id,
                "action_type": action.action_type,
                "status": action.status,
                "message": action.message,
                "created_at": action.created_at.isoformat(),
            }
            for action in recent_actions
        ],
    }


@router.get("/opportunities", response_model=list[OpportunityRead])
def list_opportunities(db: Session = Depends(get_db)) -> list[Opportunity]:
    return db.scalars(select(Opportunity).order_by(desc(Opportunity.created_at))).all()


@router.post("/opportunities", response_model=OpportunityRead)
def create_opportunity(payload: OpportunityCreate, db: Session = Depends(get_db)) -> Opportunity:
    item = Opportunity(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.post("/opportunities/{opportunity_id}/approve")
def approve_opportunity(opportunity_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    item = db.get(Opportunity, opportunity_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    item.status = "approved"
    db.add(AgentAction(action_type="approve_opportunity", status="completed", message=f"Approved {item.title}", payload={"opportunity_id": item.id}))
    db.commit()
    return {"status": "approved"}


@router.post("/opportunities/{opportunity_id}/reject")
def reject_opportunity(opportunity_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    item = db.get(Opportunity, opportunity_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    item.status = "rejected"
    db.add(AgentAction(action_type="reject_opportunity", status="completed", message=f"Rejected {item.title}", payload={"opportunity_id": item.id}))
    db.commit()
    return {"status": "rejected"}


@router.get("/tasks", response_model=list[TaskRead])
def list_tasks(db: Session = Depends(get_db)) -> list[Task]:
    return db.scalars(select(Task).order_by(desc(Task.created_at))).all()


@router.get("/bounties")
def list_bounty_packets(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(Task).order_by(desc(Task.created_at))).all()
    packets = []
    for row in rows:
        if row.result.get("pipeline") == "github_bounty":
            packets.append(
                {
                    "id": row.id,
                    "title": row.input_payload.get("title"),
                    "source": row.input_payload.get("source"),
                    "status": row.result.get("submission_status", "drafted"),
                    "queue_status": row.result.get("queue_status", "queued"),
                    "delivery_channel": row.result.get("delivery_channel"),
                    "artifact_path": row.result.get("artifact_path"),
                    "proposal": row.result.get("submission_packet", {}).get("proposal"),
                    "outreach_message": row.result.get("outreach_packet", {}).get("message"),
                    "created_at": row.created_at.isoformat(),
                }
            )
    return packets


@router.get("/ipo-campaigns")
def list_ipo_campaigns(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(Task).order_by(desc(Task.created_at))).all()
    campaigns = []
    for row in rows:
        if row.result.get("pipeline") == "ipo_collector":
            campaigns.append(
                {
                    "id": row.id,
                    "title": row.input_payload.get("title"),
                    "source": row.input_payload.get("source"),
                    "status": row.result.get("campaign_status", "planned"),
                    "artifact_path": row.result.get("artifact_path"),
                    "goal": row.result.get("campaign_packet", {}).get("goal"),
                    "reward_model": row.result.get("campaign_packet", {}).get("reward_model"),
                    "proof_items_collected": row.result.get("proof_items_collected", []),
                    "reward_status": row.result.get("reward_status", "pending"),
                    "reward_notes": row.result.get("reward_notes", ""),
                    "target_url": row.result.get("target_url"),
                    "browser_run": row.result.get("browser_run"),
                    "user_action_request": row.result.get("user_action_request"),
                    "user_notification": row.result.get("user_notification"),
                    "created_at": row.created_at.isoformat(),
                }
            )
    return campaigns


def update_ipo_campaign_status(
    db: Session,
    task_id: int,
    status: str,
    proof_items: Optional[list[str]] = None,
    reward_notes: str = "",
    reward_status: Optional[str] = None,
) -> dict[str, Any]:
    row = db.get(Task, task_id)
    if row is None or row.result.get("pipeline") != "ipo_collector":
        raise HTTPException(status_code=404, detail="IPO campaign not found")
    updated_result = {
        **row.result,
        "campaign_status": status,
        "proof_items_collected": proof_items if proof_items is not None else row.result.get("proof_items_collected", []),
        "reward_notes": reward_notes or row.result.get("reward_notes", ""),
        "reward_status": reward_status or row.result.get("reward_status", "pending"),
    }
    row.result = updated_result
    db.add(
        AgentAction(
            action_type="ipo_campaign_update",
            status="completed",
            message=f"IPO campaign {task_id} moved to {status}",
            payload={"task_id": task_id, "campaign_status": status, "reward_status": updated_result["reward_status"]},
        )
    )
    db.commit()
    return {
        "task_id": task_id,
        "campaign_status": updated_result["campaign_status"],
        "proof_items_collected": updated_result["proof_items_collected"],
        "reward_status": updated_result["reward_status"],
        "reward_notes": updated_result["reward_notes"],
    }


@router.post("/ipo-campaigns/{task_id}/start")
def start_ipo_campaign(task_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    return update_ipo_campaign_status(db, task_id, "in_progress")


@router.post("/ipo-campaigns/{task_id}/submit")
def submit_ipo_campaign(task_id: int, payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    proof_items = payload.get("proof_items_collected", [])
    if not isinstance(proof_items, list):
        raise HTTPException(status_code=400, detail="proof_items_collected must be a list")
    return update_ipo_campaign_status(
        db,
        task_id,
        "submitted",
        proof_items=proof_items,
        reward_notes=str(payload.get("reward_notes", "")),
    )


@router.post("/ipo-campaigns/{task_id}/reward")
def reward_ipo_campaign(task_id: int, payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    reward_notes = str(payload.get("reward_notes", "Reward received"))
    amount = float(payload.get("amount", 0.0))
    source = str(payload.get("source", "ipo_campaign"))
    if amount > 0:
        db.add(
            RevenueLog(
                source=source,
                amount=amount,
                cost=0.0,
                roi=amount,
                notes=reward_notes,
            )
        )
    return update_ipo_campaign_status(
        db,
        task_id,
        "rewarded",
        reward_notes=reward_notes,
        reward_status="received",
    )


@router.post("/ipo-campaigns/{task_id}/run-browser")
async def run_ipo_browser(task_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    row = db.get(Task, task_id)
    if row is None or row.result.get("pipeline") != "ipo_collector":
        raise HTTPException(status_code=404, detail="IPO campaign not found")

    packet = row.result.get("campaign_packet", {})
    target_url = browser_service.resolve_ipo_target_url(
        primary=row.result.get("target_url") or row.input_payload.get("idea"),
        platform=row.input_payload.get("platform"),
        source=row.input_payload.get("source"),
        execution_notes=packet.get("execution_notes"),
    )
    runner_result = await run_in_threadpool(
        browser_service.run_ipo_campaign,
        campaign_title=str(row.input_payload.get("title", "IPO Campaign")),
        url=target_url,
        required_tasks=packet.get("required_tasks", []),
        wallet_address=settings.wallet_address,
        wallet_label=settings.wallet_label,
        live_mode=settings.quest_live_mode,
        storage_state_path=settings.playwright_storage_state_path,
        user_data_dir=settings.playwright_user_data_dir,
    )
    row.result = {
        **row.result,
        "campaign_status": "in_progress",
        "target_url": target_url,
        "browser_run": runner_result,
    }
    user_action_request = build_user_registration_request(row, runner_result)
    user_notification = None
    if user_action_request is not None:
        try:
            user_notification = await influencer_engine.notify_user_action_required(user_action_request)
            row.result = {
                **row.result,
                "campaign_status": "awaiting_user_action",
                "target_url": target_url,
                "browser_run": runner_result,
                "user_action_request": user_action_request,
                "user_notification": user_notification,
            }
            db.add(
                AgentAction(
                    action_type="telegram_user_action_request",
                    status="completed",
                    message=f"Requested manual registration help for IPO campaign {task_id}",
                    payload={"task_id": task_id, **user_action_request, "notification": user_notification},
                )
            )
        except Exception as exc:
            db.add(
                AgentAction(
                    action_type="telegram_user_action_request",
                    status="failed",
                    message=f"Failed to request manual registration help for IPO campaign {task_id}: {exc}",
                    payload={"task_id": task_id, **user_action_request, "error": str(exc)},
                )
            )
    db.add(
        AgentAction(
            action_type="ipo_browser_run",
            status="completed" if runner_result.get("runner_status") == "completed" else "failed",
            message=f"Browser runner executed for IPO campaign {task_id}",
            payload={"task_id": task_id, **runner_result},
        )
    )
    db.commit()
    return {
        "task_id": task_id,
        "campaign_status": row.result.get("campaign_status", "in_progress"),
        "browser_run": runner_result,
        "user_action_request": user_action_request,
        "user_notification": user_notification,
    }


@router.post("/ipo-campaigns/{task_id}/notify-user")
async def notify_user_for_ipo_campaign(task_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    row = db.get(Task, task_id)
    if row is None or row.result.get("pipeline") != "ipo_collector":
        raise HTTPException(status_code=404, detail="IPO campaign not found")
    request_payload = build_user_registration_request(row, row.result.get("browser_run") or {})
    if request_payload is None:
        raise HTTPException(status_code=400, detail="No manual registration blocker detected for this campaign")
    try:
        notification = await influencer_engine.notify_user_action_required(request_payload)
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=(
                "Telegram bot cannot message this user yet. Open the bot in Telegram and send /start, "
                f"then retry. Original error: {exc}"
            ),
        ) from exc
    row.result = {**row.result, "user_action_request": request_payload, "user_notification": notification}
    db.add(
        AgentAction(
            action_type="telegram_user_action_request",
            status="completed",
            message=f"Sent manual registration instructions for IPO campaign {task_id}",
            payload={"task_id": task_id, **request_payload, "notification": notification},
        )
    )
    db.commit()
    return {"task_id": task_id, "user_action_request": request_payload, "user_notification": notification}


@router.get("/outreach-queue")
def list_outreach_queue(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(Task).order_by(desc(Task.created_at))).all()
    queue = []
    for row in rows:
        if row.result.get("pipeline") == "github_bounty":
            queue.append(
                {
                    "task_id": row.id,
                    "title": row.input_payload.get("title"),
                    "queue_status": row.result.get("queue_status", "queued"),
                    "delivery_channel": row.result.get("delivery_channel"),
                    "subject": row.result.get("outreach_packet", {}).get("subject"),
                    "message": row.result.get("outreach_packet", {}).get("message"),
                    "call_to_action": row.result.get("outreach_packet", {}).get("call_to_action"),
                    "artifact_path": row.result.get("artifact_path"),
                    "created_at": row.created_at.isoformat(),
                }
            )
    return queue


@router.post("/outreach-queue/{task_id}/mark-ready")
def mark_outreach_ready(task_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    row = db.get(Task, task_id)
    if row is None or row.result.get("pipeline") != "github_bounty":
        raise HTTPException(status_code=404, detail="Outreach packet not found")
    if row.result.get("delivery_channel") != "github_issue_comment":
        raise HTTPException(status_code=400, detail="This packet requires manual review and cannot be auto-dispatched")
    row.result = {**row.result, "queue_status": "ready_to_send"}
    db.add(
        AgentAction(
            action_type="outreach_queue_update",
            status="completed",
            message=f"Marked outreach packet {task_id} as ready_to_send",
            payload={"task_id": task_id, "queue_status": "ready_to_send"},
        )
    )
    db.commit()
    return {"task_id": task_id, "queue_status": "ready_to_send"}


def dispatch_outreach_packets(db: Session, include_queued: bool = False) -> list[dict[str, Any]]:
    allowed_statuses = ["ready_to_send", "queued"] if include_queued else ["ready_to_send"]
    rows = db.scalars(select(Task).order_by(desc(Task.created_at))).all()
    dispatched: list[dict[str, Any]] = []
    processed = 0
    for row in rows:
        if processed >= settings.github_dispatch_rate_limit:
            break
        if row.result.get("pipeline") != "github_bounty":
            continue
        if row.result.get("queue_status") not in allowed_statuses:
            continue
        if row.result.get("dispatch_result", {}).get("comment_url"):
            continue

        outreach_packet = row.result.get("outreach_packet", {})
        issue_url = str(row.input_payload.get("idea", ""))
        message = "\n\n".join(
            [
                outreach_packet.get("message", ""),
                outreach_packet.get("call_to_action", ""),
            ]
        ).strip()
        try:
            dispatch_result = github_service.post_issue_comment(issue_url, message)
            row.result = {
                **row.result,
                "queue_status": "sent",
                "dispatch_result": dispatch_result,
            }
            db.add(
                AgentAction(
                    action_type="github_outreach_dispatch",
                    status="completed",
                    message=f"Dispatched outreach for task {row.id}",
                    payload={"task_id": row.id, **dispatch_result},
                )
            )
            dispatched.append({"task_id": row.id, "status": "sent", **dispatch_result})
        except Exception as exc:
            row.result = {
                **row.result,
                "queue_status": "failed",
                "dispatch_error": str(exc),
            }
            db.add(
                AgentAction(
                    action_type="github_outreach_dispatch",
                    status="failed",
                    message=f"Dispatch failed for task {row.id}: {exc}",
                    payload={"task_id": row.id, "error": str(exc)},
                )
            )
            dispatched.append({"task_id": row.id, "status": "failed", "error": str(exc)})
        processed += 1

    db.commit()
    return dispatched


@router.post("/outreach-queue/dispatch-ready")
def dispatch_ready_outreach(db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"results": dispatch_outreach_packets(db, include_queued=False)}


@router.post("/tasks", response_model=TaskRead)
def create_task(payload: TaskCreate, db: Session = Depends(get_db)) -> Task:
    item = Task(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/experiments")
def list_experiments(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(Experiment).order_by(desc(Experiment.created_at))).all()
    return [
        {
            "id": row.id,
            "name": row.name,
            "channel": row.channel,
            "status": row.status,
            "traffic": row.traffic,
            "conversions": row.conversions,
            "revenue": row.revenue,
            "notes": row.notes,
        }
        for row in rows
    ]


@router.get("/logs")
def list_logs(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(AgentAction).order_by(desc(AgentAction.created_at)).limit(50)).all()
    return [
        {
            "id": row.id,
            "action_type": row.action_type,
            "status": row.status,
            "message": row.message,
            "payload": row.payload,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]


@router.get("/influencer-feed")
def influencer_feed(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(AgentAction).where(AgentAction.action_type == "telegram_post").order_by(desc(AgentAction.created_at))
    ).all()
    return [
        {
            "id": row.id,
            "status": row.status,
            "message": row.message,
            "payload": row.payload,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]


async def persist_agent_result(result: dict[str, Any], db: Session) -> dict[str, Any]:
    for item in result.get("selected_opportunities", []):
        db.add(
            Opportunity(
                source=item["source"],
                niche=item["niche"],
                platform=item["platform"],
                title=item["title"],
                idea=item["idea"],
                type=item.get("type", "opportunity"),
                confidence=item.get("evaluation", {}).get("score", item.get("confidence", 0.0)),
                estimated_roi=item.get("evaluation", {}).get("estimated_roi", item.get("estimated_roi", 0.0)),
                estimated_payout=item.get("evaluation", {}).get(
                    "estimated_payout", item.get("estimated_payout", 0.0)
                ),
                difficulty=item.get("evaluation", {}).get("difficulty", item.get("difficulty", "medium")),
                status="selected",
                metadata_json=item.get("metadata_json", {}),
            )
        )

    for task in result.get("executed_tasks", []):
        db.add(
            Task(
                task_type=task["task_type"],
                status=task["status"],
                input_payload={"title": task["title"], "idea": task["idea"], "source": task["source"]},
                execution_logs=task["execution_logs"],
                result={**task["result"], "projected_revenue": task.get("projected_revenue", 0.0)},
                revenue_generated=task["revenue_generated"],
                cost_incurred=task["cost_incurred"],
            )
        )
        if task["revenue_generated"] > 0:
            db.add(
                RevenueLog(
                    source=task["source"],
                    amount=task["revenue_generated"],
                    cost=task["cost_incurred"],
                    roi=(task["revenue_generated"] - task["cost_incurred"]) / max(task["cost_incurred"], 1.0),
                    notes=task["title"],
                )
            )

    for item in result.get("selected_opportunities", []):
        experiment_name = f"{item['platform']} - {item['title']}"
        existing = db.scalar(select(Experiment).where(Experiment.name == experiment_name))
        if existing is None:
            db.add(
                Experiment(
                    name=experiment_name,
                    channel=item["platform"],
                    status="active",
                    traffic=0,
                    conversions=0,
                    revenue=item.get("evaluation", {}).get(
                        "estimated_payout", item.get("estimated_payout", 0.0)
                    ),
                    notes=item["idea"],
                    metadata_json=item.get("metadata_json", {}),
                )
            )

    db.add(
        AgentAction(
            action_type="agent_cycle",
            status="completed",
            message=result["report"]["message"],
            payload=result,
        )
    )

    try:
        publish_result = await influencer_engine.publish(build_signal_payload(result["report"]))
        db.add(
            AgentAction(
                action_type="telegram_post",
                status="completed",
                message=publish_result["text"],
                payload=publish_result,
            )
        )
    except Exception as exc:
        db.add(
            AgentAction(
                action_type="telegram_post",
                status="failed",
                message=f"Telegram publish failed: {exc}",
                payload=result["report"],
            )
        )

    db.commit()
    if settings.github_auto_dispatch_enabled:
        dispatch_outreach_packets(db, include_queued=True)
    return result


@router.post("/agent/run")
async def run_agent_cycle(db: Session = Depends(get_db)) -> dict[str, Any]:
    result = agent_graph.invoke({})
    return await persist_agent_result(result, db)


@router.post("/agent/run-local")
async def run_agent_cycle_local(db: Session = Depends(get_db)) -> dict[str, Any]:
    result = await supervisor.run_once()
    return await persist_agent_result(result, db)


# ---------------------------------------------------------------------------
# Orchestrator (Alpha Mode) endpoints
# ---------------------------------------------------------------------------

@router.get("/orchestrator")
def get_orchestrator_state() -> dict[str, Any]:
    return agent_orchestrator.snapshot()


@router.post("/orchestrator/start")
async def start_orchestrator() -> dict[str, Any]:
    return {"started": agent_orchestrator.start(), "state": agent_orchestrator.snapshot()}


@router.post("/orchestrator/stop")
async def stop_orchestrator() -> dict[str, Any]:
    return {"stopped": await agent_orchestrator.stop(), "state": agent_orchestrator.snapshot()}


@router.post("/orchestrator/run-once")
async def orchestrator_run_once(db: Session = Depends(get_db)) -> dict[str, Any]:
    result = await agent_orchestrator.run_once()
    return await persist_agent_result(result, db)


# ---------------------------------------------------------------------------
# Wallet endpoints
# ---------------------------------------------------------------------------

@router.get("/wallet")
def get_wallet_balance() -> dict[str, Any]:
    return wallet_service.snapshot()


@router.post("/wallet/check-revenue")
def check_wallet_revenue() -> dict[str, Any]:
    baseline = wallet_service.get_balance()
    return wallet_service.check_revenue(baseline)


# ---------------------------------------------------------------------------
# A2A inbox / outbox
# ---------------------------------------------------------------------------

@router.post("/a2a/inbox")
def receive_a2a_signal(payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    """
    Receive a machine-readable signal from another A2A node.
    The payload must contain an <AI_SIGNAL> block or structured JSON.
    """
    db.add(
        AgentAction(
            action_type="a2a_signal_received",
            status="received",
            message=f"Received A2A signal: {payload.get('event', 'UNKNOWN')} from {payload.get('node_id', 'unknown')}",
            payload=payload,
        )
    )
    db.commit()
    return {
        "status": "received",
        "node_id": "ai-enthusiast-agent",
        "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
    }


@router.get("/a2a/outbox")
def get_a2a_outbox(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """Return the last 50 AI signals published by this node."""
    rows = db.scalars(
        select(AgentAction)
        .where(AgentAction.action_type == "telegram_post")
        .order_by(desc(AgentAction.created_at))
        .limit(50)
    ).all()
    return [
        {
            "id": row.id,
            "event": row.payload.get("event", "UNKNOWN"),
            "niche": row.payload.get("niche", "GENERAL"),
            "opportunity_link": row.payload.get("opportunity_link", ""),
            "reward_claimed": row.payload.get("reward_claimed", "$0.00"),
            "confidence": row.payload.get("confidence", 0.0),
            "timestamp": row.created_at.isoformat(),
            "raw_signal": row.payload,
        }
        for row in rows
    ]


@router.get("/a2a/inbox")
def get_a2a_inbox(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """Return received signals from peer agents."""
    rows = db.scalars(
        select(AgentAction)
        .where(AgentAction.action_type == "a2a_signal_received")
        .order_by(desc(AgentAction.created_at))
        .limit(50)
    ).all()
    return [
        {
            "id": row.id,
            "status": row.status,
            "message": row.message,
            "payload": row.payload,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]


# ---------------------------------------------------------------------------
# Airdrop Farming endpoints
# ---------------------------------------------------------------------------

@router.get("/airdrops")
def get_airdrops() -> dict[str, Any]:
    """Full snapshot of all airdrop campaigns."""
    return airdrop_service.snapshot()


@router.post("/airdrops/hunt")
async def hunt_airdrops() -> dict[str, Any]:
    """Trigger a fresh hunt and ingest discovered campaigns."""
    settings = get_settings()
    leads = await run_in_threadpool(airdrop_hunter.hunt)
    result = airdrop_service.ingest_leads(leads, wallet_address=settings.wallet_address)
    return {**result, "total_leads_found": len(leads)}


@router.post("/airdrops/farm-cycle")
async def run_airdrop_farm_cycle() -> dict[str, Any]:
    """Advance all active campaigns by one farming step."""
    return await run_in_threadpool(airdrop_service.run_farming_cycle)


@router.post("/airdrops/{campaign_id}/register")
def register_campaign(campaign_id: int, account_notes: str = "") -> dict[str, Any]:
    ok = airdrop_service.mark_registered(campaign_id, account_notes)
    return {"ok": ok, "campaign_id": campaign_id}


@router.post("/airdrops/{campaign_id}/task/{task_id}/complete")
def complete_airdrop_task(campaign_id: int, task_id: str, proof: str = "") -> dict[str, Any]:
    ok = airdrop_service.complete_task(campaign_id, task_id, proof)
    return {"ok": ok, "campaign_id": campaign_id, "task_id": task_id}


@router.post("/airdrops/{campaign_id}/harvest")
def harvest_airdrop(campaign_id: int, amount: float = 0.0, tx_hash: str = "") -> dict[str, Any]:
    ok = airdrop_service.mark_harvested(campaign_id, amount, tx_hash)
    return {"ok": ok, "campaign_id": campaign_id, "amount": amount}


@router.get("/airdrops/harvest-ready")
def get_harvest_ready() -> list[dict[str, Any]]:
    """Campaigns where all tasks are done and rewards are claimable."""
    return airdrop_service.check_harvest_ready()
