from __future__ import annotations

import json
import urllib.request
from typing import Any

from app.core.config import settings


class InngestClient:
    """Small event sender used when INNGEST_EVENT_KEY is configured."""

    def __init__(self) -> None:
        self.event_key = settings.inngest_event_key
        self.base_url = settings.inngest_base_url.rstrip("/")

    def send_event(self, name: str, data: dict[str, Any]) -> bool:
        if not self.event_key:
            return False
        body = json.dumps({"name": name, "data": data}).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/e/{self.event_key}",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=8) as response:
                return 200 <= response.status < 300
        except Exception:
            return False


inngest_client = InngestClient()
