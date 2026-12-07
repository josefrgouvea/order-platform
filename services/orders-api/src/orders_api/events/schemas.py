import json
from functools import cache
from typing import Any

from jsonschema import Draft202012Validator

from orders_api.core.config import settings


@cache
def _validator_for(event_type: str) -> Draft202012Validator:
    name = event_type.replace(".", "_")
    path = settings.event_schemas_dir / f"{name}.schema.json"
    schema = json.loads(path.read_text())
    return Draft202012Validator(
        schema, format_checker=Draft202012Validator.FORMAT_CHECKER
    )


def validate_event(event: dict[str, Any]) -> None:
    """Confere o evento contra o schema do tipo dele. Levanta erro se não seguir."""
    _validator_for(event["event_type"]).validate(event)
