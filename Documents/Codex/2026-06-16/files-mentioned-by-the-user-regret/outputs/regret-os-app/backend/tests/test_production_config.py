from __future__ import annotations

import os

import pytest

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-for-production-config-import")
os.environ.setdefault("DATABASE_URL", "sqlite:///./data/test_config_import.sqlite3")

from app.core.config import Settings


def _set_valid_production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@example.neon.tech/neondb?sslmode=require")
    monkeypatch.setenv("JWT_SECRET_KEY", "x" * 48)
    monkeypatch.setenv("CORS_ORIGINS", "https://regretos.example")
    monkeypatch.setenv("ALLOWED_HOSTS", "api.regretos.example")
    monkeypatch.setenv("AUTO_CREATE_TABLES", "false")
    monkeypatch.setenv("FRONTEND_URL", "https://regretos.example")
    monkeypatch.setenv("CRON_SECRET", "c" * 32)
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setenv("SMTP_HOST", "smtp.example")
    monkeypatch.setenv("SMTP_USERNAME", "mailer")
    monkeypatch.setenv("SMTP_PASSWORD", "secret")


def test_valid_production_settings(monkeypatch: pytest.MonkeyPatch):
    _set_valid_production(monkeypatch)
    settings = Settings()
    assert settings.environment == "production"
    assert settings.is_postgres is True
    assert settings.auto_create_tables is False


def test_production_rejects_sqlite(monkeypatch: pytest.MonkeyPatch):
    _set_valid_production(monkeypatch)
    monkeypatch.setenv("DATABASE_URL", "sqlite:///./data/prod.sqlite3")
    with pytest.raises(RuntimeError, match="SQLite is not allowed"):
        Settings()


def test_production_rejects_wildcard_hosts(monkeypatch: pytest.MonkeyPatch):
    _set_valid_production(monkeypatch)
    monkeypatch.setenv("ALLOWED_HOSTS", "*")
    with pytest.raises(RuntimeError, match="ALLOWED_HOSTS"):
        Settings()


def test_production_rejects_auto_create_tables(monkeypatch: pytest.MonkeyPatch):
    _set_valid_production(monkeypatch)
    monkeypatch.setenv("AUTO_CREATE_TABLES", "true")
    with pytest.raises(RuntimeError, match="AUTO_CREATE_TABLES"):
        Settings()


def test_production_requires_gemini_key(monkeypatch: pytest.MonkeyPatch):
    _set_valid_production(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("GOOGLE_API_KEY", "")
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        Settings()
