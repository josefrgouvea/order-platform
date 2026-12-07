import json
from typing import Any

import boto3
from confluent_kafka import Producer

from order_worker.config import settings
from order_worker.events import validate_event


class DynamoOrderStatusRepository:
    """Atualiza o status dos pedidos na tabela orders."""

    def __init__(self, table: Any) -> None:
        self._table = table

    def update_status(self, order_id: str, status: str, updated_at: str) -> None:
        self._table.update_item(
            Key={"order_id": order_id},
            UpdateExpression="SET #status = :status, updated_at = :updated_at",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={":status": status, ":updated_at": updated_at},
            ConditionExpression="attribute_exists(order_id)",
        )


class KafkaEventPublisher:
    """Valida e publica os eventos no Kafka."""

    def __init__(self, producer: Producer) -> None:
        self._producer = producer

    def publish(self, topic: str, key: str, event: dict[str, Any]) -> None:
        validate_event(event)
        self._producer.produce(
            topic, key=key.encode(), value=json.dumps(event).encode()
        )
        if self._producer.flush(5):
            raise RuntimeError(f"O Kafka não confirmou o evento {event['event_id']}.")


def get_orders_table() -> Any:
    resource = boto3.resource(
        "dynamodb",
        region_name=settings.aws_region,
        endpoint_url=settings.dynamodb_endpoint_url,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
    )
    return resource.Table(settings.orders_table)
