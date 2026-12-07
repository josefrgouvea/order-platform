from typing import Any

from fastapi.testclient import TestClient
from orders_api.events.publisher import InMemoryEventPublisher


def test_cadastro_publica_user_created(
    client: TestClient, event_publisher: InMemoryEventPublisher
) -> None:
    response = client.post(
        "/v1/users",
        json={"name": "Ana", "email": "ana@exemplo.com", "password": "senha-da-ana"},
    )

    assert response.status_code == 201
    user = response.json()
    [(topic, key, event)] = event_publisher.published
    assert topic == "users.events"
    assert key == user["user_id"]
    assert event["event_type"] == "user.created"
    assert event["payload"] == {
        "user_id": user["user_id"],
        "name": "Ana",
        "email": "ana@exemplo.com",
    }


def test_cadastro_recusado_nao_publica_evento(
    client: TestClient, user: dict[str, Any], event_publisher: InMemoryEventPublisher
) -> None:
    event_publisher.published.clear()

    response = client.post(
        "/v1/users",
        json={"name": "Outra", "email": user["email"], "password": "outra-senha"},
    )

    assert response.status_code == 409
    assert event_publisher.published == []


def test_pedido_publica_order_created(
    client: TestClient,
    auth_headers: dict[str, str],
    event_publisher: InMemoryEventPublisher,
) -> None:
    response = client.post(
        "/v1/orders",
        json={"items": [{"sku": "AAA", "quantity": 2, "unit_price": "10.00"}]},
        headers=auth_headers,
    )

    assert response.status_code == 201
    order = response.json()
    topic, key, event = event_publisher.published[-1]
    assert topic == "orders.events"
    assert key == order["order_id"]
    assert event["event_type"] == "order.created"
    assert event["payload"]["total"] == "20.00"
    assert event["payload"]["user_id"] == order["user_id"]
