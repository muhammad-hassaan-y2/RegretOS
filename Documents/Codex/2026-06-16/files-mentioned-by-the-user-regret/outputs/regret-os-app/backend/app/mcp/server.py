from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from app.db.session import SessionLocal
from app.mcp.memory_tools import MemoryTools

mcp = FastMCP("regret-os-memory")


def _serialize_model(row: Any) -> dict[str, Any] | None:
    if row is None:
        return None
    data: dict[str, Any] = {}
    for column in row.__table__.columns:
        value = getattr(row, column.name)
        data[column.name] = value.isoformat() if hasattr(value, "isoformat") else value
    return data


@mcp.tool()
def get_baseline(user_id: str) -> dict[str, Any] | None:
    """Fetch a user's structured baseline package."""
    with SessionLocal() as db:
        return _serialize_model(MemoryTools(db).get_baseline(user_id))


@mcp.tool()
def get_similar_decisions(user_id: str, embedding: list[float], limit: int = 5) -> list[dict[str, Any]]:
    """Retrieve pgvector/cosine-filtered similar decisions using the configured threshold."""
    with SessionLocal() as db:
        return MemoryTools(db).similar_decisions(user_id, embedding, limit)


@mcp.tool()
def update_rolling_baseline(user_id: str, window_days: int = 14) -> dict[str, Any] | None:
    """Update rolling baseline averages from recent daily signals."""
    with SessionLocal() as db:
        baseline = MemoryTools(db).update_rolling_baseline(user_id, window_days)
        db.commit()
        return _serialize_model(baseline)


@mcp.tool()
def record_governance(
    user_id: str,
    action_type: str,
    status: str,
    budget_limit: int,
    estimated_cost: int,
    approval_required: bool,
    approval_granted: bool,
    reason: str,
    metadata_payload: dict[str, Any],
) -> dict[str, Any] | None:
    """Record a Paperclip governance decision for an agent or memory action."""
    with SessionLocal() as db:
        row = MemoryTools(db).record_governance(
            user_id=user_id,
            action_type=action_type,
            status=status,
            budget_limit=budget_limit,
            estimated_cost=estimated_cost,
            approval_required=approval_required,
            approval_granted=approval_granted,
            reason=reason,
            metadata_payload=metadata_payload,
        )
        db.commit()
        return _serialize_model(row)


def run() -> None:
    mcp.run()


if __name__ == "__main__":
    run()
