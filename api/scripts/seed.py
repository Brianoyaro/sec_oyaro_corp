import os
import uuid
from datetime import UTC, datetime, timedelta

import clickhouse_connect
import psycopg

tenant_id = uuid.uuid5(uuid.NAMESPACE_DNS, "sec-oyaro.demo-tenant-001")
host_id = uuid.uuid5(tenant_id, "demo-host")

with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    conn.execute(
        """
        INSERT INTO plans (code, name, rank)
        VALUES ('free', 'Free', 0)
        ON CONFLICT (code) DO NOTHING
        """
    )

    conn.execute(
        """
        INSERT INTO tenants (id, name, slug)
        VALUES (%s, %s, %s)
        ON CONFLICT (id) DO NOTHING
        """,
        (tenant_id, "Demo Tenant", "demo-tenant"),
    )

ch = clickhouse_connect.get_client(
    host=os.environ["CLICKHOUSE_HOST"],
    port=int(os.getenv("CLICKHOUSE_PORT", "8123")),
    username=os.environ["CLICKHOUSE_USER"],
    password=os.environ["CLICKHOUSE_PASSWORD"],
    database=os.environ["CLICKHOUSE_DATABASE"],
)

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
        tenant_id,
        event_time.replace(tzinfo=None),
        host_id,
        uuid.uuid5(tenant_id, f"demo-event-{i}"),
        "demo.seed",
        "authentication",
        event_name,
        "success",
        "demo-user",
        30,
    ]
    for i, (event_name, event_time) in enumerate(sample_events)
]

event_ids = [str(row[3]) for row in rows]
existing_ids = {
    str(row[0])
    for row in ch.query(
        "SELECT event_id FROM sec.events WHERE event_id IN {event_ids:Array(UUID)}",
        parameters={"event_ids": event_ids},
    ).result_rows
}
new_rows = [row for row in rows if str(row[3]) not in existing_ids]

if new_rows:
    ch.insert(
        "sec.events",
        new_rows,
        column_names=[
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
        ],
    )

ch.close()

print("Demo tenant and sample events seeded successfully.")
