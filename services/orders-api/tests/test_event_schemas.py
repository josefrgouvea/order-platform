import json
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

SCHEMAS_DIR = Path(__file__).resolve().parents[3] / "schemas" / "v1"


def validator_for(name: str) -> Draft202012Validator:
    """Carrega um schema e devolve um validador que também confere os formatos."""
    schema = json.loads((SCHEMAS_DIR / f"{name}.schema.json").read_text())
    return Draft202012Validator(
        schema, format_checker=Draft202012Validator.FORMAT_CHECKER
    )


def user_created_event() -> dict[str, Any]:
    return {
        "event_id": "5b1c6a0e-3f0e-4d7a-9a51-2c2a8a1e7f10",
        "event_type": "user.created",
        "version": 1,
        "occurred_at": "2026-12-07T14:32:10Z",
        "payload": {
            "user_id": "1a9d6c0e-3f0e-4d7a-9a51-2c2a8a1e7f10",
            "name": "Ana",
            "email": "ana@exemplo.com",
        },
    }


@pytest.mark.parametrize("name", ["user_created", "order_created"])
def test_schemas_sao_validos(name: str) -> None:
    schema = json.loads((SCHEMAS_DIR / f"{name}.schema.json").read_text())
    Draft202012Validator.check_schema(schema)


def test_user_created_valido_passa() -> None:
    validator_for("user_created").validate(user_created_event())


@pytest.mark.parametrize(
    "estraga",
    [
        lambda event: event.pop("event_id"),
        lambda event: event.update(event_type="order.created"),
        lambda event: event.update(version=2),
        lambda event: event.update(occurred_at="ontem"),
        lambda event: event["payload"].update(email="sem-arroba"),
        lambda event: event["payload"].update(password_hash="$argon2id$..."),
    ],
    ids=[
        "sem_event_id",
        "tipo_errado",
        "versao_errada",
        "data_invalida",
        "email_invalido",
        "campo_sensivel_a_mais",
    ],
)
def test_user_created_invalido_e_recusado(estraga: Any) -> None:
    event = user_created_event()
    estraga(event)

    with pytest.raises(ValidationError):
        validator_for("user_created").validate(event)


def order_created_event() -> dict[str, Any]:
    return {
        "event_id": "7f3e8a12-5c4b-4d2e-9f1a-6b8c0d2e4f6a",
        "event_type": "order.created",
        "version": 1,
        "occurred_at": "2026-12-07T15:45:20Z",
        "payload": {
            "order_id": "2b0e7d1f-4a1f-4e8b-8b62-3d3b9b2f8a21",
            "user_id": "1a9d6c0e-3f0e-4d7a-9a51-2c2a8a1e7f10",
            "items": [
                {"sku": "produto_123", "quantity": 2, "unit_price": "19.99"},
                {"sku": "produto_456", "quantity": 1, "unit_price": "49.99"},
            ],
            "total": "89.97",
        },
    }


def test_order_created_valido_passa() -> None:
    validator_for("order_created").validate(order_created_event())


@pytest.mark.parametrize(
    "estraga",
    [
        lambda event: event["payload"].update(items=[]),
        lambda event: event["payload"]["items"][0].update(quantity=0),
        lambda event: event["payload"]["items"][0].update(unit_price="49.9"),
        lambda event: event["payload"].update(total="99.800"),
        lambda event: event["payload"].update(user_id="nao-e-um-uuid"),
        lambda event: event["payload"].update(status="PENDING"),
    ],
    ids=[
        "itens_vazios",
        "quantidade_zero",
        "preco_como_numero",
        "total_com_tres_casas",
        "user_id_invalido",
        "campo_a_mais",
    ],
)
def test_order_created_invalido_e_recusado(estraga: Any) -> None:
    event = order_created_event()
    estraga(event)

    with pytest.raises(ValidationError):
        validator_for("order_created").validate(event)
