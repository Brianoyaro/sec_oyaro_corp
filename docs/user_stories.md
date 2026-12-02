# User Stories: Affordable Security Monitoring and Incident Management SaaS

**16 epics, 94 user stories, 358 subtasks, 562 story points.** Every story has acceptance criteria and subtasks. The same content is in `jira_import.csv`.

## Personas

- **Business owner** (non-technical SME owner): wants plain answers, low cost, no jargon.
- **IT admin** (one-person IT, or an MSP engineer): installs agents, fixes findings.
- **Analyst** (security-minded staff, or the same IT admin wearing another hat): triages alerts and cases.
- **Platform operator / founder** (you): runs, supports and bills the platform.
- **Detection engineer** (also you): writes and maintains rules and parsers.
- **Agent** (software actor): sends data to, and receives tasks from, the platform.

## Tier legend

Tier tags: **Platform** = needed by every tier; **Free / Silver / Gold / Diamond** = the lowest tier that receives the feature (higher tiers include it).

## Definition of Ready

- Story has acceptance criteria and a tier tag
- Dependencies are identified
- It fits in one week of work, or it is split

## Definition of Done

- Acceptance criteria demonstrated on staging
- Unit and integration tests pass in CI
- Tenant-isolation tests still pass
- Entitlement check exists and is tested for each tier (if tier-gated)
- Metrics and logs added; documentation updated
- No new high or critical findings from security scans

## Story index

| ID     | Story                                            | Tier                 | Phase | Points |
| ------ | ------------------------------------------------ | -------------------- | ----- | ------ |
| E01-01 | Monorepo and one-command dev environment         | Platform (all tiers) | 0     | 3      |
| E01-02 | CI/CD pipeline to VPS                            | Platform (all tiers) | 0     | 5      |
| E01-03 | Observability and secrets management             | Platform (all tiers) | 0     | 5      |
| E01-04 | Backups and disaster recovery                    | Platform (all tiers) | 1     | 3      |
| E02-01 | Tenant signup and email verification             | Free                 | 1     | 5      |
| E02-02 | Login, sessions and two-factor authentication    | Platform (all tiers) | 1     | 5      |
| E02-03 | Tenant isolation enforcement                     | Platform (all tiers) | 1     | 8      |
| E02-04 | Enrollment tokens and API keys                   | Platform (all tiers) | 1     | 5      |
| E02-05 | Role-based access control                        | Silver               | 2     | 5      |
| E02-06 | Audit log                                        | Silver               | 2     | 3      |
| E03-01 | Plan and feature-flag schema                     | Platform (all tiers) | 1     | 5      |
| E03-02 | Entitlement middleware                           | Platform (all tiers) | 1     | 5      |
| E03-03 | Host and volume quota enforcement                | Platform (all tiers) | 2     | 5      |
| E03-04 | Usage metering and dashboard                     | Platform (all tiers) | 2     | 3      |
| E03-05 | Retention enforcement per tier                   | Platform (all tiers) | 2     | 3      |
| E04-01 | Linux log collector installer (Vector)           | Free                 | 1     | 8      |
| E04-02 | Host heartbeat and offline detection             | Free                 | 1     | 3      |
| E04-03 | Osquery TLS enrollment                           | Silver               | 2     | 8      |
| E04-04 | Agent configuration management and updates       | Silver               | 2     | 5      |
| E04-05 | Windows agent support                            | Gold                 | 3     | 13     |
| E04-06 | Agent tamper detection                           | Diamond              | 4     | 3      |
| E05-01 | Ingestion API                                    | Platform (all tiers) | 1     | 8      |
| E05-02 | Event normalization and parsers                  | Platform (all tiers) | 1     | 8      |
| E05-03 | Queue and ClickHouse writer                      | Platform (all tiers) | 1     | 8      |
| E05-04 | ClickHouse schema and partitioning               | Platform (all tiers) | 1     | 5      |
| E05-05 | Log search                                       | Silver               | 2     | 5      |
| E06-01 | Sigma to ClickHouse compiler                     | Platform (all tiers) | 1     | 13     |
| E06-02 | Scheduled detection runner                       | Platform (all tiers) | 1     | 8      |
| E06-03 | Core Linux rule pack                             | Free                 | 1     | 8      |
| E06-04 | Alert deduplication and grouping                 | Platform (all tiers) | 1     | 5      |
| E06-05 | Rule management and tuning                       | Silver               | 2     | 8      |
| E06-06 | Threat-intelligence enrichment                   | Silver               | 2     | 5      |
| E06-07 | Rule pack QA and release pipeline                | Gold                 | 3     | 5      |
| E06-08 | Statistical anomaly baselines                    | Diamond              | 4     | 8      |
| E07-01 | Alert list and detail UI                         | Free                 | 1     | 8      |
| E07-02 | Email notifications                              | Free                 | 1     | 3      |
| E07-03 | Slack, Teams and webhook notifications           | Silver               | 2     | 5      |
| E07-04 | Case management                                  | Silver               | 2     | 13     |
| E07-05 | SMS alerts                                       | Gold                 | 3     | 3      |
| E07-06 | Incident report export                           | Gold                 | 3     | 5      |
| E07-07 | Escalation and SLA policies                      | Diamond              | 4     | 5      |
| E08-01 | FIM policy and collection                        | Silver               | 2     | 8      |
| E08-02 | FIM baseline and change detection                | Silver               | 2     | 8      |
| E08-03 | FIM review workflow                              | Silver               | 2     | 3      |
| E08-04 | Custom FIM paths                                 | Gold                 | 3     | 3      |
| E09-01 | Software inventory collection                    | Gold                 | 3     | 5      |
| E09-02 | Vulnerability matching service                   | Gold                 | 3     | 13     |
| E09-03 | Container image scanning                         | Gold                 | 3     | 8      |
| E09-04 | External web scanning (Nuclei)                   | Diamond              | 4     | 8      |
| E09-05 | Vulnerability dashboard and remediation tracking | Gold                 | 3     | 8      |
| E10-01 | CIS benchmark scanning                           | Gold                 | 3     | 8      |
| E10-02 | Compliance score and remediation guidance        | Gold                 | 3     | 5      |
| E10-03 | Framework mapping and PDF reports                | Diamond              | 4     | 8      |
| E11-01 | Network sensor package                           | Gold                 | 3     | 13     |
| E11-02 | Network log ingestion and parsing                | Gold                 | 3     | 5      |
| E11-03 | Network detection rules                          | Gold                 | 3     | 8      |
| E11-04 | Network dashboards and asset discovery           | Gold                 | 3     | 5      |
| E11-05 | Multi-sensor management                          | Diamond              | 4     | 3      |
| E12-01 | Response agent and signed task channel           | Gold                 | 3     | 13     |
| E12-02 | Block IP from an alert                           | Gold                 | 3     | 5      |
| E12-03 | CrowdSec integration                             | Gold                 | 3     | 5      |
| E12-04 | Host response actions                            | Diamond              | 4     | 8      |
| E12-05 | Approvals, safeguards and response audit         | Diamond              | 4     | 8      |
| E12-06 | Playbook engine                                  | Diamond              | 4     | 13     |
| E13-01 | Paystack capability spike and billing ADR        | Platform (all tiers) | 2     | 3      |
| E13-02 | Plans and prices in Paystack                     | Platform (all tiers) | 2     | 3      |
| E13-03 | Checkout and subscription creation               | Platform (all tiers) | 2     | 8      |
| E13-04 | Webhook handler                                  | Platform (all tiers) | 2     | 8      |
| E13-05 | Subscription state machine                       | Platform (all tiers) | 2     | 8      |
| E13-06 | Upgrade with proration                           | Platform (all tiers) | 2     | 8      |
| E13-07 | Downgrade and cancellation flow                  | Platform (all tiers) | 2     | 8      |
| E13-08 | Dunning and failed payments                      | Platform (all tiers) | 2     | 5      |
| E13-09 | Invoices, receipts and tax                       | Platform (all tiers) | 2     | 5      |
| E13-10 | M-Pesa and non-card payments                     | Platform (all tiers) | 2     | 5      |
| E13-11 | Billing portal                                   | Platform (all tiers) | 2     | 5      |
| E13-12 | Trials, coupons and annual plans                 | Platform (all tiers) | 2     | 3      |
| E14-01 | Onboarding wizard                                | Free                 | 1     | 5      |
| E14-02 | Security overview dashboard                      | Free                 | 1     | 5      |
| E14-03 | Host inventory and health                        | Silver               | 2     | 5      |
| E14-04 | Settings and notification preferences            | Platform (all tiers) | 2     | 3      |
| E14-05 | Upgrade prompts and locked-feature experience    | Free                 | 2     | 3      |
| E14-06 | Operator admin console                           | Platform (all tiers) | 2     | 8      |
| E15-01 | Threat model and secure SDLC                     | Platform (all tiers) | 0     | 3      |
| E15-02 | Kenya Data Protection Act compliance             | Platform (all tiers) | 2     | 5      |
| E15-03 | Encryption and key management                    | Platform (all tiers) | 2     | 5      |
| E15-04 | Rate limiting and abuse protection               | Platform (all tiers) | 1     | 3      |
| E15-05 | Terms of service, acceptable use and SLA         | Platform (all tiers) | 2     | 3      |
| E15-06 | Data export and account deletion                 | Platform (all tiers) | 2     | 3      |
| E15-07 | External penetration test and remediation        | Platform (all tiers) | 3     | 8      |
| E16-01 | Customer discovery interviews                    | Platform (all tiers) | 0     | 3      |
| E16-02 | Design-partner pilot                             | Free                 | 1     | 5      |
| E16-03 | Landing page and documentation site              | Platform (all tiers) | 2     | 5      |
| E16-04 | Pricing validation and tier tuning               | Platform (all tiers) | 2     | 3      |
| E16-05 | Support workflow and status page                 | Platform (all tiers) | 2     | 3      |

---

## E01: Platform foundation and DevOps

_Repeatable builds, deploys, observability and backups so a solo founder can run the platform reliably._ (4 stories, 16 points)

### E01-01 Monorepo and one-command dev environment

**As a** developer, **I want** a monorepo with a docker-compose dev stack **so that** I can run and test the whole platform locally with one command.

- Tier: Platform (all tiers)
- Phase 0: Foundation and validation
- Priority: High
- Points: 3

**Acceptance criteria**

- [ ] `make up` starts Postgres, ClickHouse, Redis, API and UI with healthchecks
- [ ] Seed script creates a demo tenant with sample events
- [ ] README gets a new developer running in under 10 steps

**Subtasks**

- [ ] Create repo layout (agent, ingest, detect, scanners, response, billing, ui, docs)
- [ ] Write docker-compose with healthchecks and volumes
- [ ] Add Makefile and seed script
- [ ] Configure linters, formatters and pre-commit hooks

### E01-02 CI/CD pipeline to VPS

**As a** developer, **I want** GitHub Actions to test, build and deploy via Docker **so that** releases are repeatable and low-risk.

- Tier: Platform (all tiers)
- Phase 0: Foundation and validation
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] Pull requests run lint and tests and block merge on failure
- [ ] Merge to main deploys to staging automatically; production needs a manual approval
- [ ] Rollback to the previous image takes one command

**Subtasks**

- [ ] Workflow for lint and unit tests
- [ ] Build and push images to a container registry
- [ ] SSH deploy script using docker compose
- [ ] Separate staging and production environments
- [ ] Rollback script and runbook

### E01-03 Observability and secrets management

**As a** platform operator, **I want** metrics, uptime alerts and managed secrets **so that** I know when something breaks and no secret lives in the repo.

- Tier: Platform (all tiers)
- Phase 0: Foundation and validation
- Priority: Medium
- Points: 5

**Acceptance criteria**

- [ ] Prometheus and Grafana show API latency, queue lag and ClickHouse health
- [ ] Uptime alerts reach my phone within 2 minutes of an outage
- [ ] Secrets are encrypted (sops or Docker secrets) and rotated without redeploying code

**Subtasks**

- [ ] Structured JSON logging
- [ ] Prometheus metrics endpoints on every service
- [ ] Grafana dashboards for the platform
- [ ] Uptime monitor and phone alerting
- [ ] Secrets management with sops/age

### E01-04 Backups and disaster recovery

**As a** platform operator, **I want** automated offsite backups with tested restores **so that** a disk failure or bad migration cannot destroy customer data.

- Tier: Platform (all tiers)
- Phase 1: MVP (Free tier)
- Priority: Medium
- Points: 3

**Acceptance criteria**

- [ ] Nightly Postgres dump and ClickHouse backup go to an offsite encrypted repository
- [ ] A full restore is rehearsed on a clean machine and timed
- [ ] Backup failures alert me

**Subtasks**

- [ ] Backup scripts for Postgres and ClickHouse
- [ ] Offsite encrypted repository with retention policy
- [ ] Restore runbook and quarterly drill
- [ ] Failure alerting

---

## E02: Multi-tenancy, authentication and access control

_Safe tenant onboarding and strict isolation of every customer's data._ (6 stories, 31 points)

### E02-01 Tenant signup and email verification

**As a** business owner, **I want** to sign up and verify my email **so that** I can start monitoring my servers on the Free plan.

- Tier: Free
- Phase 1: MVP (Free tier)
- Priority: Highest
- Points: 5

**Acceptance criteria**

- [ ] Signup creates a tenant on the Free plan and an owner user
- [ ] Login is blocked until the email is verified
- [ ] Duplicate emails and disposable domains are rejected

**Subtasks**

- [ ] Tenants and users schema with migrations
- [ ] Signup API and validation
- [ ] Verification email and token expiry
- [ ] Signup and verify pages in the UI

### E02-02 Login, sessions and two-factor authentication

**As a** user, **I want** secure login with optional 2FA **so that** my account and the data behind it are protected.

- Tier: Platform (all tiers)
- Phase 1: MVP (Free tier)
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] Short-lived access tokens with refresh rotation
- [ ] TOTP 2FA can be enabled, and is mandatory for owners on paid plans
- [ ] Login is rate-limited with temporary lockout

**Subtasks**

- [ ] Auth endpoints and token handling
- [ ] TOTP enrollment and recovery codes
- [ ] Rate limiting and lockout
- [ ] Password reset flow

### E02-03 Tenant isolation enforcement

**As a** business owner, **I want** a guarantee that no other customer can see my data **so that** I can trust the platform with my logs.

- Tier: Platform (all tiers)
- Phase 1: MVP (Free tier)
- Priority: Highest
- Points: 8

**Acceptance criteria**

- [ ] Postgres queries are tenant-scoped through row-level security
- [ ] Every ClickHouse query passes through a layer that forces the tenant filter
- [ ] An automated cross-tenant test suite fails the build on any leak

**Subtasks**

- [ ] Write the threat model for tenant data
- [ ] Postgres RLS policies and tests
- [ ] ClickHouse tenant-filter query layer
- [ ] Cross-tenant penetration test suite in CI

### E02-04 Enrollment tokens and API keys

**As a** IT admin, **I want** revocable tokens to enroll hosts and call the API **so that** I control which machines send data.

- Tier: Platform (all tiers)
- Phase 1: MVP (Free tier)
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] Tokens are hashed at rest and shown only once
- [ ] Revoking a token stops its hosts within 60 seconds
- [ ] Tokens are scoped (enroll, ingest, read)

**Subtasks**

- [ ] Token model and hashing
- [ ] Token management UI
- [ ] Revocation check in ingestion path
- [ ] Scope enforcement tests

### E02-05 Role-based access control

**As a** business owner, **I want** owner, admin, analyst and viewer roles **so that** staff only do what their job needs.

- Tier: Silver
- Phase 2: Silver tier and billing (paid launch)
- Priority: Medium
- Points: 5

**Acceptance criteria**

- [ ] Viewers cannot change settings or triage alerts
- [ ] Analysts can triage and manage cases but not billing
- [ ] Every API route declares its required role

**Subtasks**

- [ ] Roles and permissions model
- [ ] Route-level enforcement
- [ ] Team management UI with invitations
- [ ] Role tests

### E02-06 Audit log

**As a** business owner, **I want** an immutable log of administrative actions **so that** I can see who changed what and when.

- Tier: Silver
- Phase 2: Silver tier and billing (paid launch)
- Priority: Medium
- Points: 3

**Acceptance criteria**

- [ ] Logins, setting changes, token changes, plan changes and response actions are logged
- [ ] Entries cannot be edited or deleted through the API
- [ ] Owners can filter and export the log

**Subtasks**

- [ ] Audit event schema
- [ ] Write-path helper used by all modules
- [ ] Audit log UI and export

---

## E03: Plans, entitlements and quotas

_One codebase, four tiers: every feature and limit is controlled by data, not code branches._ (5 stories, 21 points)

### E03-01 Plan and feature-flag schema

**As a** platform operator, **I want** plans, features and quotas stored as data **so that** I can change tier contents without a deploy.

- Tier: Platform (all tiers)
- Phase 1: MVP (Free tier)
- Priority: Highest
- Points: 5

**Acceptance criteria**

- [ ] Free, Silver, Gold and Diamond are seeded with feature flags and quotas (hosts, retention, users, sensors)
- [ ] `can(tenant, feature)` and `limit(tenant, quota)` helpers exist
- [ ] Changing a plan row takes effect within 5 minutes

**Subtasks**

- [ ] Schema: plans, features, plan_features, quotas, tenant_plan
- [ ] Seed migration with the tier matrix
- [ ] Entitlement service with caching
- [ ] Unit tests for edge cases

### E03-02 Entitlement middleware

**As a** platform operator, **I want** limits enforced at ingestion, detection, response and UI **so that** locked features are really locked.

- Tier: Platform (all tiers)
- Phase 1: MVP (Free tier)
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] Calling a feature outside the plan returns 402 with an upgrade hint
- [ ] Entitlement cache is invalidated on plan change
- [ ] Each enforcement point has an automated test per tier

**Subtasks**

- [ ] API middleware and decorators
- [ ] Detection worker rule-pack filtering by plan
- [ ] Response action gating
- [ ] UI feature gating hook
- [ ] Per-tier integration tests

### E03-03 Host and volume quota enforcement

**As a** platform operator, **I want** graceful handling of hosts and events over the plan limit **so that** cost stays bounded without surprising customers.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] Hosts above the limit are refused with a clear message
- [ ] Warning emails at 80% and 100% of daily event volume
- [ ] Over-limit events are dropped lowest severity first, never crashing ingestion

**Subtasks**

- [ ] Host count check at enrollment
- [ ] Daily event counters in Redis
- [ ] Drop and sampling policy
- [ ] Quota warning emails

### E03-04 Usage metering and dashboard

**As a** IT admin, **I want** to see hosts, events and storage against my plan **so that** I know when to upgrade.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: Medium
- Points: 3

**Acceptance criteria**

- [ ] Daily usage per tenant is recorded
- [ ] Usage page shows consumption versus limits
- [ ] Operator view lists top consumers

**Subtasks**

- [ ] usage_daily table and aggregation job
- [ ] Usage UI
- [ ] Operator report

### E03-05 Retention enforcement per tier

**As a** platform operator, **I want** event TTL driven by the tenant's plan **so that** storage cost matches what customers pay.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: Medium
- Points: 3

**Acceptance criteria**

- [ ] ClickHouse TTL differs per tier
- [ ] A plan change updates retention after the downgrade grace period
- [ ] Purge jobs are logged

**Subtasks**

- [ ] Per-tenant TTL strategy (TTL with tenant-tier column or scheduled deletes)
- [ ] Grace-period scheduler
- [ ] Purge audit log

---

## E04: Collection agents

_Lightweight, secure collection on customer machines with simple installation._ (6 stories, 40 points)

### E04-01 Linux log collector installer (Vector)

**As a** IT admin, **I want** a one-line install that starts shipping logs **so that** I can onboard a server in under 5 minutes.

- Tier: Free
- Phase 1: MVP (Free tier)
- Priority: Highest
- Points: 8

**Acceptance criteria**

- [ ] The install script takes an enrollment token and installs Vector as a systemd service
- [ ] auth.log, syslog and web server logs ship over TLS
- [ ] Works on Ubuntu, Debian and Rocky/RHEL; uninstall script removes everything

**Subtasks**

- [ ] Vector config templates
- [ ] install.sh and uninstall.sh
- [ ] systemd unit and permissions
- [ ] TLS and token authentication
- [ ] Test matrix on three distros

### E04-02 Host heartbeat and offline detection

**As a** IT admin, **I want** to know when a monitored host stops reporting **so that** a silent host is not mistaken for a healthy one.

- Tier: Free
- Phase 1: MVP (Free tier)
- Priority: High
- Points: 3

**Acceptance criteria**

- [ ] Heartbeat every 60 seconds
- [ ] Host shows offline after 5 minutes of silence
- [ ] Offline hosts generate an alert on Silver and above

**Subtasks**

- [ ] Heartbeat event and endpoint
- [ ] Offline sweeper job
- [ ] Host status in UI

### E04-03 Osquery TLS enrollment

**As a** IT admin, **I want** osquery agents enrolling against the platform **so that** I get inventory, FIM and on-demand queries.

- Tier: Silver
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 8

**Acceptance criteria**

- [ ] Platform implements osquery TLS enroll, config, log and distributed endpoints
- [ ] Config is delivered per tenant and tier
- [ ] Results flow into the ingestion pipeline

**Subtasks**

- [ ] Osquery TLS endpoints in FastAPI
- [ ] Node key management
- [ ] Config generator per plan
- [ ] Result normalization
- [ ] Install script extension

### E04-04 Agent configuration management and updates

**As a** platform operator, **I want** versioned configs and a safe update channel **so that** I can fix or improve agents without visiting customers.

- Tier: Silver
- Phase 2: Silver tier and billing (paid launch)
- Priority: Medium
- Points: 5

**Acceptance criteria**

- [ ] Configs are versioned and signed
- [ ] Updates roll out in stages and can be halted
- [ ] Agents report their version and config hash

**Subtasks**

- [ ] Config versioning
- [ ] Signing and verification
- [ ] Staged rollout controls
- [ ] Agent version dashboard

### E04-05 Windows agent support

**As a** IT admin, **I want** to monitor Windows servers and workstations **so that** my whole estate is covered.

- Tier: Gold
- Phase 3: Gold tier
- Priority: Medium
- Points: 13

**Acceptance criteria**

- [ ] Windows Event Log shipped (security, system, PowerShell)
- [ ] MSI installer with enrollment token
- [ ] Windows detection rules in the Gold pack

**Subtasks**

- [ ] Vector Windows config
- [ ] Osquery on Windows
- [ ] MSI packaging and signing
- [ ] Windows field mapping and rules
- [ ] Test matrix (Server 2019/2022, Windows 11)

### E04-06 Agent tamper detection

**As a** business owner, **I want** an alert if monitoring is disabled or altered **so that** an attacker cannot quietly blind me.

- Tier: Diamond
- Phase 4: Diamond tier
- Priority: Low
- Points: 3

**Acceptance criteria**

- [ ] Alert when agent service stops or config hash changes
- [ ] Alert when heartbeat is replayed or spoofed
- [ ] Tamper alerts are high severity

**Subtasks**

- [ ] Config hash reporting
- [ ] Service state reporting
- [ ] Tamper rules

---

## E05: Ingestion pipeline

_Reliable, fast path from agents to queryable storage._ (5 stories, 34 points)

### E05-01 Ingestion API

**As a** agent, **I want** a batch endpoint that accepts compressed events **so that** data arrives efficiently and securely.

- Tier: Platform (all tiers)
- Phase 1: MVP (Free tier)
- Priority: Highest
- Points: 8

**Acceptance criteria**

- [ ] POST /v1/events accepts gzip batches and returns 202
- [ ] Tenant is derived from the token, never from the payload
- [ ] Sustains 1,000 events/second on a 2 vCPU VM; oversized or malformed batches are rejected

**Subtasks**

- [ ] FastAPI endpoint and schema validation
- [ ] Token authentication and tenant resolution
- [ ] Size limits and rate limits
- [ ] Load test and tuning

### E05-02 Event normalization and parsers

**As a** detection engineer, **I want** a common event schema and parsers for core log types **so that** rules are written once against stable fields.

- Tier: Platform (all tiers)
- Phase 1: MVP (Free tier)
- Priority: Highest
- Points: 8

**Acceptance criteria**

- [ ] Normalized schema covers time, host, user, source IP, category, action and outcome
- [ ] Parsers exist for auth.log/syslog, nginx/apache and sshd
- [ ] Unparseable lines are stored raw and counted

**Subtasks**

- [ ] Define the schema document
- [ ] Parser library with fixtures
- [ ] Parse-failure metrics
- [ ] Schema versioning approach

### E05-03 Queue and ClickHouse writer

**As a** platform operator, **I want** a buffered, batched writer into ClickHouse **so that** short outages do not lose events.

- Tier: Platform (all tiers)
- Phase 1: MVP (Free tier)
- Priority: Highest
- Points: 8

**Acceptance criteria**

- [ ] Redis Streams with consumer groups buffers events
- [ ] ClickHouse inserts are batched and deduplicated
- [ ] A 30-minute ClickHouse outage causes no event loss and lag drains afterwards

**Subtasks**

- [ ] Stream producer in the API
- [ ] Consumer with batching and retries
- [ ] Dead-letter handling
- [ ] Lag metrics and alerts
- [ ] Outage drill test

### E05-04 ClickHouse schema and partitioning

**As a** platform operator, **I want** an events schema optimized for tenant-scoped time queries **so that** searches and detection queries stay fast and cheap.

- Tier: Platform (all tiers)
- Phase 1: MVP (Free tier)
- Priority: Highest
- Points: 5

**Acceptance criteria**

- [ ] Table ordered by tenant, time and host with monthly partitions
- [ ] Materialized views feed dashboards
- [ ] Query benchmarks documented for 10M events per tenant

**Subtasks**

- [ ] Events table design
- [ ] Aggregate materialized views
- [ ] Skip indexes
- [ ] Benchmark script

### E05-05 Log search

**As a** analyst, **I want** to search raw logs by time, host and field **so that** I can investigate an alert.

- Tier: Silver
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] Search returns within 3 seconds for 7 days of data
- [ ] Filters, free text and saved searches
- [ ] CSV export on Silver and above

**Subtasks**

- [ ] Search API with query builder
- [ ] Search UI
- [ ] Saved searches
- [ ] CSV export

---

## E06: Detection engine

_Turn logs into trustworthy alerts using Sigma rules compiled to ClickHouse._ (8 stories, 60 points)

### E06-01 Sigma to ClickHouse compiler

**As a** detection engineer, **I want** Sigma rules compiled into ClickHouse SQL **so that** I can use the large public rule library.

- Tier: Platform (all tiers)
- Phase 1: MVP (Free tier)
- Priority: Highest
- Points: 13

**Acceptance criteria**

- [ ] pySigma backend generates SQL against the normalized schema
- [ ] 20 sample rules compile and return expected results on fixtures
- [ ] Unsupported rule features are flagged, not silently skipped

**Subtasks**

- [ ] Field mapping pipeline
- [ ] ClickHouse backend and condition handling
- [ ] Aggregation and correlation support
- [ ] Fixture-based tests
- [ ] Unsupported-feature report

### E06-02 Scheduled detection runner

**As a** platform operator, **I want** a worker that runs rules per tenant on a schedule **so that** alerts are produced without duplicates or gaps.

- Tier: Platform (all tiers)
- Phase 1: MVP (Free tier)
- Priority: Highest
- Points: 8

**Acceptance criteria**

- [ ] Frequency depends on plan (Free 15 min, Silver 5 min, Gold 1 min)
- [ ] Watermarks prevent reprocessing after restarts
- [ ] Queries have time and memory limits and failures are logged per rule

**Subtasks**

- [ ] Scheduler and per-tenant queueing
- [ ] Watermark storage
- [ ] Query guardrails
- [ ] Runner metrics

### E06-03 Core Linux rule pack

**As a** business owner, **I want** ready-made detections for common Linux attacks **so that** I get value without writing rules.

- Tier: Free
- Phase 1: MVP (Free tier)
- Priority: Highest
- Points: 8

**Acceptance criteria**

- [ ] 20-30 curated rules (SSH brute force, new sudo user, web scanning, suspicious cron and others) tagged with MITRE ATT&CK
- [ ] Every rule has a true-positive and false-positive fixture
- [ ] Each alert explains what happened and what to do

**Subtasks**

- [ ] Select and adapt Sigma rules
- [ ] Write fixtures
- [ ] Write analyst guidance text
- [ ] False-positive review on pilot data

### E06-04 Alert deduplication and grouping

**As a** analyst, **I want** repeated hits grouped into one alert **so that** I am not flooded by noise.

- Tier: Platform (all tiers)
- Phase 1: MVP (Free tier)
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] Same rule and entity within a window becomes one alert with a count
- [ ] Severity can escalate when counts cross thresholds
- [ ] Grouping window is configurable on Silver and above

**Subtasks**

- [ ] Fingerprinting logic
- [ ] Alert upsert with counters
- [ ] Escalation thresholds

### E06-05 Rule management and tuning

**As a** analyst, **I want** to enable, disable, tune and suppress rules **so that** false positives can be fixed without support.

- Tier: Silver
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 8

**Acceptance criteria**

- [ ] Rules can be toggled and thresholds adjusted per tenant
- [ ] Suppression by host, user or IP with expiry
- [ ] Custom Sigma upload on Gold and above, with validation

**Subtasks**

- [ ] Rule override model
- [ ] Suppression engine
- [ ] Rule management UI
- [ ] Custom rule validator and sandbox

### E06-06 Threat-intelligence enrichment

**As a** analyst, **I want** alerts enriched with IP reputation and geolocation **so that** I can judge severity quickly.

- Tier: Silver
- Phase 2: Silver tier and billing (paid launch)
- Priority: Medium
- Points: 5

**Acceptance criteria**

- [ ] IP reputation lookups are cached and rate-limited
- [ ] GeoIP data is shown on alerts
- [ ] Gold and above can ingest MISP feeds

**Subtasks**

- [ ] Enrichment worker and cache
- [ ] GeoIP database update job
- [ ] Provider abstraction and fallbacks
- [ ] MISP feed ingestion (Gold)

### E06-07 Rule pack QA and release pipeline

**As a** detection engineer, **I want** CI that validates and publishes rule packs **so that** bad rules never reach customers.

- Tier: Gold
- Phase 3: Gold tier
- Priority: Medium
- Points: 5

**Acceptance criteria**

- [ ] CI replays fixtures and measures runtime on a large dataset
- [ ] Packs are versioned and published by tier
- [ ] Rollback of a rule pack is one action

**Subtasks**

- [ ] Rule repo and CI
- [ ] Replay harness
- [ ] Pack publishing and rollback

### E06-08 Statistical anomaly baselines

**As a** business owner, **I want** alerts for unusual behaviour such as odd login times **so that** I catch attacks that have no signature.

- Tier: Diamond
- Phase 4: Diamond tier
- Priority: Low
- Points: 8

**Acceptance criteria**

- [ ] Per-host baselines for logins, volume and process rates
- [ ] Anomaly alerts include the baseline and the deviation
- [ ] Baselines can be reset

**Subtasks**

- [ ] Baseline computation in ClickHouse
- [ ] Anomaly rule type
- [ ] Explainability in alert detail

---

## E07: Alerts and incident management

_Help customers understand and act on alerts: triage, cases, notifications and reporting._ (7 stories, 42 points)

### E07-01 Alert list and detail UI

**As a** analyst, **I want** to filter alerts and open full details **so that** I can triage quickly.

- Tier: Free
- Phase 1: MVP (Free tier)
- Priority: Highest
- Points: 8

**Acceptance criteria**

- [ ] List filters by severity, status, host and time
- [ ] Detail view shows rule, MITRE tags, raw events, enrichment and guidance
- [ ] Acknowledge, close and add notes

**Subtasks**

- [ ] Alerts API
- [ ] Alert list page
- [ ] Alert detail page
- [ ] Status workflow
- [ ] UI tests

### E07-02 Email notifications

**As a** business owner, **I want** emails for important alerts **so that** I find out even when I am not logged in.

- Tier: Free
- Phase 1: MVP (Free tier)
- Priority: Highest
- Points: 3

**Acceptance criteria**

- [ ] Severity threshold per user
- [ ] Immediate or digest mode
- [ ] Rate limits prevent storms; unsubscribe works

**Subtasks**

- [ ] Notification service and templates
- [ ] Preferences model
- [ ] Digest job
- [ ] Rate limiter

### E07-03 Slack, Teams and webhook notifications

**As a** IT admin, **I want** alerts in the tools my team uses **so that** response is faster.

- Tier: Silver
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] Slack, Microsoft Teams and generic webhooks can be configured per tenant
- [ ] Failed deliveries retry and are visible
- [ ] Messages link back to the alert

**Subtasks**

- [ ] Channel integrations
- [ ] Retry and delivery log
- [ ] Channel configuration UI

### E07-04 Case management

**As a** analyst, **I want** to group alerts into cases and track an investigation **so that** incidents are handled as a process.

- Tier: Silver
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 13

**Acceptance criteria**

- [ ] Create a case from one or many alerts
- [ ] Assign, set status and priority, comment, attach evidence
- [ ] Timeline records every change

**Subtasks**

- [ ] Case schema and API
- [ ] Case list and detail UI
- [ ] Comments and attachments
- [ ] Timeline and audit
- [ ] Alert-to-case linking

### E07-05 SMS alerts

**As a** business owner, **I want** SMS for critical alerts **so that** I am reachable when email is not enough.

- Tier: Gold
- Phase 3: Gold tier
- Priority: Medium
- Points: 3

**Acceptance criteria**

- [ ] Critical alerts can trigger SMS through a local provider such as Africa's Talking
- [ ] Per-plan monthly SMS allowance
- [ ] Delivery receipts are stored

**Subtasks**

- [ ] SMS provider integration
- [ ] Allowance tracking
- [ ] Delivery receipts

### E07-06 Incident report export

**As a** business owner, **I want** a PDF incident report **so that** I can share findings with management or auditors.

- Tier: Gold
- Phase 3: Gold tier
- Priority: Medium
- Points: 5

**Acceptance criteria**

- [ ] Report includes timeline, affected hosts, actions and recommendations
- [ ] Branded PDF is generated within 30 seconds
- [ ] Reports are stored and re-downloadable

**Subtasks**

- [ ] Report template
- [ ] PDF generation service
- [ ] Report history

### E07-07 Escalation and SLA policies

**As a** business owner, **I want** unacknowledged critical alerts to escalate **so that** nothing critical is ignored overnight.

- Tier: Diamond
- Phase 4: Diamond tier
- Priority: Low
- Points: 5

**Acceptance criteria**

- [ ] Escalation chain with timers per severity
- [ ] Escalation through SMS or voice
- [ ] SLA breach is reported

**Subtasks**

- [ ] Escalation policy model
- [ ] Timer worker
- [ ] SLA reports

---

## E08: File integrity monitoring (FIM)

_Detect unexpected changes to critical files._ (4 stories, 22 points)

### E08-01 FIM policy and collection

**As a** IT admin, **I want** default critical paths monitored automatically **so that** tampering is detected without configuration.

- Tier: Silver
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 8

**Acceptance criteria**

- [ ] Default policy covers /etc, system binaries, SSH keys, cron and web roots
- [ ] Changes appear in the platform within 1 minute
- [ ] Noisy paths are excluded by default

**Subtasks**

- [ ] Osquery file_events configuration
- [ ] Default policy sets
- [ ] Event normalization for file changes
- [ ] Noise tuning

### E08-02 FIM baseline and change detection

**As a** analyst, **I want** hash baselines and alerts on added, modified and deleted files **so that** I can see exactly what changed.

- Tier: Silver
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 8

**Acceptance criteria**

- [ ] Baseline is created on enrollment
- [ ] Alerts show path, old hash, new hash and user/process where available
- [ ] Critical-path changes are high severity

**Subtasks**

- [ ] Baseline storage
- [ ] Change detection rules
- [ ] Alert templates
- [ ] Process attribution (auditd optional)

### E08-03 FIM review workflow

**As a** IT admin, **I want** to approve legitimate changes **so that** deployments do not generate endless alerts.

- Tier: Silver
- Phase 2: Silver tier and billing (paid launch)
- Priority: Medium
- Points: 3

**Acceptance criteria**

- [ ] Approving a change updates the baseline
- [ ] Bulk approval for deployment windows
- [ ] Approvals are audited

**Subtasks**

- [ ] Approval API
- [ ] Bulk approve UI
- [ ] Audit integration

### E08-04 Custom FIM paths

**As a** IT admin, **I want** to add my own monitored paths **so that** application-specific files are covered.

- Tier: Gold
- Phase 3: Gold tier
- Priority: Low
- Points: 3

**Acceptance criteria**

- [ ] Add and remove paths per tenant or host group
- [ ] Path count is limited by plan
- [ ] Invalid paths are reported

**Subtasks**

- [ ] Path policy model
- [ ] Policy UI
- [ ] Policy delivery to osquery

---

## E09: Vulnerability management

_Find known vulnerabilities in hosts, containers and exposed web assets, and track remediation._ (5 stories, 42 points)

### E09-01 Software inventory collection

**As a** IT admin, **I want** an up-to-date list of installed packages per host **so that** I know what is running where.

- Tier: Gold
- Phase 3: Gold tier
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] Osquery collects deb, rpm and language packages daily
- [ ] Inventory changes are stored as history
- [ ] Inventory is searchable per host

**Subtasks**

- [ ] Osquery inventory pack
- [ ] Inventory tables and ingestion
- [ ] Inventory UI

### E09-02 Vulnerability matching service

**As a** IT admin, **I want** installed software matched against vulnerability data **so that** I see which hosts are exposed.

- Tier: Gold
- Phase 3: Gold tier
- Priority: High
- Points: 13

**Acceptance criteria**

- [ ] OSV and distro advisories (Debian, Ubuntu, Alpine, RHEL-family) are synced on a schedule
- [ ] Matching respects distro backports to limit false positives
- [ ] Findings carry CVSS, EPSS and CISA KEV status for prioritization

**Subtasks**

- [ ] Advisory sync jobs
- [ ] Package and version matching engine
- [ ] Backport-aware logic per distro
- [ ] Risk scoring (CVSS, EPSS, KEV)
- [ ] Validation against Trivy on test hosts

### E09-03 Container image scanning

**As a** IT admin, **I want** scanning of container images on my hosts **so that** containerized workloads are covered.

- Tier: Gold
- Phase 3: Gold tier
- Priority: Medium
- Points: 8

**Acceptance criteria**

- [ ] Trivy scans images found on hosts on a schedule
- [ ] Findings link to the host and image tag
- [ ] Scan runtime stays within agreed CPU and memory limits

**Subtasks**

- [ ] Trivy job in the agent
- [ ] Result parsing
- [ ] Resource limits
- [ ] UI for images and findings

### E09-04 External web scanning (Nuclei)

**As a** business owner, **I want** scans of my public websites for known issues **so that** I see what an attacker would see.

- Tier: Diamond
- Phase 4: Diamond tier
- Priority: Medium
- Points: 8

**Acceptance criteria**

- [ ] Domains must be verified through a DNS TXT record before scanning
- [ ] Only safe, non-intrusive templates run, with rate limits
- [ ] Scan history and diffs are available

**Subtasks**

- [ ] Domain verification
- [ ] Scanner worker in isolated network
- [ ] Template allowlist
- [ ] Scan results UI
- [ ] Legal terms for scanning

### E09-05 Vulnerability dashboard and remediation tracking

**As a** IT admin, **I want** to track vulnerabilities from open to fixed **so that** I can prove progress.

- Tier: Gold
- Phase 3: Gold tier
- Priority: High
- Points: 8

**Acceptance criteria**

- [ ] Views by host, package and CVE
- [ ] Statuses: open, in progress, accepted risk, fixed
- [ ] Fixed status is verified by the next scan

**Subtasks**

- [ ] Findings API
- [ ] Dashboard UI
- [ ] Status workflow
- [ ] Weekly summary email

---

## E10: Compliance checks

_Configuration hardening checks and reports that SMEs can act on._ (3 stories, 21 points)

### E10-01 CIS benchmark scanning

**As a** IT admin, **I want** scheduled configuration checks against CIS-style benchmarks **so that** I can harden my servers.

- Tier: Gold
- Phase 3: Gold tier
- Priority: Medium
- Points: 8

**Acceptance criteria**

- [ ] Lynis or OpenSCAP runs weekly as a separate process on hosts
- [ ] Results are parsed into pass, fail and not-applicable per control
- [ ] Scan duration and resource use are capped

**Subtasks**

- [ ] Choose and package the scanner profile
- [ ] Result parser
- [ ] Scheduling and limits
- [ ] Control catalog table

### E10-02 Compliance score and remediation guidance

**As a** IT admin, **I want** a score and fix steps per failing control **so that** I know what to fix first.

- Tier: Gold
- Phase 3: Gold tier
- Priority: Medium
- Points: 5

**Acceptance criteria**

- [ ] Score per host and per tenant with trend
- [ ] Each failing control shows remediation steps
- [ ] Exceptions can be recorded with reason and expiry

**Subtasks**

- [ ] Scoring logic
- [ ] Compliance dashboard
- [ ] Remediation content
- [ ] Exception workflow

### E10-03 Framework mapping and PDF reports

**As a** business owner, **I want** reports mapped to common frameworks **so that** I can show evidence to auditors and partners.

- Tier: Diamond
- Phase 4: Diamond tier
- Priority: Low
- Points: 8

**Acceptance criteria**

- [ ] Controls mapped to CIS and selected PCI-DSS items, and to Kenya Data Protection Act technical safeguards as supporting evidence
- [ ] Reports state clearly that they support but do not constitute certification
- [ ] PDF generation is reproducible

**Subtasks**

- [ ] Mapping tables reviewed by a compliance professional
- [ ] Report template
- [ ] PDF generation
- [ ] Disclaimer text

---

## E11: Network visibility

_Add network-level detection through a lightweight sensor._ (5 stories, 34 points)

### E11-01 Network sensor package

**As a** IT admin, **I want** a sensor I can run on a mirror port or gateway **so that** I get network visibility without new hardware.

- Tier: Gold
- Phase 3: Gold tier
- Priority: High
- Points: 13

**Acceptance criteria**

- [ ] Docker image and VM image run Zeek and Suricata with a documented resource profile
- [ ] Sensor enrolls with a token and reports health
- [ ] Install guide covers mirror port, TAP and host-gateway setups

**Subtasks**

- [ ] Container image with Zeek and Suricata
- [ ] Sensor enrollment and heartbeat
- [ ] Rule updates (Emerging Threats Open)
- [ ] Performance tuning and profile
- [ ] Deployment guides

### E11-02 Network log ingestion and parsing

**As a** detection engineer, **I want** network logs normalized into the event schema **so that** network and host data can be correlated.

- Tier: Gold
- Phase 3: Gold tier
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] Suricata eve.json and Zeek conn, dns, http and ssl logs are parsed
- [ ] Network events live in a dedicated table with shared fields
- [ ] Throughput target is 5,000 events/second per sensor

**Subtasks**

- [ ] Parsers
- [ ] Network events table
- [ ] Throughput test

### E11-03 Network detection rules

**As a** analyst, **I want** alerts for port scans, DNS tunnelling and beaconing **so that** I catch attacks that never touch the host agent.

- Tier: Gold
- Phase 3: Gold tier
- Priority: High
- Points: 8

**Acceptance criteria**

- [ ] Suricata alerts surface as platform alerts with plain-language explanations
- [ ] At least 10 Zeek-based detections (scan, beaconing, DNS anomalies)
- [ ] Noisy signatures can be suppressed

**Subtasks**

- [ ] Suricata alert mapping
- [ ] Zeek-based rules
- [ ] Suppression workflow
- [ ] Fixtures from pcap replays

### E11-04 Network dashboards and asset discovery

**As a** IT admin, **I want** to see top talkers, DNS activity and new devices **so that** I understand my network and spot rogue devices.

- Tier: Gold
- Phase 3: Gold tier
- Priority: Medium
- Points: 5

**Acceptance criteria**

- [ ] Dashboards for top talkers, protocols and DNS
- [ ] New device on the network creates an alert
- [ ] Devices can be labelled and trusted

**Subtasks**

- [ ] Network dashboards
- [ ] Asset table from passive discovery
- [ ] New device alerting
- [ ] Device labelling UI

### E11-05 Multi-sensor management

**As a** business owner, **I want** several sensors across sites **so that** branch offices are covered.

- Tier: Diamond
- Phase 4: Diamond tier
- Priority: Low
- Points: 3

**Acceptance criteria**

- [ ] Sensors are listed by site with health and throughput
- [ ] Plan limits the sensor count (Gold 1, Diamond 5)
- [ ] Alerts show which sensor saw the traffic

**Subtasks**

- [ ] Site model
- [ ] Sensor fleet UI
- [ ] Entitlement checks

---

## E12: Prevention and response

_Act on threats safely: block, isolate and automate, with strong safeguards._ (6 stories, 52 points)

### E12-01 Response agent and signed task channel

**As a** platform operator, **I want** a hardened agent that executes only signed, allowlisted actions **so that** response cannot be abused as a backdoor.

- Tier: Gold
- Phase 3: Gold tier
- Priority: High
- Points: 13

**Acceptance criteria**

- [ ] Agent polls over TLS, so no inbound ports are opened
- [ ] Tasks are signed (ed25519) with nonce and expiry; unsigned or replayed tasks are rejected
- [ ] Only a fixed action allowlist exists; everything is logged

**Subtasks**

- [ ] Agent in Go with static build
- [ ] Task signing service and key storage
- [ ] Replay and expiry protection
- [ ] Privilege design and sandboxing
- [ ] Security review of the channel

### E12-02 Block IP from an alert

**As a** analyst, **I want** to block an attacker IP with one click **so that** an active attack is stopped quickly.

- Tier: Gold
- Phase 3: Gold tier
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] Block uses nftables with automatic expiry
- [ ] Allowlisted IPs (customer offices, our platform) can never be blocked
- [ ] Unblock is one click and audited

**Subtasks**

- [ ] nftables action in the agent
- [ ] Allowlist management
- [ ] Alert UI action
- [ ] Expiry and cleanup

### E12-03 CrowdSec integration

**As a** IT admin, **I want** community blocklists and local decisions **so that** known-bad IPs are blocked before they hit me.

- Tier: Gold
- Phase 3: Gold tier
- Priority: Medium
- Points: 5

**Acceptance criteria**

- [ ] CrowdSec engine and firewall bouncer are installable by the agent
- [ ] Local decisions appear in the platform
- [ ] Community list use is optional per tenant

**Subtasks**

- [ ] Installer integration
- [ ] Decision ingestion
- [ ] Settings UI

### E12-04 Host response actions

**As a** analyst, **I want** to kill a process, disable a user or isolate a host **so that** I can contain an incident remotely.

- Tier: Diamond
- Phase 4: Diamond tier
- Priority: Medium
- Points: 8

**Acceptance criteria**

- [ ] Kill process, disable user, quarantine file and network-isolate host actions exist
- [ ] Isolation keeps the platform channel open
- [ ] Every action has a documented rollback

**Subtasks**

- [ ] Action implementations per OS
- [ ] Isolation with management-channel exception
- [ ] Rollback implementations
- [ ] Cross-distro tests

### E12-05 Approvals, safeguards and response audit

**As a** business owner, **I want** control over when actions run automatically **so that** automation cannot cause an outage.

- Tier: Diamond
- Phase 4: Diamond tier
- Priority: High
- Points: 8

**Acceptance criteria**

- [ ] Modes: manual approval, auto for low risk, auto for all
- [ ] Dry-run shows what would happen
- [ ] Blast-radius limits (for example max hosts per hour) and a global kill switch

**Subtasks**

- [ ] Approval workflow
- [ ] Dry-run engine
- [ ] Rate and blast-radius limits
- [ ] Kill switch
- [ ] Audit trail views

### E12-06 Playbook engine

**As a** analyst, **I want** if-this-then-that playbooks from alerts to actions **so that** common incidents are handled automatically.

- Tier: Diamond
- Phase 4: Diamond tier
- Priority: Medium
- Points: 13

**Acceptance criteria**

- [ ] Playbooks have triggers, conditions and actions with templates (for example SSH brute force then block IP)
- [ ] Run history shows each step and result
- [ ] Playbooks can be tested against past alerts

**Subtasks**

- [ ] Playbook schema and runner
- [ ] Template library
- [ ] Playbook builder UI
- [ ] Test-against-history mode

---

## E13: Billing and subscriptions (Paystack)

_Reliable paid plans with clean upgrade, downgrade and failure handling._ (12 stories, 69 points)

### E13-01 Paystack capability spike and billing ADR

**As a** platform operator, **I want** to verify what Paystack supports before designing billing **so that** I choose the architecture on facts.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: Highest
- Points: 3

**Acceptance criteria**

- [ ] Verified in test mode: KES support, plan and subscription APIs, authorization reuse, behaviour on plan change, mobile money limits
- [ ] Decision record chooses between native Paystack subscriptions and own scheduler with saved-card charges
- [ ] Risks and fallbacks are written down

**Subtasks**

- [ ] Test-mode experiments
- [ ] Read current Paystack docs and limits
- [ ] Write the ADR

### E13-02 Plans and prices in Paystack

**As a** platform operator, **I want** plans mapped between our database and Paystack **so that** checkout charges the right amount.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 3

**Acceptance criteria**

- [ ] Monthly and annual KES prices exist for Silver, Gold and Diamond
- [ ] Mapping table links plan to Paystack plan code
- [ ] Amounts use the lowest currency subunit and are tested

**Subtasks**

- [ ] Create plans in test mode
- [ ] Mapping table and sync script
- [ ] Price change procedure

### E13-03 Checkout and subscription creation

**As a** business owner, **I want** to pay by card and activate my plan **so that** I get the features immediately.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: Highest
- Points: 8

**Acceptance criteria**

- [ ] Checkout initializes a Paystack transaction and returns to the app
- [ ] The plan changes only after a verified webhook or verification call
- [ ] Card authorization is stored securely as a Paystack token only

**Subtasks**

- [ ] Initialize and verify endpoints
- [ ] Checkout UI
- [ ] Authorization storage
- [ ] Test-mode end-to-end tests

### E13-04 Webhook handler

**As a** platform operator, **I want** secure, idempotent processing of Paystack webhooks **so that** billing state is always correct.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: Highest
- Points: 8

**Acceptance criteria**

- [ ] Signature (HMAC SHA512) is verified before any processing
- [ ] Events are stored and processed idempotently, with retries
- [ ] Handles charge.success, subscription.create, subscription.disable, subscription.not_renew, invoice.create, invoice.update and invoice.payment_failed

**Subtasks**

- [ ] Webhook endpoint and signature check
- [ ] Event store and idempotency keys
- [ ] Handlers per event
- [ ] Replay tool for failed events

### E13-05 Subscription state machine

**As a** platform operator, **I want** deterministic billing states and transitions **so that** behaviour is predictable and testable.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: Highest
- Points: 8

**Acceptance criteria**

- [ ] States: trialing, active, past_due, downgraded, canceling, canceled
- [ ] Transitions are defined in one place with unit tests for every path
- [ ] Every transition writes a billing event

**Subtasks**

- [ ] State diagram and rules
- [ ] Implementation
- [ ] Transition tests
- [ ] Billing event log

### E13-06 Upgrade with proration

**As a** business owner, **I want** to upgrade instantly and pay only the difference **so that** I get the features now at a fair price.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 8

**Acceptance criteria**

- [ ] Charge = price difference x remaining days / period days, collected immediately
- [ ] Entitlements change as soon as payment succeeds
- [ ] Failed upgrade payment leaves the old plan unchanged

**Subtasks**

- [ ] Proration calculator with tests
- [ ] Immediate charge flow
- [ ] Entitlement switch
- [ ] Receipts and emails

### E13-07 Downgrade and cancellation flow

**As a** business owner, **I want** to downgrade without losing data unexpectedly **so that** I stay in control of my data.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 8

**Acceptance criteria**

- [ ] Downgrade is scheduled for period end and shown clearly
- [ ] Before it applies, the customer chooses which hosts to keep if over the new limit
- [ ] Hosts over limit are paused, not deleted; retention shrinks after a 14-day grace; data is read-only for 30 days

**Subtasks**

- [ ] Scheduled plan change model
- [ ] Pre-downgrade checklist UI
- [ ] Host pause and resume logic
- [ ] Grace and purge scheduler
- [ ] Customer emails

### E13-08 Dunning and failed payments

**As a** platform operator, **I want** automatic retries and reminders on failed payments **so that** revenue is recovered without manual work.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] Reminders on day 0, 3, 5 and 7 after a failure
- [ ] Features stay active during the 7-day past_due window
- [ ] After the window the tenant is downgraded to Free using the downgrade rules

**Subtasks**

- [ ] Retry and reminder schedule
- [ ] Email templates
- [ ] Past-due banner in UI
- [ ] Automatic downgrade job

### E13-09 Invoices, receipts and tax

**As a** business owner, **I want** proper invoices for each payment **so that** I can account for the expense.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] PDF invoice per payment with tax breakdown
- [ ] Invoice numbering is sequential and immutable
- [ ] Tax and e-invoicing obligations (VAT, KRA eTIMS) confirmed with an accountant and implemented

**Subtasks**

- [ ] Invoice model and numbering
- [ ] PDF generation
- [ ] Tax requirements review
- [ ] Invoice history in billing portal

### E13-10 M-Pesa and non-card payments

**As a** business owner, **I want** to pay with M-Pesa **so that** I can pay the way I normally do.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] Customers can pay each cycle with a mobile money charge or payment link
- [ ] Reminder is sent before renewal; unpaid renewals follow the dunning rules
- [ ] Manual renewal flow is clear in the UI

**Subtasks**

- [ ] Mobile money charge via Paystack
- [ ] Renewal reminder scheduler
- [ ] Payment link flow
- [ ] Reconciliation checks

### E13-11 Billing portal

**As a** business owner, **I want** one place to change plan, update payment and see invoices **so that** I manage billing myself.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] Plan comparison with locked-feature preview
- [ ] Change plan, update payment method and cancel
- [ ] Invoice and payment history

**Subtasks**

- [ ] Billing pages
- [ ] Plan comparison component
- [ ] Payment method update flow
- [ ] Invoice list

### E13-12 Trials, coupons and annual plans

**As a** platform operator, **I want** trials, discounts and annual billing **so that** I can run launch offers.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: Low
- Points: 3

**Acceptance criteria**

- [ ] 14-day Silver trial without card is possible
- [ ] Coupon codes with limits and expiry
- [ ] Annual plan discount is applied correctly in proration

**Subtasks**

- [ ] Trial logic
- [ ] Coupon model
- [ ] Annual plan handling

---

## E14: Dashboard, onboarding and operator console

_A product that new customers understand within minutes and an operator console for running the business._ (6 stories, 29 points)

### E14-01 Onboarding wizard

**As a** business owner, **I want** a guided first-host setup **so that** I see value in my first 10 minutes.

- Tier: Free
- Phase 1: MVP (Free tier)
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] Wizard produces the install command and waits for the first event live
- [ ] Success state shows the first events and the first rules running
- [ ] Errors explain what to check

**Subtasks**

- [ ] Wizard UI
- [ ] Live first-event listener
- [ ] Troubleshooting content

### E14-02 Security overview dashboard

**As a** business owner, **I want** a single page showing my security posture **so that** I understand risk without reading logs.

- Tier: Free
- Phase 1: MVP (Free tier)
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] Alerts by severity and trend, top hosts and event volume
- [ ] Plan-locked widgets show previews with upgrade prompts
- [ ] Loads in under 2 seconds

**Subtasks**

- [ ] Dashboard API and aggregates
- [ ] Charts UI
- [ ] Locked widget component

### E14-03 Host inventory and health

**As a** IT admin, **I want** a list of my hosts with status and versions **so that** I can manage coverage.

- Tier: Silver
- Phase 2: Silver tier and billing (paid launch)
- Priority: Medium
- Points: 5

**Acceptance criteria**

- [ ] Host list shows OS, agent version, last seen and open alerts
- [ ] Host detail page shows its timeline
- [ ] Hosts can be renamed, tagged and removed

**Subtasks**

- [ ] Hosts API
- [ ] Host list and detail UI
- [ ] Tags and grouping

### E14-04 Settings and notification preferences

**As a** user, **I want** to manage my profile, tenant settings and notifications **so that** the product fits how I work.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: Medium
- Points: 3

**Acceptance criteria**

- [ ] Profile, tenant and notification settings pages
- [ ] Changes are audited
- [ ] Settings validate input

**Subtasks**

- [ ] Settings pages
- [ ] Preference storage
- [ ] Validation

### E14-05 Upgrade prompts and locked-feature experience

**As a** business owner, **I want** to see what higher tiers offer in context **so that** upgrading feels natural.

- Tier: Free
- Phase 2: Silver tier and billing (paid launch)
- Priority: Medium
- Points: 3

**Acceptance criteria**

- [ ] Locked features show a short explanation and a link to billing
- [ ] No dark patterns; prompts can be dismissed
- [ ] Prompt impressions and clicks are measured

**Subtasks**

- [ ] Upgrade prompt component
- [ ] Analytics events
- [ ] Copy review

### E14-06 Operator admin console

**As a** platform operator, **I want** an internal console to manage tenants and troubleshoot **so that** I can support customers efficiently.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 8

**Acceptance criteria**

- [ ] Search tenants, view plan, usage and health
- [ ] Impersonation is read-only, time-limited and audited
- [ ] Suspend, extend trial and adjust plan manually

**Subtasks**

- [ ] Admin API with strong auth
- [ ] Tenant search and detail UI
- [ ] Audited impersonation
- [ ] Manual billing adjustments

---

## E15: Platform security, privacy and legal

_A security product must itself be hardened and compliant, because it holds customers' logs._ (7 stories, 30 points)

### E15-01 Threat model and secure SDLC

**As a** platform operator, **I want** a documented threat model and automated security checks **so that** common weaknesses are caught early.

- Tier: Platform (all tiers)
- Phase 0: Foundation and validation
- Priority: High
- Points: 3

**Acceptance criteria**

- [ ] STRIDE model covers agents, ingestion, tenants, response channel and billing
- [ ] Dependency scanning and SAST run on every pull request
- [ ] Security findings block merge above an agreed severity

**Subtasks**

- [ ] Threat-model workshop and document
- [ ] Dependabot or equivalent
- [ ] Semgrep and Trivy in CI
- [ ] Severity policy

### E15-02 Kenya Data Protection Act compliance

**As a** business owner, **I want** confidence my data is handled lawfully **so that** I can use the service without legal risk.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] Registration with the Office of the Data Protection Commissioner completed where required
- [ ] Privacy policy, data processing agreement template and breach procedure exist
- [ ] Data residency and cross-border transfer approach decided and documented

**Subtasks**

- [ ] Legal review with a qualified adviser
- [ ] ODPC registration
- [ ] Policy documents
- [ ] Hosting region decision

### E15-03 Encryption and key management

**As a** platform operator, **I want** encryption in transit and at rest with key rotation **so that** stolen disks or traffic reveal nothing.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 5

**Acceptance criteria**

- [ ] TLS everywhere with modern settings
- [ ] Disk or volume encryption and encrypted backups
- [ ] Secrets and signing keys rotate on a schedule

**Subtasks**

- [ ] TLS configuration
- [ ] At-rest encryption
- [ ] Rotation procedure
- [ ] Key storage design

### E15-04 Rate limiting and abuse protection

**As a** platform operator, **I want** limits on signup, login and ingestion **so that** abuse does not exhaust resources.

- Tier: Platform (all tiers)
- Phase 1: MVP (Free tier)
- Priority: High
- Points: 3

**Acceptance criteria**

- [ ] Per-IP and per-tenant rate limits
- [ ] Signup protection against bots
- [ ] Abuse events are visible in the admin console

**Subtasks**

- [ ] Rate-limit layer
- [ ] Bot protection
- [ ] Abuse dashboard

### E15-05 Terms of service, acceptable use and SLA

**As a** platform operator, **I want** clear legal terms **so that** scanning and response actions carry defined liability.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: Medium
- Points: 3

**Acceptance criteria**

- [ ] Terms cover monitoring, scanning authorization and automated response
- [ ] SLA targets and exclusions published per tier
- [ ] Data export and deletion terms included

**Subtasks**

- [ ] Draft with legal adviser
- [ ] Publish in app and site
- [ ] Acceptance tracking

### E15-06 Data export and account deletion

**As a** business owner, **I want** to export or delete my data **so that** I stay in control of my information.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: Medium
- Points: 3

**Acceptance criteria**

- [ ] Export produces alerts, cases and raw events for a time range
- [ ] Deletion removes all tenant data within 30 days and confirms it
- [ ] Both actions are audited

**Subtasks**

- [ ] Export job
- [ ] Deletion job across Postgres and ClickHouse
- [ ] Confirmation workflow

### E15-07 External penetration test and remediation

**As a** platform operator, **I want** an independent security test before the Gold launch **so that** serious flaws are fixed before wider exposure.

- Tier: Platform (all tiers)
- Phase 3: Gold tier
- Priority: High
- Points: 8

**Acceptance criteria**

- [ ] Scope covers web app, API, agent channel and response channel
- [ ] All high and critical findings are fixed and retested
- [ ] Summary can be shared with customers on request

**Subtasks**

- [ ] Select tester and scope
- [ ] Fix findings
- [ ] Retest and summary

---

## E16: Customer validation and launch

_Prove demand early and learn from real users at every phase._ (5 stories, 19 points)

### E16-01 Customer discovery interviews

**As a** founder, **I want** conversations with at least 10 target SMEs **so that** I build what they will pay for.

- Tier: Platform (all tiers)
- Phase 0: Foundation and validation
- Priority: Highest
- Points: 3

**Acceptance criteria**

- [ ] 10 interviews completed and summarized
- [ ] Top pains, current tools and willingness to pay recorded
- [ ] Findings change the backlog where needed

**Subtasks**

- [ ] Interview script and target list
- [ ] Run interviews
- [ ] Synthesis document

### E16-02 Design-partner pilot

**As a** founder, **I want** 3-5 pilot customers on the MVP **so that** I get real data and feedback before charging.

- Tier: Free
- Phase 1: MVP (Free tier)
- Priority: Highest
- Points: 5

**Acceptance criteria**

- [ ] Pilots run for 4 weeks with real servers
- [ ] False-positive rate and onboarding time measured
- [ ] Top 10 issues fixed before Phase 2

**Subtasks**

- [ ] Recruit pilots
- [ ] Support channel
- [ ] Weekly review
- [ ] Pilot report

### E16-03 Landing page and documentation site

**As a** prospect, **I want** to understand the product and how to install it **so that** I can decide quickly.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: Medium
- Points: 5

**Acceptance criteria**

- [ ] Landing page with tier comparison and signup
- [ ] Docs cover install, alerts, billing and FAQ
- [ ] Pages load fast and are indexed

**Subtasks**

- [ ] Landing page
- [ ] Docs site
- [ ] Install guides per OS

### E16-04 Pricing validation and tier tuning

**As a** founder, **I want** evidence for tier contents and prices **so that** plans match what customers value.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: High
- Points: 3

**Acceptance criteria**

- [ ] At least 10 pricing conversations or experiments
- [ ] Tier matrix and prices revised and recorded
- [ ] Cost per tenant is computed per tier

**Subtasks**

- [ ] Willingness-to-pay survey
- [ ] Unit economics sheet
- [ ] Tier matrix revision

### E16-05 Support workflow and status page

**As a** founder, **I want** a way to receive, track and answer support requests **so that** customers trust the service.

- Tier: Platform (all tiers)
- Phase 2: Silver tier and billing (paid launch)
- Priority: Medium
- Points: 3

**Acceptance criteria**

- [ ] Support email and tracker with response targets by tier
- [ ] Public status page with incident history
- [ ] Support macros for the top 10 questions

**Subtasks**

- [ ] Support tooling
- [ ] Status page
- [ ] Macro library
