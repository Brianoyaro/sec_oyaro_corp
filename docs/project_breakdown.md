# Project Breakdown: Affordable Security Monitoring and Incident Management SaaS

A multi-tenant platform that helps small and mid-size businesses detect, understand and respond to security incidents across their IT infrastructure. Fully custom pipeline (no Wazuh), built solo at about 5 hours per day, sold in four tiers: Free, Silver, Gold and Diamond, billed through Paystack.

## 1. Vision and scope

**Problem.** SMEs in the region cannot afford or operate enterprise SIEM tools, yet they hold payment data, customer records and public websites that attackers target.

**Product.** Lightweight agents and an optional network sensor send data to a multi-tenant cloud platform that detects threats with Sigma rules, tracks files, vulnerabilities and configuration drift, and helps customers triage, investigate and respond.

**Principles.**

- Detect first, respond later: response actions are the riskiest feature and ship last.
- Plain-language alerts for non-experts.
- Every limit and feature is data (entitlements), never hard-coded.
- Low resource use on customers' hosts and on your servers.
- Tenant isolation and platform security beat new features.

**Out of scope for v1.** macOS agent, mobile app, SOC-as-a-service staffing, on-premise deployment, machine-learning detection beyond simple baselines, MSP multi-client console (a strong later candidate).

## 2. Architecture

```
CUSTOMER HOSTS                       CUSTOMER NETWORK        YOUR PLATFORM (Docker on VPS)
+---------------------+              +---------------+       +-------------------------------------------+
| Vector  (logs)      |--TLS+token-->|               |       | Ingestion API (FastAPI)                   |
| Osquery (inventory, |--TLS-------->|   Sensor      |------>|   -> Redis Streams (buffer)               |
|  FIM, queries)      |              | Zeek+Suricata |       |   -> Normalizer/Writer -> ClickHouse      |
| Lynis/OpenSCAP      |              +---------------+       | Detection worker (pySigma -> SQL)         |
| Trivy (containers)  |                                      |   -> Alerts, Cases (PostgreSQL)           |
| Response agent (Go) |<---signed tasks (poll)---------------| Vuln engine, Compliance, Playbooks        |
+---------------------+                                      | Entitlements, Billing (Paystack), API, UI |
                                                             +-------------------------------------------+
```

**Data flow.** Sources -> ingestion API -> Redis Streams -> normalizer and batch writer -> ClickHouse -> detection worker -> alerts in PostgreSQL -> notifier and UI -> optional response task -> agent executes -> result logged. Scan results (vulnerability, compliance, FIM) enter through the same ingestion path as typed events.

## 3. Technology stack

| Layer                       | Choice                                                       | Why                                           | Licence note (verify before shipping)                |
| --------------------------- | ------------------------------------------------------------ | --------------------------------------------- | ---------------------------------------------------- |
| Log collection              | Vector                                                       | Tiny footprint, TLS, buffering                | MPL-2.0                                              |
| Endpoint visibility and FIM | Osquery                                                      | SQL over OS state, file events, remote config | Apache-2.0 / GPL-2.0 dual                            |
| Network visibility          | Zeek and Suricata                                            | Metadata plus signature detection             | Zeek BSD; Suricata GPL-2.0 (run as separate process) |
| Vulnerability data          | OSV, distro advisories, CISA KEV, EPSS; Trivy for containers | Free, current data                            | Mostly Apache-2.0 or open data                       |
| External scanning           | Nuclei                                                       | Large community template set                  | MIT                                                  |
| Compliance scans            | Lynis or OpenSCAP                                            | CIS-style checks                              | Lynis GPL-3.0; OpenSCAP LGPL (separate process)      |
| Prevention                  | nftables, CrowdSec                                           | Simple, proven blocking                       | CrowdSec MIT                                         |
| Ingestion and API           | FastAPI (Python)                                             | Fast to build, you know it                    | MIT                                                  |
| Queue                       | Redis Streams                                                | Simple, already needed for caching            | Check current Redis licence terms                    |
| Event storage               | ClickHouse                                                   | Cheap, fast log analytics                     | Apache-2.0                                           |
| Application data            | PostgreSQL with row-level security                           | Tenants, alerts, cases, billing               | PostgreSQL                                           |
| Detection                   | pySigma with a custom ClickHouse backend                     | Reuses public Sigma rules                     | LGPL-2.1                                             |
| Workers                     | Celery or Arq                                                | Scheduling and background jobs                | BSD / MIT                                            |
| Frontend                    | React with a charting library                                | Dashboards, alerts, cases                     | MIT                                                  |
| Payments                    | Paystack                                                     | Cards and mobile money in Kenya               | Commercial                                           |
| Notifications               | SMTP provider, Slack/Teams/webhooks, Africa's Talking SMS    | Reach people where they are                   | Commercial                                           |
| Ops                         | Docker, GitHub Actions, Prometheus, Grafana, restic          | Cheap and standard                            | Open source                                          |

Source licences change, so re-check each one when you start using it, especially anything you modify or redistribute with your agent.

## 4. Core data model (overview)

**PostgreSQL:** tenants, users, memberships, enrollment_tokens, hosts, sensors, plans, features, plan_features, quotas, subscriptions, billing_events, invoices, usage_daily, rules, rule_versions, tenant_rule_overrides, suppressions, alerts, alert_events, cases, case_items, comments, notifications, response_tasks, playbooks, playbook_runs, packages, vulnerabilities, findings, compliance_controls, compliance_results, audit_log.

**ClickHouse:** events (tenant_id, ts, host_id, category, action, outcome, user, src_ip, raw ...), network_events, fim_events, plus materialized views for dashboards. Ordered by tenant and time; monthly partitions.

## 5. Tiers and entitlement matrix

Starting hypothesis, to be tuned in story E16-04. Numbers are limits per tenant.

| Capability                | Free            | Silver                | Gold                 | Diamond                            |
| ------------------------- | --------------- | --------------------- | -------------------- | ---------------------------------- |
| Monitored hosts           | 3               | 15                    | 50                   | 200+ (custom)                      |
| Users                     | 1               | 3                     | 10                   | Unlimited                          |
| Retention                 | 7 days          | 30 days               | 90 days              | 365 days                           |
| Detection frequency       | 15 min          | 5 min                 | 1 min                | 1 min                              |
| Rules                     | Core Linux pack | Full packs, tuning    | + custom Sigma       | + anomaly baselines                |
| Log search and export     | Alerts only     | Full search, CSV      | Full                 | Full                               |
| Notifications             | Email           | + Slack/Teams/webhook | + SMS                | + escalation and SLA               |
| Case management           | No              | Yes                   | Yes + PDF reports    | Yes + SLA                          |
| File integrity monitoring | No              | Default paths         | Custom paths         | Custom paths                       |
| Vulnerability scanning    | No              | No                    | Hosts and containers | + external web scans               |
| Compliance checks         | No              | No                    | CIS scans and scores | + framework PDF reports            |
| Network sensors           | 0               | 0                     | 1                    | 5                                  |
| Windows agent             | No              | No                    | Yes                  | Yes                                |
| Prevention and response   | No              | No                    | Block IP, CrowdSec   | Host actions, playbooks, approvals |
| API access                | No              | No                    | Read-only            | Full                               |
| Support                   | Community       | Email                 | Priority email       | Priority and onboarding            |

**How entitlements work.** `plans`, `features`, `plan_features` and `quotas` tables hold the matrix. A single service answers `can(tenant, feature)` and `limit(tenant, quota)`, with caching and invalidation on plan change. Enforcement points: ingestion (hosts, volume), detection worker (rule packs, frequency), response layer (actions), API (402 with upgrade hint) and UI (locked-feature previews).

## 6. Billing design (Paystack)

**Decision to verify first (story E13-01).** As far as I know, Paystack subscriptions are tied to a plan and cannot be switched in place, and it does not prorate. The recommended architecture is therefore: **your own subscription state machine as the source of truth, with Paystack used as the payment rail** (checkout, saved card authorization, charges, webhooks). If the spike shows native subscriptions handle your needs, use them for plain renewals and keep your own logic for plan changes.

**States:** trialing, active, past_due, canceling, downgraded (Free), canceled.

| Event                 | Behaviour                                                                                     |
| --------------------- | --------------------------------------------------------------------------------------------- |
| Signup                | Free plan, no card                                                                            |
| First payment         | Verified webhook activates the plan; the card authorization token is stored                   |
| Renewal success       | Period extends; invoice created                                                               |
| Renewal failure       | `past_due` for 7 days with reminders on days 0, 3, 5, 7; features stay on                     |
| Still unpaid on day 7 | Downgrade to Free using the downgrade rules below                                             |
| Upgrade               | Immediate. Charge = price difference x remaining days / period days. Period dates unchanged   |
| Downgrade             | Scheduled for period end. Customer picks hosts to keep; surplus hosts are paused, not deleted |
| Retention shrink      | TTL change applied 14 days after the downgrade; data read-only for 30 days                    |
| Cancel                | `canceling` until period end, then Free                                                       |
| M-Pesa payer          | Mobile money charge or payment link each cycle, reminder before renewal, same dunning rules   |

**Rules that prevent trouble.**

- Never change a plan on the browser redirect; only on a verified webhook or server-side verification.
- Verify the `x-paystack-signature` header (HMAC SHA512 of the raw body) before processing.
- Process webhooks idempotently using the event or reference id; store every event.
- Amounts are in the currency subunit; test rounding.
- Keep a reconciliation job comparing your records with Paystack transactions daily.
- Confirm VAT and e-invoicing duties (KRA eTIMS) with an accountant before charging.

## 7. Security and privacy of the platform itself

- Tenant isolation: PostgreSQL row-level security, a forced tenant filter in all ClickHouse queries, and CI tests that attempt cross-tenant reads.
- Agent channel: TLS, hashed revocable tokens, no inbound ports on customer hosts.
- Response channel: ed25519-signed tasks with nonce and expiry, fixed action allowlist, allowlisted IPs that can never be blocked, global kill switch.
- Admin impersonation: read-only, time-limited, audited.
- Legal: Kenya Data Protection Act 2019 registration and processor agreements, data residency decision, terms covering scanning and automated response.
- External penetration test before the Gold launch.

## 8. Infrastructure and sizing

- **MVP:** one VPS with 4 vCPU and 8 GB RAM running everything in Docker (ClickHouse about 2-3 GB, PostgreSQL about 1 GB, Redis about 0.5 GB, API and workers about 2 GB).
- **Scale triggers:** move ClickHouse to its own node when CPU stays above 60% or ingestion lag exceeds 60 seconds; add a second worker when detection runs slip behind schedule.
- **Free-tier cost control:** 3 hosts, 7-day retention, event caps and email verification keep abuse and cost low.
- **Backups:** nightly encrypted offsite backups for PostgreSQL and ClickHouse; restore drills quarterly.

## 9. Phases and timeline

Estimates assume 8 story points per week (5 focused hours a day, about 4.4 hours per point) and a 30% buffer for unknowns. Treat them as planning numbers, not promises.

| Phase                                          | Stories | Points | Weeks (base) | Weeks (+buffer) | Cumulative weeks | Cumulative months |
| ---------------------------------------------- | ------- | ------ | ------------ | --------------- | ---------------- | ----------------- |
| Phase 0: Foundation and validation             | 5       | 19     | 2.4          | 3.1             | 3                | 0.7               |
| Phase 1: MVP (Free tier)                       | 23      | 139    | 17.4         | 22.6            | 26               | 5.9               |
| Phase 2: Silver tier and billing (paid launch) | 38      | 202    | 25.2         | 32.8            | 58               | 13.5              |
| Phase 3: Gold tier                             | 19      | 138    | 17.2         | 22.4            | 81               | 18.6              |
| Phase 4: Diamond tier                          | 9       | 64     | 8.0          | 10.4            | 91               | 21.0              |
| **Total**                                      | 94      | 562    | 70.2         | 91.3            | 91               | 21.0              |

**Phase exit criteria**

- **Phase 0:** 10 customer interviews done; CI/CD, backups and threat model in place.
- **Phase 1 (MVP):** 3-5 pilot tenants send real data for 4 weeks with no data loss; core rules show an acceptable false-positive rate; onboarding takes under 10 minutes.
- **Phase 2:** Free and Silver are live with Paystack billing; upgrade, downgrade, dunning and M-Pesa flows tested end-to-end; privacy and legal basics complete.
- **Phase 3:** Gold features live after the external penetration test; vulnerability false-positive rate reviewed on pilot hosts.
- **Phase 4:** Diamond response features run in dry-run first on pilot customers; approvals and kill switch proven before any auto-action is enabled.

**Suggested ordering inside phases.** Entitlements before extra features. Billing before the first paid customer, but after pilots confirm what they will pay for. Response actions last.

## 10. Epic overview

| Epic | Name                                             | Stories | Points | Phases     |
| ---- | ------------------------------------------------ | ------- | ------ | ---------- |
| E01  | Platform foundation and DevOps                   | 4       | 16     | 0, 1       |
| E02  | Multi-tenancy, authentication and access control | 6       | 31     | 1, 2       |
| E03  | Plans, entitlements and quotas                   | 5       | 21     | 1, 2       |
| E04  | Collection agents                                | 6       | 40     | 1, 2, 3, 4 |
| E05  | Ingestion pipeline                               | 5       | 34     | 1, 2       |
| E06  | Detection engine                                 | 8       | 60     | 1, 2, 3, 4 |
| E07  | Alerts and incident management                   | 7       | 42     | 1, 2, 3, 4 |
| E08  | File integrity monitoring (FIM)                  | 4       | 22     | 2, 3       |
| E09  | Vulnerability management                         | 5       | 42     | 3, 4       |
| E10  | Compliance checks                                | 3       | 21     | 3, 4       |
| E11  | Network visibility                               | 5       | 34     | 3, 4       |
| E12  | Prevention and response                          | 6       | 52     | 3, 4       |
| E13  | Billing and subscriptions (Paystack)             | 12      | 69     | 2          |
| E14  | Dashboard, onboarding and operator console       | 6       | 29     | 1, 2       |
| E15  | Platform security, privacy and legal             | 7       | 30     | 0, 1, 2, 3 |
| E16  | Customer validation and launch                   | 5       | 19     | 0, 1, 2    |

## 11. Risks and mitigations

| Risk                                | Impact                            | Mitigation                                                                    |
| ----------------------------------- | --------------------------------- | ----------------------------------------------------------------------------- |
| Scope creep                         | Never ships                       | Phase gates; pilots decide what is built next                                 |
| False positives                     | Customers ignore alerts and churn | Curated rules with fixtures, suppression tools, pilot tuning                  |
| Tenant data leak                    | Existential                       | RLS, forced filters, isolation tests, pen test                                |
| Response action causes an outage    | Liability and trust loss          | Dry-run, approvals, allowlists, blast-radius limits, kill switch, legal terms |
| Unauthorized scanning               | Legal exposure                    | Domain verification, safe templates only                                      |
| Solo founder bottleneck             | Slow support and burnout          | Admin console, automation, status page, support hours by tier                 |
| ClickHouse operations               | Downtime or data loss             | Backups, monitoring, restore drills, simple schema                            |
| Paystack limits (recurring, M-Pesa) | Billing friction                  | Early spike, own state machine, reminders for mobile money                    |
| Free-tier abuse or cost             | Margin erosion                    | Caps, verification, rate limits                                               |
| Licence surprises                   | Forced rewrites                   | Licence review per component; run copyleft tools as separate processes        |
| Weak demand                         | Wasted effort                     | Interviews in Phase 0, pilots in Phase 1, pricing tests in Phase 2            |

## 12. Open decisions

1. Hosting region and cross-border data transfer approach under the Data Protection Act.
2. Paystack architecture (native subscriptions versus own scheduler) after the E13-01 spike.
3. Final tier contents and KES prices after discovery and pricing tests.
4. WhatsApp notifications: skipped in v1 because of per-message costs; revisit later.
5. MSP multi-client console: strong Phase 5 candidate.
6. Brand name, domain and company registration.

## 13. Jira import guide

1. In Jira, go to **Settings > System > External system import > CSV** (or the import option in your project).
2. Upload `jira_import.csv` (UTF-8, comma-separated).
3. Map fields: **Issue Id** to Issue Id, **Parent** to Parent, **Issue Type**, **Summary**, **Description**, **Priority**, **Story point estimate** to your story points field, and map all three **Labels** columns to Labels.
4. The CSV uses issue type **Subtask**. If your instance calls it **Sub-task**, map the value during import.
5. The **Epic Name** column is only needed by classic company-managed projects; ignore it elsewhere.
6. Import into a test project first and check that Epic > Story > Subtask hierarchy appears correctly. If the hierarchy does not import, import epics first and use the Epic link and Parent mapping instructions for your Jira type.
7. Create sprints after import, using the `phase-N` labels to build the first board filter.
8. Labels on every issue: `saas-security` (epics), `phase-N`, `tier-X` and the epic code, so you can filter by phase, tier or epic.

## 14. Working agreements

- Weekly: plan to about 8 points, demo to yourself, update the risk table.
- Monthly: review pilot feedback and revisit tier contents.
- Every feature merges with entitlement tests and tenant-isolation tests.
- Keep a decision log (ADR) for billing, storage, agent channel and licensing choices.
