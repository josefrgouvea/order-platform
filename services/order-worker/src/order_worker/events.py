import json
from datetime import UTC, datetime
from functools import cache
from typing import Any
from uuid import uuid4

from jsonschema import Draft202012Validator

from order_worker.config import settings

ORDERS_TOPIC = "orders.events"


def utc_now() -> str:
    """A data e hora atual em UTC, no formato ISO 8601."""
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def make_event(event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Monta um evento no formato padrão do projeto."""
    return {
        "event_id": str(uuid4()),
        "event_type": event_type,
        "version": 1,
        "occurred_at": utc_now(),
        "payload": payload,
    }


@cache
def _validator_for(event_type: str) -> Draft202012Validator:
    name = event_type.replace(".", "_")
    path = settings.event_schemas_dir / f"{name}.schema.json"
    schema = json.loads(path.read_text())
    return Draft202012Validator(
        schema, format_checker=Draft202012Validator.FORMAT_CHECKER
    )


def validate_event(event: dict[str, Any]) -> None:
    """Confere o evento contra o schema do tipo dele."""
    _validator_for(event["event_type"]).validate(event)
