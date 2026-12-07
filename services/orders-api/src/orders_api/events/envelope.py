from datetime import UTC, datetime
from typing import Any
from uuid import uuid4


def make_event(event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Monta um evento no formato padrão do projeto."""
    return {
        "event_id": str(uuid4()),
        "event_type": event_type,
        "version": 1,
        "occurred_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "payload": payload,
    }
