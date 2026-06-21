from __future__ import annotations

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from sqlalchemy import text

from app.api.routes import auth, memory, ops, paperclip, privacy, simulations, waitlist, workflows
from app.core.config import settings
from app.core.rate_limit import RateLimitMiddleware
from app.core.security_headers import SecurityHeadersMiddleware
from app.db.session import SessionLocal, init_db


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    if settings.auto_create_tables:
        init_db()
    yield


app = FastAPI(title="Regret OS API", version="1.0.0", lifespan=lifespan)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {
        "ok": True,
        "environment": settings.environment,
        "database_provider": "postgres" if settings.is_postgres else "sqlite",
        "ai_provider": settings.ai_provider,
        "ai_configured": bool(settings.gemini_api_key if settings.ai_provider == "gemini" else settings.openai_api_key),
        "auth": "jwt",
    }


@app.get("/ready")
def ready() -> dict:
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not ready.",
        ) from exc

    return {
        "ok": True,
        "database": "ready",
        "ai_provider": settings.ai_provider,
        "ai_configured": bool(settings.gemini_api_key if settings.ai_provider == "gemini" else settings.openai_api_key),
        "migrations": "managed-by-alembic" if not settings.auto_create_tables else "auto-create-enabled",
    }


app.include_router(auth.router)
app.include_router(waitlist.router)
app.include_router(workflows.router)
app.include_router(simulations.router)
app.include_router(memory.router)
app.include_router(privacy.router)
app.include_router(ops.router)
app.include_router(paperclip.router)


def run() -> None:
    port = int(os.getenv("PORT", "8000"))
    host = os.getenv("HOST", "127.0.0.1")
    uvicorn.run("app.main:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    run()
