# Observability and secrets operations

The platform runs Prometheus, Grafana, exporters, a blackbox probe, and a
Redis Streams event worker alongside the API. Production monitoring
interfaces bind to VPS loopback only. Public uptime alerting is handled
by Better Stack; configure its account and phone notification recipient
outside this repository.

## Local setup

1. Copy `.env.example` to `.env` and replace every placeholder with a
   unique value. Generate values with `openssl rand -hex 32`. `.env` is
   ignored by Git.
2. Start the stack and apply database schemas:

   ```bash
   make up
   ```

3. Open Grafana at `http://localhost:3000` (user `admin`, password from
   `GRAFANA_ADMIN_PASSWORD`). Prometheus is at
   `http://localhost:9090`.

The API serves request metrics at `http://localhost:8000/metrics`.
Worker metrics are available inside the Compose network on port 8001.
Prometheus collects API request counts and latency, worker queue
measurements, ClickHouse metrics, PostgreSQL and Redis exporter metrics,
and an HTTP health probe.
In production, the UI's Nginx `stub_status` is bound only to container
loopback and scraped by a sidecar exporter; the local Vite development
server is probed for availability instead.

## Queue and metrics

`POST /api/events` requires `Authorization: Bearer <EVENT_INGEST_TOKEN>`.
It validates the documented event shape, writes the payload to the
`platform:events` Redis Stream, and returns HTTP 202. The worker consumes
the `clickhouse-writers` consumer group and inserts events into
`sec.events`. Invalid payloads are moved to
`platform:events:dead-letter`; transient ClickHouse failures stay pending
for retry.

The worker exposes:

- `redis_stream_lag`: number of stream entries not yet delivered to the
  consumer group (`-1` when Redis cannot provide lag).
- `redis_stream_pending_messages`: delivered entries not yet
  acknowledged.
- `redis_stream_oldest_pending_seconds`: age of the oldest pending
  entry.
- `event_ingestion_processed_total`,
  `event_ingestion_failed_total`, and `event_ingestion_rejected_total`.

The provisioned Grafana dashboard displays API p95 latency, request rate,
service scrape health, ClickHouse query rate, and Redis stream lag and
pending messages. Prometheus has alert rules for API/ClickHouse/worker
availability and queue lag. The event delivery model is at-least-once:
an interruption after a ClickHouse insert but before Redis acknowledgement
can result in a repeated insert, so consumers should use `event_id` when
deduplicating.

## External phone alerts

Prometheus/Grafana run on the VPS and cannot alert independently if the
VPS or its network is unavailable. In Better Stack, create separate
external uptime monitors for:

- `https://staging.<your-domain>/healthz`
- `https://app.<your-domain>/healthz`

Set checks to 30 seconds if available on the selected plan, alert after
the first failed probe (or the shortest supported retry window), and
configure SMS or phone-call escalation plus recovery notices. Verify
your number and perform a controlled test outage. A sub-two-minute
notification depends on provider plan/probe timing and carrier delivery;
it is not proven until the real account has passed that test.

## SOPS/age and rotation

Production/staging deployment consumes `/opt/sec-oyaro/<environment>/.env.enc`.
It is a SOPS-encrypted dotenv file; keep its age private key outside the
repository and limit it to the deployment account. Configure
`SOPS_AGE_KEY_FILE` for manual operations. Deployment decrypts into a
mode-600 temporary file, passes it to Compose, and removes it when the
script exits. A hard process kill can leave the temporary file behind;
check and remove stale `.env.decrypted.*` files during host maintenance.

Edit encrypted values without writing a plaintext file:

```bash
sops edit /opt/sec-oyaro/staging/.env.enc
SOPS_AGE_KEY_FILE=/etc/sops/age/keys.txt \
  /opt/sec-oyaro/rotate-secrets.sh staging
```

The rotation helper recreates API, worker, PostgreSQL exporter, and Grafana
containers using the existing image; it does not pull or rebuild code.
For an ingestion-token change, update callers to the new token at the
same time. Database passwords need a separate database-side `ALTER ROLE`
/ ClickHouse user-password operation before updating the encrypted
dotenv; changing a container environment variable does not rotate an
existing database account. After rotating Grafana's admin password,
reset the persisted Grafana account password with `grafana-cli` if the
environment variable did not update it.

Do not log plaintext dotenv content or pass secrets as command-line
arguments. Back up the age private key securely: losing it prevents
decrypting the environment files.
