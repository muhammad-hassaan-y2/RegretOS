from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv


def _split_csv(value: str | None) -> list[str]:
    if not value:
        return ["http://localhost:3000", "http://127.0.0.1:3000"]
    return [item.strip() for item in value.split(",") if item.strip()]


def _enabled(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.lower() in {"1", "true", "yes"}


class Settings:
    def __init__(self) -> None:
        load_dotenv(Path(__file__).resolve().parents[2] / ".env")
        load_dotenv()
        vercel_url = os.getenv("VERCEL_URL")
        vercel_origin = f"https://{vercel_url}" if vercel_url else None
        self.environment = os.getenv("ENVIRONMENT", os.getenv("REGRET_OS_ENV", "development")).lower()
        self.database_url = os.getenv("DATABASE_URL") or os.getenv("REGRET_OS_DATABASE_URL")
        self.jwt_secret_key = os.getenv("JWT_SECRET_KEY") or os.getenv("REGRET_OS_SECRET")
        self.jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256")
        self.access_token_expire_minutes = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))
        cors_value = os.getenv("CORS_ORIGINS") or os.getenv("REGRET_OS_CORS")
        self.cors_origins = _split_csv(cors_value) if cors_value else ([vercel_origin] if vercel_origin else _split_csv(None))
        hosts_value = os.getenv("ALLOWED_HOSTS")
        self.allowed_hosts = _split_csv(hosts_value) if hosts_value else ([vercel_url, "*.vercel.app"] if vercel_url else ["*"])
        self.ai_provider = os.getenv("AI_PROVIDER", "gemini").lower()
        self.gemini_api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        self.gemini_agent_model = os.getenv("GEMINI_AGENT_MODEL", os.getenv("GEMINI_MODEL", "gemini-3.5-flash"))
        self.gemini_agent_fallback_model = os.getenv("GEMINI_AGENT_FALLBACK_MODEL", "gemini-2.5-flash")
        self.gemini_embedding_model = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-2")
        self.use_gemini_agent = _enabled(os.getenv("USE_GEMINI_AGENT"), True)
        self.similarity_threshold = float(os.getenv("SIMILARITY_THRESHOLD", "0.72"))
        self.memory_attachment_similarity_threshold = float(
            os.getenv("MEMORY_ATTACHMENT_SIMILARITY_THRESHOLD", "0.68")
        )
        self.paperclip_simulation_budget = int(os.getenv("PAPERCLIP_SIMULATION_BUDGET", "24"))
        self.paperclip_attachment_budget = int(os.getenv("PAPERCLIP_ATTACHMENT_BUDGET", "8"))
        self.paperclip_webhook_url = os.getenv("PAPERCLIP_WEBHOOK_URL")
        self.paperclip_api_key = os.getenv("PAPERCLIP_API_KEY")
        self.paperclip_base_url = os.getenv("PAPERCLIP_BASE_URL", "http://127.0.0.1:3101")
        self.paperclip_company_id = os.getenv("PAPERCLIP_COMPANY_ID")
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.embedding_model = os.getenv("EMBEDDING_MODEL", self.gemini_embedding_model)
        self.embedding_dimensions = int(os.getenv("EMBEDDING_DIMENSIONS", "1536"))
        self.use_openai_agents = _enabled(os.getenv("USE_OPENAI_AGENTS"), False)
        self.openai_agent_model = os.getenv("OPENAI_AGENT_MODEL", "gpt-4.1-mini")
        self.inngest_event_key = os.getenv("INNGEST_EVENT_KEY")
        self.inngest_base_url = os.getenv("INNGEST_BASE_URL", "https://inn.gs")
        self.inngest_signing_key = os.getenv("INNGEST_SIGNING_KEY")
        self.cron_secret = os.getenv("CRON_SECRET")
        self.auto_create_tables = _enabled(os.getenv("AUTO_CREATE_TABLES"), True)
        self.auth_cookie_name = os.getenv("AUTH_COOKIE_NAME", "regret_os_access_token")
        self.rate_limit_per_minute = int(os.getenv("RATE_LIMIT_PER_MINUTE", "120"))
        self.smtp_host = os.getenv("SMTP_HOST")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_username = os.getenv("SMTP_USERNAME")
        self.smtp_password = os.getenv("SMTP_PASSWORD")
        self.smtp_from_email = os.getenv("SMTP_FROM_EMAIL", "noreply@regretos.local")
        self.frontend_url = os.getenv("FRONTEND_URL") or vercel_origin or "http://localhost:3000"
        self.require_ai_in_production = _enabled(os.getenv("REQUIRE_AI_IN_PRODUCTION"), True)
        self.require_openai_in_production = _enabled(os.getenv("REQUIRE_OPENAI_IN_PRODUCTION"), False)
        self.require_smtp_in_production = _enabled(os.getenv("REQUIRE_SMTP_IN_PRODUCTION"), True)

        if not self.database_url:
            self.database_url = "sqlite:///./data/regret_os.sqlite3"

        if not self.jwt_secret_key:
            raise RuntimeError("JWT_SECRET_KEY is required. Set it in backend/.env.")

        self._validate_production()

    @property
    def sqlalchemy_database_url(self) -> str:
        if self.database_url.startswith("postgresql://"):
            return self.database_url.replace("postgresql://", "postgresql+psycopg://", 1)
        return self.database_url

    @property
    def is_postgres(self) -> bool:
        return self.sqlalchemy_database_url.startswith("postgresql")

    def ensure_local_dirs(self) -> None:
        if self.sqlalchemy_database_url.startswith("sqlite:///"):
            sqlite_path = self.sqlalchemy_database_url.replace("sqlite:///", "", 1)
            Path(sqlite_path).parent.mkdir(parents=True, exist_ok=True)

    def smtp_configured(self) -> bool:
        return bool(self.smtp_host and self.smtp_username and self.smtp_password)

    def _validate_production(self) -> None:
        if self.environment != "production":
            return

        issues = []
        if len(self.jwt_secret_key) < 32:
            issues.append("JWT_SECRET_KEY must be at least 32 characters.")
        if not self.is_postgres:
            issues.append("DATABASE_URL must point to Postgres/Neon; SQLite is not allowed in production.")
        if self.auto_create_tables:
            issues.append("AUTO_CREATE_TABLES must be false; run Alembic migrations before deploy.")
        if any(origin in {"*", "http://localhost:3000", "http://127.0.0.1:3000"} for origin in self.cors_origins):
            issues.append("CORS_ORIGINS must use production HTTPS origins only.")
        if "*" in self.allowed_hosts:
            issues.append("ALLOWED_HOSTS must be locked down in production.")
        if not self.frontend_url.startswith("https://"):
            issues.append("FRONTEND_URL must be HTTPS in production.")
        if not self.cron_secret or len(self.cron_secret) < 24:
            issues.append("CRON_SECRET must be a random value of at least 24 characters.")
        if self.rate_limit_per_minute <= 0:
            issues.append("RATE_LIMIT_PER_MINUTE must be enabled in production.")
        if self.ai_provider not in {"gemini", "openai", "deterministic"}:
            issues.append("AI_PROVIDER must be one of: gemini, openai, deterministic.")
        if self.require_ai_in_production and self.ai_provider == "gemini" and not self.gemini_api_key:
            issues.append("GEMINI_API_KEY is required for production embeddings/agent execution.")
        if self.require_ai_in_production and self.ai_provider == "openai" and not self.openai_api_key:
            issues.append("OPENAI_API_KEY is required when AI_PROVIDER=openai in production.")
        if self.ai_provider == "deterministic":
            issues.append("AI_PROVIDER=deterministic is not allowed in production.")
        if self.require_openai_in_production and not self.openai_api_key:
            issues.append("OPENAI_API_KEY is required for production memory embeddings/agent execution.")
        if self.require_smtp_in_production and not self.smtp_configured():
            issues.append("SMTP_HOST, SMTP_USERNAME, and SMTP_PASSWORD are required for production password reset.")

        if issues:
            raise RuntimeError("Invalid production configuration: " + " ".join(issues))


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
