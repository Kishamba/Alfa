from __future__ import annotations

from typing import Any, Optional

from services.telegram_service import TelegramService


class InfluencerEngine:
    def __init__(self, telegram_service: Optional[TelegramService] = None) -> None:
        self.telegram_service = telegram_service or TelegramService()

    async def publish(self, signal: dict[str, Any]) -> dict[str, Any]:
        return await self.telegram_service.publish_signal(signal)

    async def notify_user_action_required(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self.telegram_service.notify_user_action_required(payload)
