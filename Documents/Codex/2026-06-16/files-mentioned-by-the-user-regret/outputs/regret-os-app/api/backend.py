from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app as fastapi_app  # noqa: E402


class PrefixStripper:
    def __init__(self, app: Any, prefix: str) -> None:
        self.app = app
        self.prefix = prefix.rstrip("/")

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") == "http":
            path = scope.get("path", "")
            if path == self.prefix:
                scope = {**scope, "path": "/"}
            elif path.startswith(f"{self.prefix}/"):
                scope = {**scope, "path": path[len(self.prefix) :]}
        await self.app(scope, receive, send)


app = PrefixStripper(fastapi_app, "/api/backend")
