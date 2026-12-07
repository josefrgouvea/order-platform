from decimal import Decimal
from typing import Any

from order_worker.events import validate_event
from order_worker.handler import handle_order_created
from order_worker.payment import is_payment_approved


class FakeOrders:
    def __init__(self) -> None:
        self.updates: list[tuple[str, str]] = []

    def update_status(self, order_id: str, status: str, updated_at: str) -> None:
        self.updates.append((order_id, status))


class FakePublisher:
    def __init__(self) -> None:
        self.published: list[tuple[str, str, dict[str, Any]]] = []

    def publish(self, topic: str, key: str, event: dict[str, Any]) -> None:
        validate_event(event)
        self.published.append((topic, key, event))


def order_created_event(total: str) -> dict[str, Any]:
    return {
        "event_id": "7f3e8a12-5c4b-4d2e-9f1a-6b8c0d2e4f6a",
        "event_type": "order.created",
        "version": 1,
        "occurred_at": "2026-12-07T15:45:20Z",
        "payload": {
            "order_id": "2b0e7d1f-4a1f-4e8b-8b62-3d3b9b2f8a21",
            "user_id": "1a9d6c0e-3f0e-4d7a-9a51-2c2a8a1e7f10",
            "items": [{"sku": "AAA", "quantity": 1, "unit_price": total}],
            "total": total,
        },
    }


def no_wait() -> None:
    pass


def test_limite_exato_e_aprovado() -> None:
    assert is_payment_approved(Decimal("5000.00"))


def test_acima_do_limite_e_recusado() -> None:
    assert not is_payment_approved(Decimal("5000.01"))


def test_pagamento_aprovado_marca_pago_e_publica_order_paid() -> None:
    orders, publisher = FakeOrders(), FakePublisher()

    status = handle_order_created(
        order_created_event("99.80"), orders, publisher, wait=no_wait
    )

    assert status == "PAID"
    assert orders.updates == [("2b0e7d1f-4a1f-4e8b-8b62-3d3b9b2f8a21", "PAID")]
    [(topic, key, event)] = publisher.published
    assert topic == "orders.events"
    assert key == "2b0e7d1f-4a1f-4e8b-8b62-3d3b9b2f8a21"
    assert event["event_type"] == "order.paid"
    assert event["payload"]["total"] == "99.80"


def test_pagamento_recusado_marca_falha_e_publica_payment_failed() -> None:
    orders, publisher = FakeOrders(), FakePublisher()

    status = handle_order_created(
        order_created_event("5000.01"), orders, publisher, wait=no_wait
    )

    assert status == "PAYMENT_FAILED"
    assert orders.updates == [
        ("2b0e7d1f-4a1f-4e8b-8b62-3d3b9b2f8a21", "PAYMENT_FAILED")
    ]
    [(_, _, event)] = publisher.published
    assert event["event_type"] == "order.payment_failed"
    assert event["payload"]["reason"]
