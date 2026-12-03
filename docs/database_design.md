# Database Design: Security Monitoring SaaS

Two stores, each doing what it is good at:

- **PostgreSQL** holds the business and workflow data: tenants, users, plans, billing, rules, alerts, cases, findings, response tasks and the audit log. See `schema_postgres.sql`.
- **ClickHouse** holds the high-volume event data: host events, network events, FIM changes and dashboard aggregates. See `schema_clickhouse.sql`.

Alerts in PostgreSQL point to events in ClickHouse through `evidence` (event ids and times). There are no cross-database foreign keys, so the application keeps `tenant_id`, `host_id` and `sensor_id` consistent.

In the samples below, IDs are shortened (`tnt_01`) for readability. The real columns are UUIDs.

---

## 1. Entity relationship diagram (PostgreSQL)

```mermaid
erDiagram
    PLANS ||--o{ PLAN_FEATURES : has
    FEATURES ||--o{ PLAN_FEATURES : in
    PLANS ||--o{ PLAN_QUOTAS : limits
    PLANS ||--o{ PLAN_PRICES : priced
    PLANS ||--o{ TENANTS : "current plan"
    TENANTS ||--|| SUBSCRIPTIONS : has
    TENANTS ||--o{ MEMBERSHIPS : has
    USERS ||--o{ MEMBERSHIPS : joins
    TENANTS ||--o{ ENROLLMENT_TOKENS : issues
    TENANTS ||--o{ HOSTS : owns
    TENANTS ||--o{ SENSORS : owns
    ENROLLMENT_TOKENS ||--o{ HOSTS : enrolled
    TENANTS ||--o{ INVOICES : billed
    INVOICES ||--o{ PAYMENTS : paid_by
    TENANTS ||--o{ BILLING_EVENTS : webhooks
    RULES ||--o{ ALERTS : triggers
    RULES ||--o{ TENANT_RULE_OVERRIDES : tuned
    HOSTS ||--o{ ALERTS : about
    SENSORS ||--o{ ALERTS : about
    ALERTS }o--o{ CASES : grouped_in
    CASES ||--o{ CASE_TIMELINE : records
    ALERTS ||--o{ NOTIFICATION_DELIVERIES : notifies
    NOTIFICATION_CHANNELS ||--o{ NOTIFICATION_DELIVERIES : via
    HOSTS ||--o{ PACKAGES : installed
    HOSTS ||--o{ VULN_FINDINGS : exposed
    ADVISORIES ||--o{ VULN_FINDINGS : matches
    ADVISORIES ||--o{ ADVISORY_AFFECTED : affects
    HOSTS ||--o{ FIM_BASELINES : baseline
    HOSTS ||--o{ COMPLIANCE_SCANS : scanned
    COMPLIANCE_SCANS ||--o{ COMPLIANCE_RESULTS : contains
    COMPLIANCE_CONTROLS ||--o{ COMPLIANCE_RESULTS : checks
    ALERTS ||--o{ RESPONSE_TASKS : leads_to
    HOSTS ||--o{ RESPONSE_TASKS : targets
    PLAYBOOKS ||--o{ PLAYBOOK_RUNS : runs
    PLAYBOOK_RUNS ||--o{ RESPONSE_TASKS : creates
    TENANTS ||--o{ AUDIT_LOG : audited
```

## 2. Relationship summary

| Relationship                                                | Type                              | Notes                                                                                      |
| ----------------------------------------------------------- | --------------------------------- | ------------------------------------------------------------------------------------------ |
| tenant to users                                             | many-to-many via `memberships`    | A user can belong to several tenants (useful for MSPs later); role lives on the membership |
| tenant to plan                                              | many-to-one (`tenants.plan_code`) | Effective plan, updated only by the billing state machine                                  |
| tenant to subscription                                      | one-to-one                        | One row per tenant; its status is the billing state machine                                |
| plan to features and quotas                                 | one-to-many                       | Tiers are data; `tenant_overrides` can add exceptions                                      |
| tenant to hosts, sensors, tokens                            | one-to-many                       | Cascade delete on tenant deletion                                                          |
| rule to alerts                                              | one-to-many                       | Global catalogue; tenants tune through `tenant_rule_overrides`                             |
| alert to case                                               | many-to-many via `case_alerts`    | `alerts.case_id` is a convenience pointer to the primary case                              |
| alert to response tasks                                     | one-to-many                       | Tasks can also come from a playbook run                                                    |
| host to packages, findings, FIM baselines, compliance scans | one-to-many                       | Cascade on host removal                                                                    |
| advisory to findings                                        | one-to-many                       | `advisories` is global; findings are per tenant and host                                   |
| invoice to payments                                         | one-to-many                       | A failed attempt and a later success are two payments for one invoice                      |
| billing_events                                              | standalone, idempotent            | Unique on provider, event id and type                                                      |

## 3. Key design decisions

1. **Tenant isolation.** Every tenant-owned table has `tenant_id` and a row-level-security policy keyed on `app.tenant_id`. The API sets it per request with `SET LOCAL`. Background workers use a separate role that bypasses RLS and must filter by tenant in code. Child tables such as `case_alerts` carry their own `tenant_id` so the policy is simple.
2. **Entitlements are data.** `plans`, `features`, `plan_features`, `plan_quotas` and `tenant_overrides` hold the whole tier matrix. Effective limit = override if present, else plan quota.
3. **Billing is event-sourced.** `billing_events` stores every webhook once; handlers update `subscriptions`, `invoices` and `payments`. Replaying events must give the same state.
4. **Deduplicated alerts.** A partial unique index on `(tenant_id, fingerprint)` for open and acknowledged alerts means repeated hits increment `hit_count` instead of creating new alerts.
5. **Retention per row in ClickHouse.** `retention_days` is written at ingest from the tenant's plan. Downgrade grace is handled by delaying the update of old rows.
6. **Hosts are paused, not deleted, when over limit.** `hosts.status = 'paused'` with `paused_reason = 'over_plan_limit'`.
7. **Encrypted secrets.** Paystack authorization codes, notification channel configs and TOTP secrets are stored encrypted (`*_enc`), never in plain text.
8. **Append-only audit.** The application role has no UPDATE or DELETE on `audit_log`.
9. **Response safety in the schema.** `response_tasks` stores nonce, signature, expiry, approver and rollback link; `allowlist_entries` records what can never be blocked.

---

## 4. Sample objects as stored

### tenants

| id     | name              | slug          | status | plan_code | data_region | created_at             |
| ------ | ----------------- | ------------- | ------ | --------- | ----------- | ---------------------- |
| tnt_01 | Pwani Traders Ltd | pwani-traders | active | silver    | default     | 2026-10-02 08:14:00+03 |

### users and memberships

| users.id | email                      | email_verified_at      | status |
| -------- | -------------------------- | ---------------------- | ------ |
| usr_01   | amina@pwanitraders.example | 2026-10-02 08:20:11+03 | active |
| usr_02   | juma@pwanitraders.example  | 2026-10-03 09:02:45+03 | active |

| memberships.tenant_id | user_id | role    |
| --------------------- | ------- | ------- |
| tnt_01                | usr_01  | owner   |
| tnt_01                | usr_02  | analyst |

### enrollment_tokens (secret never stored)

| id     | tenant_id | label       | token_hash                | scopes          | expires_at | revoked_at |
| ------ | --------- | ----------- | ------------------------- | --------------- | ---------- | ---------- |
| tok_01 | tnt_01    | web servers | `\x9f2c...e41a` (SHA-256) | {enroll,ingest} | null       | null       |

### hosts

```json
{
  "id": "hst_01",
  "tenant_id": "tnt_01",
  "agent_id": "a7c1f0de-5b2e-4c9a-8a77-0e1d3b6f9c10",
  "hostname": "web-01",
  "os_family": "ubuntu",
  "os_version": "22.04",
  "agent_version": "0.4.2",
  "ip_addresses": ["10.0.0.12"],
  "tags": ["web", "production"],
  "status": "online",
  "paused_reason": null,
  "last_seen_at": "2026-11-26T17:41:09+03:00",
  "token_id": "tok_01"
}
```

### Entitlements: plans, features, quotas (excerpt)

| plan_features: plan_code | feature_key       | enabled |
| ------------------------ | ----------------- | ------- |
| free                     | core_rules        | true    |
| silver                   | fim               | true    |
| silver                   | cases             | true    |
| gold                     | vuln_scan         | true    |
| gold                     | response_block_ip | true    |
| diamond                  | playbooks         | true    |

| plan_quotas: plan_code | quota_key           | value       |
| ---------------------- | ------------------- | ----------- |
| free                   | hosts               | 3           |
| free                   | retention_days      | 7           |
| silver                 | hosts               | 15          |
| silver                 | retention_days      | 30          |
| silver                 | detect_interval_min | 5           |
| gold                   | sensors             | 1           |
| diamond                | hosts               | -1 (custom) |

Effective limit lookup: `tenant_overrides` first, then `plan_quotas`.

### subscriptions (Silver, with a scheduled downgrade to Free)

```json
{
  "id": "sub_01",
  "tenant_id": "tnt_01",
  "plan_code": "silver",
  "status": "active",
  "billing_interval": "monthly",
  "current_period_start": "2026-11-02T08:30:00+03:00",
  "current_period_end": "2026-12-02T08:30:00+03:00",
  "cancel_at_period_end": false,
  "pending_plan_code": "free",
  "pending_effective_at": "2026-12-02T08:30:00+03:00",
  "past_due_since": null,
  "paystack_customer_code": "CUS_xxxxxxxx",
  "paystack_subscription_code": null,
  "paystack_authorization_code_enc": "\\x...(encrypted)...",
  "payment_channel": "card"
}
```

### billing_events (webhook, stored once)

```json
{
  "id": "bev_01",
  "tenant_id": "tnt_01",
  "provider": "paystack",
  "provider_event_id": "ref_8f3a2c19",
  "type": "charge.success",
  "payload": {
    "event": "charge.success",
    "data": { "reference": "ref_8f3a2c19", "amount": 290000, "currency": "KES", "channel": "card" }
  },
  "status": "processed",
  "received_at": "2026-11-02T08:30:04+03:00",
  "processed_at": "2026-11-02T08:30:05+03:00"
}
```

Amounts are in minor units, so 290000 means KES 2,900.00 (an example price of KES 2,500.00 plus 16% VAT).

### invoices and payments

| invoices.number | status | amount_minor | tax_minor | currency | period                   | paid_at                |
| --------------- | ------ | ------------ | --------- | -------- | ------------------------ | ---------------------- |
| INV-2026-000041 | paid   | 290000       | 40000     | KES      | 2026-11-02 to 2026-12-02 | 2026-11-02 08:30:05+03 |

| payments.provider_reference | invoice         | channel | amount_minor | status    |
| --------------------------- | --------------- | ------- | ------------ | --------- |
| ref_8f3a2c19                | INV-2026-000041 | card    | 290000       | succeeded |

Convention: `invoices.amount_minor` is the total including tax, and `tax_minor` is the tax portion of it. The payment amount equals the invoice total.

### rules

```json
{
  "id": "rul_01",
  "key": "ssh-bruteforce-v1",
  "version": 1,
  "title": "SSH brute force from a single IP",
  "severity": "high",
  "mitre": ["T1110.001"],
  "min_plan_code": "free",
  "guidance": "Many failed SSH logins came from one address. Check whether any login later succeeded, block the address, and disable password logins if possible.",
  "enabled": true
}
```

### alerts

```json
{
  "id": "alt_01",
  "tenant_id": "tnt_01",
  "rule_id": "rul_01",
  "source": "rule",
  "host_id": "hst_01",
  "severity": "high",
  "status": "open",
  "title": "SSH brute force from 203.0.113.9 on web-01",
  "fingerprint": "sha256:5d1e...c7a0",
  "entity": { "src_ip": "203.0.113.9", "user": "root" },
  "hit_count": 143,
  "first_seen": "2026-11-26T17:20:03+03:00",
  "last_seen": "2026-11-26T17:38:51+03:00",
  "evidence": [
    { "event_id": "evt_a1", "ts": "2026-11-26T17:20:03+03:00" },
    { "event_id": "evt_a2", "ts": "2026-11-26T17:38:51+03:00" }
  ],
  "enrichment": { "abuse_score": 97, "country": "NL", "reports_30d": 412 },
  "assignee_id": "usr_02",
  "case_id": "cas_01"
}
```

### cases, case_alerts, case_timeline

| cases: id | number | title                                     | status        | priority | assignee_id |
| --------- | ------ | ----------------------------------------- | ------------- | -------- | ----------- |
| cas_01    | 12     | Possible SSH compromise attempt on web-01 | investigating | high     | usr_02      |

| case_alerts: case_id | alert_id |
| -------------------- | -------- |
| cas_01               | alt_01   |

| case_timeline: case_id | actor_id | action         | detail                              | at               |
| ---------------------- | -------- | -------------- | ----------------------------------- | ---------------- |
| cas_01                 | usr_02   | alert_added    | {"alert":"alt_01"}                  | 2026-11-26 17:45 |
| cas_01                 | usr_02   | status_changed | {"from":"new","to":"investigating"} | 2026-11-26 17:46 |

### notification_channels and deliveries

| notification_channels: type | name      | min_severity | mode      | config_enc                      |
| --------------------------- | --------- | ------------ | --------- | ------------------------------- |
| slack                       | #security | high         | immediate | `\x...` (encrypted webhook URL) |

| deliveries: alert_id | channel   | status | attempts | sent_at             |
| -------------------- | --------- | ------ | -------- | ------------------- |
| alt_01               | #security | sent   | 1        | 2026-11-26 17:39:02 |

### packages, advisories, vuln_findings

| packages: host | ecosystem    | name           | version            |
| -------------- | ------------ | -------------- | ------------------ |
| hst_01         | Ubuntu:22.04 | openssh-server | 1:8.9p1-3ubuntu0.6 |

| advisories: id | severity | cvss | epss    | in_kev |
| -------------- | -------- | ---- | ------- | ------ |
| CVE-2024-6387  | high     | 8.1  | 0.42000 | false  |

```json
{
  "id": "fnd_01",
  "tenant_id": "tnt_01",
  "host_id": "hst_01",
  "advisory_id": "CVE-2024-6387",
  "package": "openssh-server",
  "installed_version": "1:8.9p1-3ubuntu0.6",
  "fixed_version": "1:8.9p1-3ubuntu0.10",
  "status": "open",
  "first_seen": "2026-11-20T03:10:00+03:00",
  "last_seen": "2026-11-26T03:10:00+03:00"
}
```

(Versions and scores are illustrative. Real values come from your advisory sync.)

### fim_baselines

| host   | path                 | sha256        | mode | owner |
| ------ | -------------------- | ------------- | ---- | ----- |
| hst_01 | /etc/ssh/sshd_config | `3b7e...91fd` | 0644 | root  |

### compliance

| compliance_controls: id | framework        | title                             | severity |
| ----------------------- | ---------------- | --------------------------------- | -------- |
| CIS-UBU2204-5.2.4       | CIS Ubuntu 22.04 | Ensure SSH root login is disabled | high     |

| compliance_scans: id | host   | scanner | score | scanned_at       |
| -------------------- | ------ | ------- | ----- | ---------------- |
| scn_01               | hst_01 | lynis   | 71.00 | 2026-11-24 02:00 |

| compliance_results: scan | control           | status |
| ------------------------ | ----------------- | ------ |
| scn_01                   | CIS-UBU2204-5.2.4 | fail   |

### allowlist_entries and response_tasks

| allowlist_entries: kind | value         | reason               |
| ----------------------- | ------------- | -------------------- |
| cidr                    | 41.89.10.0/24 | Pwani Traders office |

```json
{
  "id": "tsk_01",
  "tenant_id": "tnt_01",
  "host_id": "hst_01",
  "alert_id": "alt_01",
  "action": "block_ip",
  "params": { "ip": "203.0.113.9", "ttl_minutes": 120 },
  "dry_run": false,
  "status": "succeeded",
  "requested_by": "usr_02",
  "approved_by": "usr_01",
  "nonce": "c2f9a1e8b4d0",
  "signature": "\\x...(ed25519)...",
  "expires_at": "2026-11-26T17:55:00+03:00",
  "executed_at": "2026-11-26T17:49:12+03:00",
  "result": { "nft_rule": "added", "exit_code": 0 },
  "auto_expire_at": "2026-11-26T19:49:12+03:00"
}
```

### playbooks

```json
{
  "id": "pbk_01",
  "tenant_id": "tnt_01",
  "name": "Auto-block SSH brute force",
  "enabled": true,
  "mode": "approval",
  "trigger": { "rule_key": "ssh-bruteforce-v1", "min_severity": "high" },
  "conditions": [{ "not_in_allowlist": "entity.src_ip" }],
  "actions": [{ "action": "block_ip", "ttl_minutes": 120 }]
}
```

### audit_log

| id    | tenant | actor_type | actor  | action            | target      | detail                               | at                  |
| ----- | ------ | ---------- | ------ | ----------------- | ----------- | ------------------------------------ | ------------------- |
| 10482 | tnt_01 | user       | usr_02 | response.block_ip | host:hst_01 | {"ip":"203.0.113.9","task":"tsk_01"} | 2026-11-26 17:49:12 |

### usage_daily

| tenant | day        | events    | bytes       | hosts_active | dropped |
| ------ | ---------- | --------- | ----------- | ------------ | ------- |
| tnt_01 | 2026-11-26 | 1,284,550 | 311,204,880 | 6            | 0       |

---

## 5. Sample ClickHouse rows

### sec.events (failed SSH login)

```json
{
  "tenant_id": "tnt_01",
  "ts": "2026-11-26 17:38:51.204",
  "host_id": "hst_01",
  "event_id": "evt_a2",
  "source": "vector.auth",
  "event_category": "authentication",
  "event_action": "login_failed",
  "outcome": "failure",
  "user_name": "root",
  "src_ip": "203.0.113.9",
  "src_port": 51822,
  "dst_port": 22,
  "process_name": "sshd",
  "message": "Failed password for root from 203.0.113.9 port 51822 ssh2",
  "fields": { "auth_method": "password", "service": "sshd" },
  "raw": "Nov 26 17:38:51 web-01 sshd[2211]: Failed password for root from 203.0.113.9 port 51822 ssh2",
  "parse_ok": 1,
  "schema_version": 1,
  "retention_days": 30
}
```

### sec.events (web request)

```json
{
  "tenant_id": "tnt_01",
  "ts": "2026-11-26 17:40:02.017",
  "host_id": "hst_01",
  "source": "vector.nginx",
  "event_category": "web",
  "event_action": "http_request",
  "outcome": "success",
  "src_ip": "198.51.100.23",
  "url_path": "/wp-login.php",
  "http_status": 404,
  "fields": { "method": "GET", "user_agent": "python-requests/2.31", "bytes": "162" },
  "retention_days": 30
}
```

### sec.fim_events

```json
{
  "tenant_id": "tnt_01",
  "ts": "2026-11-26 16:02:44.100",
  "host_id": "hst_01",
  "path": "/etc/ssh/sshd_config",
  "change_type": "modified",
  "old_sha256": "3b7e...91fd",
  "new_sha256": "a90c...22be",
  "user_name": "root",
  "process_name": "vim",
  "retention_days": 30
}
```

### sec.network_events (Suricata alert)

```json
{
  "tenant_id": "tnt_01",
  "ts": "2026-11-26 17:12:09.500",
  "sensor_id": "snr_01",
  "kind": "alert",
  "proto": "tcp",
  "src_ip": "10.0.0.45",
  "src_port": 49822,
  "dst_ip": "185.220.101.7",
  "dst_port": 443,
  "signature_id": 2027865,
  "signature": "Possible command-and-control beaconing (example)",
  "retention_days": 90
}
```

---

## 6. How the pieces connect in one scenario

1. Agent on `hst_01` ships an auth log line to the ingestion API with token `tok_01`.
2. The API resolves `tnt_01`, checks quotas, and queues the event; the writer stores it in `sec.events` with `retention_days` from the plan.
3. The detection worker runs rule `rul_01` for `tnt_01`, finds 143 failures from one IP, and upserts alert `alt_01` using its fingerprint.
4. Notification channel `#security` receives the alert; a delivery row is stored.
5. Analyst `usr_02` creates case `cas_01`; the timeline records each step.
6. A response task `tsk_01` is requested, approved by the owner, signed, polled by the agent, executed, and the result stored.
7. Every step above writes to `audit_log`.

## 7. Practical notes

- `make up` and the staging/production deployment scripts apply the documented PostgreSQL and ClickHouse baseline schemas before starting the API. PostgreSQL records the applied baseline in `schema_migrations`; the deploy script refuses to apply it over unversioned existing tables. ClickHouse DDL is idempotent and reapplied before each application deployment.
- Keep demo seed data separate from schema migrations. Add future schema changes as new, versioned migrations; do not edit the PostgreSQL baseline after it has been applied to a persistent environment.
- Test RLS with two tenants in CI: any query that returns the other tenant's row must fail the build.
- Add indexes only after measuring; the ones in the schema cover the main screens (alerts by status, hosts by status, findings by status).
- For ClickHouse, load-test `sec.events` with 10M rows per tenant before finalizing the ORDER BY and skip indexes.
- Partition PostgreSQL `audit_log` by month once it grows large.
