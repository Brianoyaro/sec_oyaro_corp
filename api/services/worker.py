import logging
import os
import socket
import time
import uuid

import redis
from api.schema.event_schema import EventInput
from api.services.structured_logging import configure_logging
from api.utils.config import EVENT_CONSUMER_GROUP, EVENT_STREAM, clickhouse, redis_client
from clickhouse_connect.driver.exceptions import ClickHouseError
from prometheus_client import Counter, Gauge, start_http_server
from pydantic import ValidationError
from redis.exceptions import ResponseError

configure_logging("event-worker")
logger = logging.getLogger("event-worker")

QUEUE_LAG = Gauge(
    "redis_stream_lag",
    "Undelivered entries in the Redis event stream consumer group; -1 means unknown.",
    ("stream", "consumer_group"),
)
QUEUE_PENDING = Gauge(
    "redis_stream_pending_messages",
    "Delivered but not yet acknowledged Redis stream entries.",
    ("stream", "consumer_group"),
)
QUEUE_OLDEST_PENDING = Gauge(
    "redis_stream_oldest_pending_seconds",
    "Age of the oldest pending Redis stream entry.",
    ("stream", "consumer_group"),
)
EVENTS_PROCESSED = Counter("event_ingestion_processed_total", "Events written to ClickHouse.")
EVENTS_FAILED = Counter("event_ingestion_failed_total", "Events that failed processing.")
EVENTS_REJECTED = Counter(
    "event_ingestion_rejected_total",
    "Invalid events moved to the dead-letter stream.",
)

BATCH_SIZE = int(os.getenv("REDIS_EVENT_BATCH_SIZE", "100"))
CLAIM_IDLE_MS = int(os.getenv("REDIS_EVENT_CLAIM_IDLE_MS", "30000"))
METRICS_PORT = int(os.getenv("WORKER_METRICS_PORT", "8001"))
DEAD_LETTER_STREAM = f"{EVENT_STREAM}:dead-letter"
COLUMN_NAMES = [
    "tenant_id",
    "ts",
    "host_id",
    "event_id",
    "source",
    "event_category",
    "event_action",
    "outcome",
    "user_name",
    "retention_days",
]


def ensure_consumer_group(client: redis.Redis) -> None:
    try:
        client.xgroup_create(EVENT_STREAM, EVENT_CONSUMER_GROUP, id="0", mkstream=True)
    except ResponseError as exc:
        if "BUSYGROUP" not in str(exc):
            raise


def update_queue_metrics(client: redis.Redis) -> None:
    groups = client.xinfo_groups(EVENT_STREAM)
    group = next(
        (item for item in groups if item.get("name") == EVENT_CONSUMER_GROUP),
        None,
    )
    labels = {"stream": EVENT_STREAM, "consumer_group": EVENT_CONSUMER_GROUP}
    if group is None:
        QUEUE_LAG.labels(**labels).set(-1)
        QUEUE_PENDING.labels(**labels).set(0)
        QUEUE_OLDEST_PENDING.labels(**labels).set(0)
        return

    lag = group.get("lag")
    QUEUE_LAG.labels(**labels).set(float(lag) if lag is not None else -1)
    QUEUE_PENDING.labels(**labels).set(int(group.get("pending", 0)))

    pending = client.xpending_range(EVENT_STREAM, EVENT_CONSUMER_GROUP, "-", "+", 1)
    oldest_age_ms = pending[0].get("time_since_delivered", 0) if pending else 0
    QUEUE_OLDEST_PENDING.labels(**labels).set(float(oldest_age_ms) / 1000)


def write_event(client, event: EventInput) -> None:
    client.insert(
        "sec.events",
        [
            [
                event.tenant_id,
                event.ts,
                event.host_id,
                event.event_id,
                event.source,
                event.event_category,
                event.event_action,
                event.outcome,
                event.user_name,
                event.retention_days,
            ]
        ],
        column_names=COLUMN_NAMES,
    )


def process_message(
    redis_conn: redis.Redis,
    clickhouse_conn,
    message_id: str,
    fields: dict[str, str],
) -> None:
    try:
        event = EventInput.model_validate_json(fields["payload"])
    except (KeyError, ValidationError, ValueError):
        EVENTS_REJECTED.inc()
        redis_conn.xadd(
            DEAD_LETTER_STREAM,
            {"message_id": message_id, "error": "invalid event payload"},
        )
        redis_conn.xack(EVENT_STREAM, EVENT_CONSUMER_GROUP, message_id)
        logger.warning(
            "Rejected malformed event and moved it to the dead-letter stream",
            extra={"stream": EVENT_STREAM, "consumer_group": EVENT_CONSUMER_GROUP},
        )
        return

    try:
        write_event(clickhouse_conn, event)
        redis_conn.xack(EVENT_STREAM, EVENT_CONSUMER_GROUP, message_id)
        EVENTS_PROCESSED.inc()
    except ClickHouseError:
        EVENTS_FAILED.inc()
        logger.exception(
            "ClickHouse write failed; event remains pending for retry",
            extra={"stream": EVENT_STREAM, "consumer_group": EVENT_CONSUMER_GROUP},
        )


def main() -> None:
    redis_conn = redis_client()
    clickhouse_conn = clickhouse()
    consumer = f"{socket.gethostname()}-{uuid.uuid4().hex[:8]}"

    ensure_consumer_group(redis_conn)
    start_http_server(METRICS_PORT, addr="0.0.0.0")
    logger.info(
        "Event worker started",
        extra={"stream": EVENT_STREAM, "consumer_group": EVENT_CONSUMER_GROUP},
    )

    claim_cursor = "0-0"
    try:
        while True:
            try:
                update_queue_metrics(redis_conn)

                claim_cursor, claimed, _ = redis_conn.xautoclaim(
                    EVENT_STREAM,
                    EVENT_CONSUMER_GROUP,
                    consumer,
                    min_idle_time=CLAIM_IDLE_MS,
                    start_id=claim_cursor,
                    count=BATCH_SIZE,
                )
                for message_id, fields in claimed:
                    process_message(redis_conn, clickhouse_conn, message_id, fields)

                batches = redis_conn.xreadgroup(
                    EVENT_CONSUMER_GROUP,
                    consumer,
                    {EVENT_STREAM: ">"},
                    count=BATCH_SIZE,
                    block=5000,
                )
                for _, messages in batches:
                    for message_id, fields in messages:
                        process_message(redis_conn, clickhouse_conn, message_id, fields)
            except (redis.RedisError, ClickHouseError):
                EVENTS_FAILED.inc()
                logger.exception(
                    "Queue polling failed; worker will retry",
                    extra={"stream": EVENT_STREAM, "consumer_group": EVENT_CONSUMER_GROUP},
                )
                time.sleep(2)
    finally:
        redis_conn.close()
        clickhouse_conn.close()


if __name__ == "__main__":
    main()
