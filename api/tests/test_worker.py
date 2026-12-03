import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

worker = importlib.import_module("worker")


class RedisMetricsClient:
    def xinfo_groups(self, stream):
        assert stream == worker.EVENT_STREAM
        return [
            {
                "name": worker.EVENT_CONSUMER_GROUP,
                "lag": 12,
                "pending": 3,
            }
        ]

    def xpending_range(self, stream, group, minimum, maximum, count):
        assert (stream, group, minimum, maximum, count) == (
            worker.EVENT_STREAM,
            worker.EVENT_CONSUMER_GROUP,
            "-",
            "+",
            1,
        )
        return [{"time_since_delivered": 1500}]


class RedisMessageClient:
    def __init__(self):
        self.added = []
        self.acknowledged = []

    def xadd(self, stream, fields):
        self.added.append((stream, fields))

    def xack(self, stream, group, message_id):
        self.acknowledged.append((stream, group, message_id))


class ClickHouseInsertClient:
    def __init__(self):
        self.inserts = []

    def insert(self, table, rows, column_names):
        self.inserts.append((table, rows, column_names))


def test_queue_metrics_report_stream_lag_pending_and_oldest_age():
    worker.update_queue_metrics(RedisMetricsClient())
    labels = {
        "stream": worker.EVENT_STREAM,
        "consumer_group": worker.EVENT_CONSUMER_GROUP,
    }

    assert worker.QUEUE_LAG.labels(**labels)._value.get() == 12
    assert worker.QUEUE_PENDING.labels(**labels)._value.get() == 3
    assert worker.QUEUE_OLDEST_PENDING.labels(**labels)._value.get() == 1.5


def test_worker_writes_valid_stream_event_to_documented_clickhouse_table():
    redis_client = RedisMessageClient()
    clickhouse_client = ClickHouseInsertClient()
    payload = (
        '{"tenant_id":"b1c8b7b0-cf68-5f95-ae8a-50aef5dd8e31",'
        '"host_id":"c1c8b7b0-cf68-5f95-ae8a-50aef5dd8e31",'
        '"ts":"2026-12-02T10:00:00Z","source":"test",'
        '"event_category":"authentication","event_action":"user.login",'
        '"outcome":"success"}'
    )

    worker.process_message(redis_client, clickhouse_client, "1-0", {"payload": payload})

    assert redis_client.acknowledged == [(worker.EVENT_STREAM, worker.EVENT_CONSUMER_GROUP, "1-0")]
    assert len(clickhouse_client.inserts) == 1
    table, rows, columns = clickhouse_client.inserts[0]
    assert table == "sec.events"
    assert columns == worker.COLUMN_NAMES
    assert rows[0][0].hex == "b1c8b7b0cf685f95ae8a50aef5dd8e31"  # pragma: allowlist secret
