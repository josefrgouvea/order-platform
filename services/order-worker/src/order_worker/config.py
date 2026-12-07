from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuração do order-worker, lida das variáveis de ambiente."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    kafka_bootstrap_servers: str = "localhost:9092"
    consumer_group: str = "order-worker"
    orders_table: str = "orders"
    aws_region: str = "us-east-1"
    aws_access_key_id: str | None = None
    aws_secret_access_key: str | None = None
    dynamodb_endpoint_url: str | None = None
    event_schemas_dir: Path = Path("../../schemas/v1")


settings = Settings()
