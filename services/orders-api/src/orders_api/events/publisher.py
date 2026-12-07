import json
from typing import Any, Protocol

from confluent_kafka import Producer

from orders_api.events.schemas import validate_event

USERS_TOPIC = "users.events"
ORDERS_TOPIC = "orders.events"


class EventPublisher(Protocol):
    """O que qualquer publicador de eventos precisa saber fazer."""

    def publish(self, topic: str, key: str, event: dict[str, Any]) -> None:
        """Valida o evento e publica no tópico."""


class KafkaEventPublisher:
    """Publica os eventos no Kafka."""

    def __init__(self, bootstrap_servers: str) -> None:
        self._bootstrap_servers = bootstrap_servers
        self._producer: Producer | None = None

    def _get_producer(self) -> Producer:
        if self._producer is None:
            self._producer = Producer({"bootstrap.servers": self._bootstrap_servers})
        return self._producer

    def publish(self, topic: str, key: str, event: dict[str, Any]) -> None:
        validate_event(event)
        producer = self._get_producer()
        producer.produce(topic, key=key.encode(), value=json.dumps(event).encode())
        remaining = producer.flush(5)
        if remaining:
            raise RuntimeError(f"O Kafka não confirmou o evento {event['event_id']}.")


class InMemoryEventPublisher:
    """Guarda os eventos numa lista, para os testes."""

    def __init__(self) -> None:
        self.published: list[tuple[str, str, dict[str, Any]]] = []

    def publish(self, topic: str, key: str, event: dict[str, Any]) -> None:
        validate_event(event)
        self.published.append((topic, key, event))
