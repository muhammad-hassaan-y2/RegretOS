from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


class Settings:
    def __init__(self) -> None:
        self.environment = os.getenv("REGRET_OS_ENV", "development").lower()
        self.gemini_api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        self.model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
        self.fast_model = os.getenv("GEMINI_FAST_MODEL", self.model)
        self.secret = os.getenv("REGRET_OS_SECRET", "dev-regret-os-secret-change-me")
        self.database_url = os.getenv("REGRET_OS_DATABASE_URL") or os.getenv("DATABASE_URL")
        demo_default = "false" if self.environment == "production" else "true"
        self.demo_mode = os.getenv("REGRET_OS_DEMO_MODE", demo_default).lower() in {
            "1",
            "true",
            "yes",
        }
        if self.environment == "production" and self.secret == "dev-regret-os-secret-change-me":
            raise RuntimeError("REGRET_OS_SECRET must be set to a strong value in production.")
        self.db_path = Path(os.getenv("REGRET_OS_DB", "data/regret_os.sqlite3"))
        self.session_db_path = Path(
            os.getenv("REGRET_OS_SESSION_DB", "data/agent_sessions.sqlite3")
        )
        self.cors_origins = [
            origin.strip()
            for origin in os.getenv(
                "REGRET_OS_CORS",
                "http://localhost:3000,http://127.0.0.1:3000",
            ).split(",")
            if origin.strip()
        ]


settings = Settings()
