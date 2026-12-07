from collections.abc import Callable
from decimal import Decimal
from typing import Any, Protocol

from order_worker.events import ORDERS_TOPIC, make_event, utc_now
from order_worker.payment import is_payment_approved, simulate_payment_delay


class OrderStatusRepository(Protocol):
    def update_status(self, order_id: str, status: str, updated_at: str) -> None:
        """Atualiza o status de um pedido."""


class EventPublisher(Protocol):
    def publish(self, topic: str, key: str, event: dict[str, Any]) -> None:
        """Valida e publica um evento."""


def handle_order_created(
    event: dict[str, Any],
    orders: OrderStatusRepository,
    publisher: EventPublisher,
    wait: Callable[[], None] = simulate_payment_delay,
) -> str:
    """Processa o pagamento de um pedido recém-criado e devolve o novo status."""
    payload = event["payload"]
    order_id = payload["order_id"]

    wait()
    approved = is_payment_approved(Decimal(payload["total"]))
    status = "PAID" if approved else "PAYMENT_FAILED"

    orders.update_status(order_id, status, updated_at=utc_now())

    result = {
        "order_id": order_id,
        "user_id": payload["user_id"],
        "total": payload["total"],
    }
    if approved:
        published = make_event("order.paid", result)
    else:
        published = make_event(
            "order.payment_failed",
            {**result, "reason": "O total passa do limite de R$ 5.000,00."},
        )
    publisher.publish(ORDERS_TOPIC, key=order_id, event=published)
    return status
