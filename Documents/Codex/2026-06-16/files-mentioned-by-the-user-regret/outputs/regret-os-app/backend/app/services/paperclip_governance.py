from __future__ import annotations

from dataclasses import dataclass
import json
from math import ceil
from typing import Any
import urllib.request

from sqlalchemy.orm import Session

from app.core.config import settings
from app.mcp.memory_tools import MemoryTools


@dataclass(frozen=True)
class GovernanceDecision:
    allowed: bool
    status: str
    budget_limit: int
    estimated_cost: int
    approval_required: bool
    approval_granted: bool
    reason: str


class PaperclipGovernance:
    """Budget and approval gate for memory/agent actions.

    This is intentionally deterministic: it creates an auditable governance row before expensive
    memory work happens, and only blocks when an action exceeds budget without explicit approval.
    """

    def __init__(self, db: Session) -> None:
        self.tools = MemoryTools(db)

    def check_simulation(
        self,
        user_id: str,
        metadata: dict[str, Any],
        approval_granted: bool = False,
    ) -> GovernanceDecision:
        estimated_cost = 6 + int(metadata.get("similar_decision_count") or 0)
        return self._record(
            user_id=user_id,
            action_type="simulation",
            estimated_cost=estimated_cost,
            budget_limit=settings.paperclip_simulation_budget,
            approval_granted=approval_granted,
            metadata=metadata,
        )

    def check_attachment(
        self,
        user_id: str,
        content_text: str,
        metadata: dict[str, Any],
        approval_granted: bool = False,
    ) -> GovernanceDecision:
        estimated_cost = max(1, ceil(len(content_text) / 2000))
        return self._record(
            user_id=user_id,
            action_type="memory_attachment",
            estimated_cost=estimated_cost,
            budget_limit=settings.paperclip_attachment_budget,
            approval_granted=approval_granted,
            metadata={**metadata, "content_length": len(content_text)},
        )

    def _record(
        self,
        user_id: str,
        action_type: str,
        estimated_cost: int,
        budget_limit: int,
        approval_granted: bool,
        metadata: dict[str, Any],
    ) -> GovernanceDecision:
        approval_required = estimated_cost > budget_limit
        allowed = (not approval_required) or approval_granted
        status = "approved" if allowed else "requires_approval"
        reason = (
            f"{action_type} estimated cost {estimated_cost} within budget {budget_limit}."
            if allowed
            else f"{action_type} estimated cost {estimated_cost} exceeds budget {budget_limit}; approval required."
        )
        self.tools.record_governance(
            user_id=user_id,
            action_type=action_type,
            status=status,
            budget_limit=budget_limit,
            estimated_cost=estimated_cost,
            approval_required=approval_required,
            approval_granted=approval_granted,
            reason=reason,
            metadata_payload=metadata,
        )
        self._sync_external(
            {
                "user_id": user_id,
                "action_type": action_type,
                "status": status,
                "budget_limit": budget_limit,
                "estimated_cost": estimated_cost,
                "approval_required": approval_required,
                "approval_granted": approval_granted,
                "reason": reason,
                "metadata_payload": metadata,
            }
        )
        return GovernanceDecision(
            allowed=allowed,
            status=status,
            budget_limit=budget_limit,
            estimated_cost=estimated_cost,
            approval_required=approval_required,
            approval_granted=approval_granted,
            reason=reason,
        )

    @staticmethod
    def _sync_external(payload: dict[str, Any]) -> None:
        if not settings.paperclip_webhook_url:
            return
        body = json.dumps(payload, default=str).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if settings.paperclip_api_key:
            headers["Authorization"] = f"Bearer {settings.paperclip_api_key}"
        request = urllib.request.Request(
            settings.paperclip_webhook_url,
            data=body,
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=5):
                return
        except Exception:
            return
