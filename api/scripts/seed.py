import os
import uuid
from datetime import UTC, datetime, timedelta

import clickhouse_connect
import psycopg

tenant_id = "demo-tenant-001"

with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tenants (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """)

    conn.execute(
        """
        INSERT INTO tenants (id, name)
        VALUES (%s, %s)
        ON CONFLICT (id) DO NOTHING
    """,
        (tenant_id, "Demo Tenant"),
    )

ch = clickhouse_connect.get_client(
    host=os.environ["CLICKHOUSE_HOST"],
    port=int(os.getenv("CLICKHOUSE_PORT", "8123")),
    username=os.environ["CLICKHOUSE_USER"],
    password=os.environ["CLICKHOUSE_PASSWORD"],
    database=os.environ["CLICKHOUSE_DATABASE"],
)

ch.command("""
    CREATE TABLE IF NOT EXISTS events (
        event_id UUID,
        tenant_id String,
        event_name String,
        event_time DateTime64(3, 'UTC')
    )
    ENGINE = ReplacingMergeTree
    ORDER BY event_id
""")

now = datetime.now(UTC)

sample_events = [
    ("user.signup", now - timedelta(hours=4)),
    ("user.login", now - timedelta(hours=3)),
    ("page.view", now - timedelta(hours=2)),
    ("product.created", now - timedelta(hours=1)),
    ("user.logout", now),
]

rows = [
    [
        str(uuid.uuid5(uuid.NAMESPACE_DNS, f"demo-event-{i}")),
        tenant_id,
        event_name,
        event_time.replace(tzinfo=None),
    ]
    for i, (event_name, event_time) in enumerate(sample_events)
]

ch.insert(
    "events",
    rows,
    column_names=["event_id", "tenant_id", "event_name", "event_time"],
)

ch.close()

print("Demo tenant and sample events seeded successfully.")
