-- =====================================================================
-- ClickHouse schema: event storage (run with clickhouse-client --multiquery)
-- Rules for the query layer: every query MUST include tenant_id = {tenant:UUID}.
-- Enforce this in one query-builder module, and also create per-tenant row
-- policies or a restricted user in production.
-- =====================================================================
CREATE DATABASE IF NOT EXISTS sec;

-- ---------------------------------------------------------------------
-- Host events (logs, osquery results, scan results as typed events)
-- Retention is per row: retention_days is set at ingest from the tenant's plan.
-- On a downgrade, new rows get the shorter value immediately; old rows are
-- shortened by a scheduled ALTER ... UPDATE after the grace period.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sec.events
(
    tenant_id       UUID,
    ts              DateTime64(3, 'UTC'),
    host_id         UUID,
    event_id        UUID DEFAULT generateUUIDv4(),
    source          LowCardinality(String),      -- vector.auth, vector.nginx, osquery.fim, osquery.packages ...
    event_category  LowCardinality(String),      -- authentication, web, process, file, network, package
    event_action    LowCardinality(String),      -- login_failed, sudo, file_modified ...
    outcome         LowCardinality(String),      -- success | failure | unknown
    severity_hint   UInt8 DEFAULT 0,
    user_name       String,
    src_ip          Nullable(IPv6),
    dst_ip          Nullable(IPv6),
    src_port        UInt16 DEFAULT 0,
    dst_port        UInt16 DEFAULT 0,
    process_name    String,
    process_cmdline String CODEC(ZSTD(3)),
    file_path       String,
    url_path        String,
    http_status     UInt16 DEFAULT 0,
    message         String CODEC(ZSTD(3)),
    fields          Map(String, String),         -- extra normalized or parser-specific fields
    raw             String CODEC(ZSTD(3)),
    parse_ok        UInt8 DEFAULT 1,
    schema_version  UInt8 DEFAULT 1,
    retention_days  UInt16,
    ingested_at     DateTime DEFAULT now(),
    INDEX idx_src_ip   src_ip       TYPE bloom_filter(0.01) GRANULARITY 4,
    INDEX idx_user     user_name    TYPE bloom_filter(0.01) GRANULARITY 4,
    INDEX idx_message  message      TYPE tokenbf_v1(10240, 3, 0) GRANULARITY 4
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(ts)
ORDER BY (tenant_id, ts, host_id)
TTL toDateTime(ts) + toIntervalDay(retention_days)
SETTINGS index_granularity = 8192, ttl_only_drop_parts = 0;

-- ---------------------------------------------------------------------
-- Network events (Zeek and Suricata)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sec.network_events
(
    tenant_id      UUID,
    ts             DateTime64(3, 'UTC'),
    sensor_id      UUID,
    event_id       UUID DEFAULT generateUUIDv4(),
    kind           LowCardinality(String),       -- conn | dns | http | tls | alert
    proto          LowCardinality(String),
    src_ip         IPv6,
    src_port       UInt16,
    dst_ip         IPv6,
    dst_port       UInt16,
    bytes_out      UInt64 DEFAULT 0,
    bytes_in       UInt64 DEFAULT 0,
    duration_ms    UInt32 DEFAULT 0,
    dns_query      String,
    http_host      String,
    tls_sni        String,
    signature_id   UInt32 DEFAULT 0,             -- Suricata sid
    signature      String,
    fields         Map(String, String),
    raw            String CODEC(ZSTD(3)),
    retention_days UInt16,
    INDEX idx_dns dns_query TYPE bloom_filter(0.01) GRANULARITY 4
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(ts)
ORDER BY (tenant_id, ts, sensor_id)
TTL toDateTime(ts) + toIntervalDay(retention_days);

-- ---------------------------------------------------------------------
-- File integrity changes (baselines live in PostgreSQL: fim_baselines)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sec.fim_events
(
    tenant_id      UUID,
    ts             DateTime64(3, 'UTC'),
    host_id        UUID,
    path           String,
    change_type    LowCardinality(String),       -- created | modified | deleted | perms_changed
    old_sha256     String,
    new_sha256     String,
    old_mode       String,
    new_mode       String,
    user_name      String,
    process_name   String,
    retention_days UInt16
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(ts)
ORDER BY (tenant_id, host_id, ts)
TTL toDateTime(ts) + toIntervalDay(retention_days);

-- ---------------------------------------------------------------------
-- Dashboard aggregates
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sec.events_hourly
(
    tenant_id      UUID,
    hour           DateTime('UTC'),
    host_id        UUID,
    event_category LowCardinality(String),
    outcome        LowCardinality(String),
    events         UInt64
)
ENGINE = SummingMergeTree
PARTITION BY toYYYYMM(hour)
ORDER BY (tenant_id, hour, host_id, event_category, outcome)
TTL hour + INTERVAL 400 DAY;

CREATE MATERIALIZED VIEW IF NOT EXISTS sec.events_hourly_mv
TO sec.events_hourly AS
SELECT tenant_id,
       toStartOfHour(ts) AS hour,
       host_id,
       event_category,
       outcome,
       count() AS events
FROM sec.events
GROUP BY tenant_id, hour, host_id, event_category, outcome;

-- ---------------------------------------------------------------------
-- Example detection query produced by the Sigma compiler
-- (SSH brute force: 10+ failed logins from one IP within 5 minutes).
-- The runner adds the watermark window and tenant parameters.
-- ---------------------------------------------------------------------
-- SELECT tenant_id, host_id, src_ip,
--        count() AS hits, min(ts) AS first_seen, max(ts) AS last_seen
-- FROM sec.events
-- WHERE tenant_id = {tenant:UUID}
--   AND ts >= {from:DateTime64(3)} AND ts < {to:DateTime64(3)}
--   AND event_category = 'authentication'
--   AND event_action = 'login_failed'
--   AND source = 'vector.auth'
-- GROUP BY tenant_id, host_id, src_ip
-- HAVING hits >= 10;
