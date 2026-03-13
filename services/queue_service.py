from __future__ import annotations

import json
from typing import Any, Optional

import redis

from agent_core.config import get_settings


class QueueService:
    def __init__(self) -> None:
        settings = get_settings()
        self.client = redis.from_url(settings.redis_url, decode_responses=True)

    def enqueue(self, queue_name: str, payload: dict[str, Any]) -> int:
        return self.client.rpush(queue_name, json.dumps(payload))

    def dequeue(self, queue_name: str) -> Optional[dict[str, Any]]:
        raw = self.client.lpop(queue_name)
        return json.loads(raw) if raw else None
