import os
from pathlib import Path

import clickhouse_connect
import psycopg
import redis

EVENT_STREAM = os.getenv("REDIS_EVENT_STREAM", "platform:events")
EVENT_CONSUMER_GROUP = os.getenv("REDIS_EVENT_GROUP", "clickhouse-writers")


def setting(name: str) -> str:
    file_path = os.getenv(f"{name}_FILE")
    if file_path:
        value = Path(file_path).read_text(encoding="utf-8").strip()
        if value:
            return value
        raise RuntimeError(f"Required setting {name} must not be empty")

    environment_value = os.getenv(name)
    if not environment_value:
        raise RuntimeError(f"Required setting {name} or {name}_FILE is missing")
    return environment_value


def postgres():
    return psycopg.connect(setting("DATABASE_URL"))


def clickhouse():
    return clickhouse_connect.get_client(
        host=setting("CLICKHOUSE_HOST"),
        port=int(os.getenv("CLICKHOUSE_PORT", "8123")),
        username=setting("CLICKHOUSE_USER"),
        password=setting("CLICKHOUSE_PASSWORD"),
        database=setting("CLICKHOUSE_DATABASE"),
    )


def redis_client():
    return redis.from_url(setting("REDIS_URL"), decode_responses=True)
