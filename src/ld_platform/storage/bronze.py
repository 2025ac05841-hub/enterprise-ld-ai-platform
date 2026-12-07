from __future__ import annotations

from pathlib import Path
from typing import Any

from ld_platform.utils import json_dumps, sha256_text, utcnow_iso, write_json


class BronzeStore:
    """Immutable-ish raw landing zone. Records are content addressed and never updated in place."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def write(
        self,
        entity_type: str,
        payload: dict[str, Any],
        *,
        source_system: str = "synthetic",
        source_record_id: str | None = None,
        correlation_id: str | None = None,
    ) -> tuple[str, str]:
        digest = sha256_text(json_dumps(payload))
        day = utcnow_iso()[:10]
        relative = Path(entity_type) / day / f"{digest}.json"
        target = self.root / relative
        envelope = {
            "entity_type": entity_type,
            "source_system": source_system,
            "source_record_id": source_record_id,
            "correlation_id": correlation_id,
            "ingested_at": utcnow_iso(),
            "record_hash": digest,
            "payload": payload,
        }
        if not target.exists():
            write_json(target, envelope)
        return str(target), digest

    def read(self, uri: str) -> dict[str, Any]:
        from ld_platform.utils import read_json

        return read_json(Path(uri), {})
