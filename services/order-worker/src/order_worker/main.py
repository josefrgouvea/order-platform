import json
import logging

from confluent_kafka import Consumer, Producer

from order_worker.config import settings
from order_worker.events import ORDERS_TOPIC
from order_worker.handler import handle_order_created
from order_worker.infra import (
    DynamoOrderStatusRepository,
    KafkaEventPublisher,
    get_orders_table,
)

logger = logging.getLogger("order_worker")


def run() -> None:
    """Liga o worker: lê os eventos de pedidos e processa os pagamentos."""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    orders = DynamoOrderStatusRepository(get_orders_table())
    publisher = KafkaEventPublisher(
        Producer({"bootstrap.servers": settings.kafka_bootstrap_servers})
    )
    consumer = Consumer(
        {
            "bootstrap.servers": settings.kafka_bootstrap_servers,
            "group.id": settings.consumer_group,
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
        }
    )
    consumer.subscribe([ORDERS_TOPIC])
    logger.info("order-worker ouvindo o tópico %s", ORDERS_TOPIC)

    try:
        while True:
            message = consumer.poll(1.0)
            if message is None:
                continue
            if message.error():
                logger.error("Erro do Kafka: %s", message.error())
                continue

            event = json.loads(message.value())
            if event["event_type"] == "order.created":
                status = handle_order_created(event, orders, publisher)
                logger.info(
                    "Pedido %s processado: %s", event["payload"]["order_id"], status
                )

            consumer.commit(message=message, asynchronous=False)
    except KeyboardInterrupt:
        logger.info("Encerrando o order-worker.")
    finally:
        consumer.close()
