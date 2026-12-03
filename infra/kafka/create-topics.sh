set -e

BOOTSTRAP="kafka:29092"
TOPICS_CMD="/opt/kafka/bin/kafka-topics.sh"

echo "Esperando o Kafka ficar pronto..."
until "$TOPICS_CMD" --bootstrap-server "$BOOTSTRAP" --list > /dev/null 2>&1; do
  sleep 1
done

for topic in users.events orders.events; do
  echo "Criando o tópico $topic (se ainda não existir)..."
  "$TOPICS_CMD" --bootstrap-server "$BOOTSTRAP" \
    --create --if-not-exists \
    --topic "$topic" \
    --partitions 3 \
    --replication-factor 1
done

echo "Tópicos prontos."
"$TOPICS_CMD" --bootstrap-server "$BOOTSTRAP" --list