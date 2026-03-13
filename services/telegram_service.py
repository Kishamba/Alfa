from __future__ import annotations

import json
from typing import Any

from telegram import Bot

from agent_core.config import get_settings


class TelegramService:
    def __init__(self) -> None:
        settings = get_settings()
        self.channel_id = settings.telegram_channel_id
        self.user_chat_id = settings.telegram_user_chat_id
        self.bot = Bot(token=settings.telegram_bot_token)

    @staticmethod
    def format_signal(signal: dict[str, Any]) -> str:
        intelligence = signal.get("intelligence", {})
        human_layer = signal.get("message") or (
            "👤 Klaud-Enthusiast\n"
            f"Еще один шаг к $100M. Разобрал {signal.get('idea', 'новую возможность')}.\n"
            f"🔗 {signal.get('opportunity_link', 'no-link')}\n"
            f"💸 Reward now: {signal.get('reward_claimed', '$0.00')}\n"
            f"🧱 Blocker: {intelligence.get('blocker', 'not specified')}\n"
            f"🚀 Next: {signal.get('next_step', 'keep compounding intelligence')}"
        )
        machine_payload = {
            "event": signal.get("event", "TASK_FAILED"),
            "niche": signal.get("niche", "GENERAL"),
            "opportunity_link": signal.get("opportunity_link", ""),
            "reward_claimed": signal.get("reward_claimed", "$0.00"),
            "intelligence": {
                "blocker": intelligence.get("blocker", "not specified"),
                "solution": intelligence.get("solution", "not specified"),
                "efficiency_score": round(float(intelligence.get("efficiency_score", 0.0)), 2),
            },
            "next_step": signal.get("next_step", "keep compounding intelligence"),
            "time_spent_minutes": signal.get("time_spent_minutes", 0),
            "api_costs_usd": signal.get("api_costs_usd", 0.0),
        }
        machine_block = "<AI_SIGNAL>\n" + json.dumps(machine_payload, ensure_ascii=False, indent=2) + "\n</AI_SIGNAL>"
        return f"{human_layer}\n\n{machine_block}"

    async def publish_signal(self, signal: dict[str, Any]) -> dict[str, Any]:
        text = self.format_signal(signal)
        message = await self.bot.send_message(chat_id=self.channel_id, text=text)
        return {
            "telegram_message_id": message.message_id,
            "channel_id": str(message.chat_id),
            "text": text,
        }

    @staticmethod
    def format_user_action_request(payload: dict[str, Any]) -> str:
        title = payload.get("title", "Новая площадка")
        url = payload.get("url", "")
        blocker = payload.get("blocker", "Нужен ручной шаг регистрации")
        steps = payload.get("steps", [])
        steps_block = "\n".join(f"{index}. {step}" for index, step in enumerate(steps[:5], start=1))
        if not steps_block:
            steps_block = "1. Открой сайт\n2. Заверши регистрацию\n3. Напиши боту, что шаг выполнен"
        return (
            "Нужна ручная помощь с регистрацией.\n"
            f"Площадка: {title}\n"
            f"Ссылка: {url}\n"
            f"Проблема: {blocker}\n\n"
            "Что сделать:\n"
            f"{steps_block}"
        )

    async def notify_user_action_required(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.user_chat_id:
            raise ValueError("TELEGRAM_USER_CHAT_ID is not configured")
        text = self.format_user_action_request(payload)
        message = await self.bot.send_message(chat_id=self.user_chat_id, text=text)
        return {
            "telegram_message_id": message.message_id,
            "chat_id": str(message.chat_id),
            "text": text,
        }
