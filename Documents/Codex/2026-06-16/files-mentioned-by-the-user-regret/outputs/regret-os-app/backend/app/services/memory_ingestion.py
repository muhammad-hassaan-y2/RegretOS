from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.memory.embeddings import embed_memory_attachment
from app.mcp.memory_tools import MemoryTools
from app.models.memory import MemoryAttachment
from app.schemas.memory import MemoryAttachmentCreate
from app.services.paperclip_governance import PaperclipGovernance


def ingest_memory_attachment(
    db: Session,
    user_id: str,
    payload: MemoryAttachmentCreate,
) -> MemoryAttachment:
    governance = PaperclipGovernance(db).check_attachment(
        user_id=user_id,
        content_text=payload.content_text,
        metadata={
            "title": payload.title,
            "source_type": payload.source_type,
            "metadata_keys": sorted(payload.source_metadata.keys()),
        },
    )
    if not governance.allowed:
        raise ValueError(governance.reason)

    embedding = embed_memory_attachment(payload.title, payload.content_text, payload.source_metadata)
    tools = MemoryTools(db)
    attachment = tools.save_memory_attachment(
        {
            "user_id": user_id,
            "title": payload.title,
            "source_type": payload.source_type,
            "content_text": payload.content_text,
            "source_metadata": payload.source_metadata,
            "embedding": embedding,
            "embedding_vector": embedding,
        }
    )
    tools.log_action(
        user_id=user_id,
        action="memory_attachment_ingested",
        detail="Paperclip-governed context was embedded and added to user memory.",
        input_factors={
            "title": payload.title,
            "source_type": payload.source_type,
            "content_length": len(payload.content_text),
            "metadata_keys": sorted(payload.source_metadata.keys()),
            "governance": governance.__dict__,
        },
        rules_used=[
            {"agent": "Paperclip Governance", "rule": "budget_checked_before_ingestion"},
            {"agent": "Context Agent", "rule": "attachment_embedded_for_vector_retrieval"},
        ],
        final_recommendation="Attachment is available for future Context Agent retrieval.",
    )
    return attachment


def payload_from_event(data: dict[str, Any]) -> MemoryAttachmentCreate:
    return MemoryAttachmentCreate(
        title=str(data.get("title") or "Untitled memory"),
        source_type=str(data.get("source_type") or data.get("source") or "paperclip"),
        content_text=str(data.get("content_text") or data.get("text") or data.get("body") or ""),
        source_metadata=dict(data.get("source_metadata") or data.get("metadata") or {}),
    )
