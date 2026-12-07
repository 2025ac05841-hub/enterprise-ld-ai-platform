from __future__ import annotations

from typing import Any

from ld_platform.db import Database
from ld_platform.utils import json_dumps, new_id, sha256_text, utcnow_iso


class AuditService:
    def __init__(self, db: Database):
        self.db = db

    def record(
        self,
        *,
        actor_id: str,
        actor_role: str,
        action: str,
        entity_type: str,
        entity_id: str,
        purpose: str = "",
        outcome: str = "success",
        details: dict[str, Any] | None = None,
        before: Any = None,
        after: Any = None,
        correlation_id: str | None = None,
    ) -> str:
        event_id = new_id("AUD")
        self.db.insert(
            "audit_events",
            {
                "event_id": event_id,
                "timestamp": utcnow_iso(),
                "correlation_id": correlation_id or new_id("COR"),
                "actor_id": actor_id,
                "actor_role": actor_role,
                "action": action,
                "entity_type": entity_type,
                "entity_id": entity_id,
                "purpose": purpose,
                "before_hash": sha256_text(json_dumps(before)) if before is not None else None,
                "after_hash": sha256_text(json_dumps(after)) if after is not None else None,
                "outcome": outcome,
                "details_json": json_dumps(details or {}),
            },
        )
        return event_id

    def list_events(self, limit: int = 100) -> list[dict[str, Any]]:
        return self.db.query(
            "SELECT * FROM audit_events ORDER BY timestamp DESC LIMIT ?",
            (limit,),
        )
