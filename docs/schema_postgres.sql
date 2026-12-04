-- =====================================================================
-- PostgreSQL schema: security monitoring SaaS (PostgreSQL 14+)
-- Money is stored in minor units (KES cents) as bigint.
-- Every tenant-owned table has tenant_id and a row-level-security policy.
-- =====================================================================
CREATE EXTENSION IF NOT EXISTS citext;
CREATE EXTENSION IF NOT EXISTS pgcrypto;   -- gen_random_uuid() on older versions

CREATE TYPE role_t           AS ENUM ('owner','admin','analyst','viewer');
CREATE TYPE severity_t       AS ENUM ('info','low','medium','high','critical');
CREATE TYPE alert_status_t   AS ENUM ('open','acknowledged','closed','suppressed');
CREATE TYPE case_status_t    AS ENUM ('new','investigating','contained','resolved','closed');
CREATE TYPE sub_status_t     AS ENUM ('trialing','active','past_due','canceling','downgraded','canceled');
CREATE TYPE finding_status_t AS ENUM ('open','in_progress','accepted_risk','fixed');
CREATE TYPE task_status_t    AS ENUM ('pending_approval','approved','sent','succeeded','failed','expired','rolled_back','rejected');
CREATE TYPE scan_status_t    AS ENUM ('pass','fail','not_applicable');

-- ---------------------------------------------------------------------
-- 1. Entitlements (global reference data, no RLS)
-- ---------------------------------------------------------------------
CREATE TABLE plans (
  code        text PRIMARY KEY,                 -- 'free','silver','gold','diamond'
  name        text NOT NULL,
  rank        int  NOT NULL UNIQUE,             -- 0..3, for "this tier or higher" checks
  active      boolean NOT NULL DEFAULT true
);
CREATE TABLE features (
  key         text PRIMARY KEY,                 -- 'fim','cases','vuln_scan','network_sensor','response_block_ip',...
  description text NOT NULL
);
CREATE TABLE plan_features (
  plan_code   text NOT NULL REFERENCES plans(code),
  feature_key text NOT NULL REFERENCES features(key),
  enabled     boolean NOT NULL DEFAULT true,
  PRIMARY KEY (plan_code, feature_key)
);
CREATE TABLE plan_quotas (
  plan_code   text NOT NULL REFERENCES plans(code),
  quota_key   text NOT NULL,                    -- 'hosts','users','retention_days','sensors','detect_interval_min','sms_per_month'
  value       bigint NOT NULL,                  -- -1 = unlimited
  PRIMARY KEY (plan_code, quota_key)
);
CREATE TABLE plan_prices (
  plan_code        text NOT NULL REFERENCES plans(code),
  billing_interval text NOT NULL CHECK (billing_interval IN ('monthly','annual')),
  amount_minor     bigint NOT NULL,
  currency         char(3) NOT NULL DEFAULT 'KES',
  paystack_plan_code text,                      -- filled if native Paystack plans are used
  PRIMARY KEY (plan_code, billing_interval)
);

-- ---------------------------------------------------------------------
-- 2. Tenancy, users, access
-- ---------------------------------------------------------------------
CREATE TABLE tenants (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name          text NOT NULL,
  slug          citext NOT NULL UNIQUE,
  status        text NOT NULL DEFAULT 'active' CHECK (status IN ('active','suspended','pending_deletion')),
  plan_code     text NOT NULL DEFAULT 'free' REFERENCES plans(code),  -- effective plan (kept in sync by billing)
  data_region   text NOT NULL DEFAULT 'default',
  created_at    timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE users (
  id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email             citext NOT NULL UNIQUE,
  password_hash     text NOT NULL,
  default_tenant_id uuid REFERENCES tenants(id) ON DELETE SET NULL,
  totp_secret_enc   bytea,
  email_verified_at timestamptz,
  status            text NOT NULL DEFAULT 'active',
  created_at        timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE email_verification_tokens (
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id    uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  token_hash bytea NOT NULL UNIQUE,
  expires_at timestamptz NOT NULL,
  used_at    timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX email_verification_tokens_user
  ON email_verification_tokens (user_id) WHERE used_at IS NULL;
CREATE TABLE auth_sessions (
  token_hash bytea PRIMARY KEY,
  user_id    uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires_at timestamptz NOT NULL,
  revoked_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX auth_sessions_user
  ON auth_sessions (user_id) WHERE revoked_at IS NULL;
CREATE TABLE memberships (
  tenant_id  uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  user_id    uuid NOT NULL REFERENCES users(id)   ON DELETE CASCADE,
  role       role_t NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (tenant_id, user_id)
);
CREATE TABLE enrollment_tokens (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id    uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  label        text NOT NULL,
  token_hash   bytea NOT NULL UNIQUE,           -- SHA-256 of the secret; the secret is shown once
  scopes       text[] NOT NULL DEFAULT '{enroll,ingest}',
  expires_at   timestamptz,
  revoked_at   timestamptz,
  last_used_at timestamptz,
  created_by   uuid REFERENCES users(id),
  created_at   timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE tenant_overrides (                 -- custom deals: more hosts, longer retention, extra features
  tenant_id  uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  key        text NOT NULL,                     -- quota or feature key
  value      jsonb NOT NULL,
  expires_at timestamptz,
  PRIMARY KEY (tenant_id, key)
);
CREATE TABLE usage_daily (
  tenant_id    uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  day          date NOT NULL,
  events       bigint NOT NULL DEFAULT 0,
  bytes        bigint NOT NULL DEFAULT 0,
  hosts_active int NOT NULL DEFAULT 0,
  dropped      bigint NOT NULL DEFAULT 0,
  PRIMARY KEY (tenant_id, day)
);

-- ---------------------------------------------------------------------
-- 3. Assets
-- ---------------------------------------------------------------------
CREATE TABLE hosts (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id     uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  agent_id      text NOT NULL,                  -- stable id generated by the agent
  hostname      text NOT NULL,
  os_family     text, os_version text, kernel text,
  agent_version text,
  ip_addresses  inet[] DEFAULT '{}',
  tags          text[] DEFAULT '{}',
  status        text NOT NULL DEFAULT 'online' CHECK (status IN ('online','offline','paused','removed')),
  paused_reason text,                           -- e.g. 'over_plan_limit'
  last_seen_at  timestamptz,
  token_id      uuid REFERENCES enrollment_tokens(id),
  created_at    timestamptz NOT NULL DEFAULT now(),
  UNIQUE (tenant_id, agent_id)
);
CREATE INDEX hosts_tenant_status ON hosts (tenant_id, status);

CREATE TABLE sensors (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id    uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  name         text NOT NULL,
  site         text,
  status       text NOT NULL DEFAULT 'online',
  version      text,
  last_seen_at timestamptz,
  created_at   timestamptz NOT NULL DEFAULT now(),
  UNIQUE (tenant_id, name)
);

-- ---------------------------------------------------------------------
-- 4. Billing
-- ---------------------------------------------------------------------
CREATE TABLE subscriptions (
  id                    uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id             uuid NOT NULL UNIQUE REFERENCES tenants(id) ON DELETE CASCADE,
  plan_code             text NOT NULL REFERENCES plans(code),
  status                sub_status_t NOT NULL,
  billing_interval      text NOT NULL DEFAULT 'monthly',
  current_period_start  timestamptz,
  current_period_end    timestamptz,
  trial_ends_at         timestamptz,
  cancel_at_period_end  boolean NOT NULL DEFAULT false,
  pending_plan_code     text REFERENCES plans(code),      -- scheduled downgrade
  pending_effective_at  timestamptz,
  past_due_since        timestamptz,
  paystack_customer_code        text,
  paystack_subscription_code    text,                     -- null if you run your own scheduler
  paystack_authorization_code_enc bytea,                  -- encrypted reusable card token
  payment_channel       text NOT NULL DEFAULT 'card' CHECK (payment_channel IN ('card','mobile_money')),
  updated_at            timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE invoices (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id     uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  number        text NOT NULL UNIQUE,           -- sequential, immutable: INV-2026-000123
  status        text NOT NULL CHECK (status IN ('draft','open','paid','void','uncollectible')),
  amount_minor  bigint NOT NULL,                -- total INCLUDING tax
  tax_minor     bigint NOT NULL DEFAULT 0,      -- tax portion of amount_minor
  currency      char(3) NOT NULL DEFAULT 'KES',
  description   text,
  period_start  timestamptz, period_end timestamptz,
  due_at        timestamptz, paid_at timestamptz,
  pdf_path      text,
  created_at    timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE payments (
  id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id          uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  invoice_id         uuid REFERENCES invoices(id),
  provider           text NOT NULL DEFAULT 'paystack',
  provider_reference text NOT NULL UNIQUE,
  channel            text,                      -- card, mobile_money
  amount_minor       bigint NOT NULL,
  currency           char(3) NOT NULL DEFAULT 'KES',
  status             text NOT NULL CHECK (status IN ('pending','succeeded','failed','refunded')),
  created_at         timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE billing_events (                   -- every webhook, stored once (idempotency)
  id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id         uuid REFERENCES tenants(id) ON DELETE SET NULL,
  provider          text NOT NULL DEFAULT 'paystack',
  provider_event_id text NOT NULL,              -- event id or reference
  type              text NOT NULL,              -- charge.success, invoice.payment_failed, ...
  payload           jsonb NOT NULL,
  status            text NOT NULL DEFAULT 'received' CHECK (status IN ('received','processed','failed','ignored')),
  error             text,
  received_at       timestamptz NOT NULL DEFAULT now(),
  processed_at      timestamptz,
  UNIQUE (provider, provider_event_id, type)
);

-- ---------------------------------------------------------------------
-- 5. Detection and alerting
-- ---------------------------------------------------------------------
CREATE TABLE rules (                            -- global rule catalogue, versioned by the rule pack
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  key           text NOT NULL,                  -- stable id (Sigma rule UUID or our own)
  version       int  NOT NULL DEFAULT 1,
  title         text NOT NULL,
  description   text,
  severity      severity_t NOT NULL,
  sigma_yaml    text NOT NULL,
  compiled_sql  text,
  mitre         text[] DEFAULT '{}',
  guidance      text,                           -- plain-language "what to do"
  min_plan_code text NOT NULL REFERENCES plans(code) DEFAULT 'free',
  enabled       boolean NOT NULL DEFAULT true,
  created_at    timestamptz NOT NULL DEFAULT now(),
  UNIQUE (key, version)
);
CREATE TABLE tenant_rule_overrides (
  tenant_id         uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  rule_id           uuid NOT NULL REFERENCES rules(id),
  enabled           boolean,
  severity_override severity_t,
  params            jsonb DEFAULT '{}',          -- thresholds, windows
  PRIMARY KEY (tenant_id, rule_id)
);
CREATE TABLE custom_rules (                     -- Gold+: tenant-authored Sigma
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id  uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  title      text NOT NULL,
  severity   severity_t NOT NULL,
  sigma_yaml text NOT NULL,
  compiled_sql text,
  enabled    boolean NOT NULL DEFAULT true,
  created_by uuid REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE suppressions (
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id  uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  rule_id    uuid REFERENCES rules(id),         -- null = all rules
  match      jsonb NOT NULL,                    -- {"host":"web-01"} or {"src_ip":"41.90.0.5"}
  reason     text,
  expires_at timestamptz,
  created_by uuid REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE cases (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id   uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  number      int  NOT NULL,                    -- per-tenant sequence: CASE-12
  title       text NOT NULL,
  status      case_status_t NOT NULL DEFAULT 'new',
  priority    severity_t NOT NULL DEFAULT 'medium',
  assignee_id uuid REFERENCES users(id),
  created_by  uuid REFERENCES users(id),
  created_at  timestamptz NOT NULL DEFAULT now(),
  closed_at   timestamptz,
  UNIQUE (tenant_id, number)
);
CREATE TABLE alerts (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id     uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  rule_id       uuid REFERENCES rules(id),
  custom_rule_id uuid REFERENCES custom_rules(id),
  source        text NOT NULL DEFAULT 'rule' CHECK (source IN ('rule','custom_rule','suricata','fim','vuln','anomaly','host_offline')),
  host_id       uuid REFERENCES hosts(id) ON DELETE SET NULL,
  sensor_id     uuid REFERENCES sensors(id) ON DELETE SET NULL,
  severity      severity_t NOT NULL,
  status        alert_status_t NOT NULL DEFAULT 'open',
  title         text NOT NULL,
  fingerprint   text NOT NULL,                  -- hash(rule + entity) for deduplication
  entity        jsonb NOT NULL DEFAULT '{}',    -- {"src_ip":"203.0.113.9","user":"root"}
  hit_count     int NOT NULL DEFAULT 1,
  first_seen    timestamptz NOT NULL,
  last_seen     timestamptz NOT NULL,
  evidence      jsonb NOT NULL DEFAULT '[]',    -- sample event ids/times in ClickHouse
  enrichment    jsonb NOT NULL DEFAULT '{}',    -- reputation, geo
  assignee_id   uuid REFERENCES users(id),
  case_id       uuid REFERENCES cases(id) ON DELETE SET NULL,
  closed_at     timestamptz,
  created_at    timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX alerts_open_fingerprint ON alerts (tenant_id, fingerprint) WHERE status IN ('open','acknowledged');
CREATE INDEX alerts_tenant_status_seen ON alerts (tenant_id, status, last_seen DESC);
CREATE INDEX alerts_host ON alerts (host_id);

CREATE TABLE case_alerts (
  tenant_id uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  case_id   uuid NOT NULL REFERENCES cases(id)  ON DELETE CASCADE,
  alert_id  uuid NOT NULL REFERENCES alerts(id) ON DELETE CASCADE,
  PRIMARY KEY (case_id, alert_id)
);
CREATE TABLE comments (                         -- notes on alerts or cases
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id   uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  target_type text NOT NULL CHECK (target_type IN ('alert','case','finding')),
  target_id   uuid NOT NULL,
  author_id   uuid REFERENCES users(id),
  body        text NOT NULL,
  created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX comments_target ON comments (tenant_id, target_type, target_id);
CREATE TABLE case_timeline (
  id        uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  case_id   uuid NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
  actor_id  uuid REFERENCES users(id),
  action    text NOT NULL,                      -- status_changed, alert_added, comment_added, action_executed
  detail    jsonb NOT NULL DEFAULT '{}',
  at        timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE notification_channels (
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id  uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  type       text NOT NULL CHECK (type IN ('email','slack','teams','webhook','sms')),
  name       text NOT NULL,
  config_enc bytea NOT NULL,                    -- encrypted JSON (webhook URL, phone numbers)
  min_severity severity_t NOT NULL DEFAULT 'high',
  mode       text NOT NULL DEFAULT 'immediate' CHECK (mode IN ('immediate','digest')),
  enabled    boolean NOT NULL DEFAULT true
);
CREATE TABLE notification_deliveries (
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id  uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  alert_id   uuid REFERENCES alerts(id) ON DELETE CASCADE,
  channel_id uuid REFERENCES notification_channels(id) ON DELETE SET NULL,
  status     text NOT NULL DEFAULT 'queued' CHECK (status IN ('queued','sent','failed')),
  attempts   int NOT NULL DEFAULT 0,
  last_error text,
  sent_at    timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- 6. FIM, vulnerabilities, compliance
-- ---------------------------------------------------------------------
CREATE TABLE fim_baselines (
  tenant_id  uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  host_id    uuid NOT NULL REFERENCES hosts(id)   ON DELETE CASCADE,
  path       text NOT NULL,
  sha256     text NOT NULL,
  mode       text, owner text, size_bytes bigint,
  approved_by uuid REFERENCES users(id),
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (host_id, path)
);
CREATE TABLE packages (                         -- latest inventory per host
  tenant_id  uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  host_id    uuid NOT NULL REFERENCES hosts(id)   ON DELETE CASCADE,
  ecosystem  text NOT NULL,                     -- 'Debian:12','Ubuntu:22.04','PyPI','npm'
  name       text NOT NULL,
  version    text NOT NULL,
  seen_at    timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (host_id, ecosystem, name)
);
CREATE TABLE advisories (                       -- global: synced from OSV/distro feeds
  id         text PRIMARY KEY,                  -- CVE-2024-6387, DSA-5724-1, GHSA-...
  summary    text,
  severity   severity_t,
  cvss       numeric(3,1),
  epss       numeric(6,5),
  in_kev     boolean NOT NULL DEFAULT false,
  published_at timestamptz,
  modified_at  timestamptz
);
CREATE TABLE advisory_affected (
  advisory_id   text NOT NULL REFERENCES advisories(id) ON DELETE CASCADE,
  ecosystem     text NOT NULL,
  package       text NOT NULL,
  introduced    text,
  fixed_version text,
  PRIMARY KEY (advisory_id, ecosystem, package)
);
CREATE INDEX advisory_affected_pkg ON advisory_affected (ecosystem, package);
CREATE TABLE vuln_findings (
  id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id      uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  host_id        uuid NOT NULL REFERENCES hosts(id)   ON DELETE CASCADE,
  advisory_id    text NOT NULL REFERENCES advisories(id),
  package        text NOT NULL,
  installed_version text NOT NULL,
  fixed_version  text,
  status         finding_status_t NOT NULL DEFAULT 'open',
  accepted_reason text, accepted_until timestamptz,
  first_seen     timestamptz NOT NULL DEFAULT now(),
  last_seen      timestamptz NOT NULL DEFAULT now(),
  fixed_at       timestamptz,
  UNIQUE (host_id, advisory_id, package)
);
CREATE INDEX findings_tenant_status ON vuln_findings (tenant_id, status);

CREATE TABLE compliance_controls (              -- global catalogue
  id          text PRIMARY KEY,                 -- 'CIS-UBU2204-5.2.4'
  framework   text NOT NULL,                    -- 'CIS Ubuntu 22.04'
  title       text NOT NULL,
  severity    severity_t NOT NULL DEFAULT 'medium',
  remediation text
);
CREATE TABLE compliance_scans (
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id  uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  host_id    uuid NOT NULL REFERENCES hosts(id)   ON DELETE CASCADE,
  scanner    text NOT NULL,                     -- lynis / openscap
  score      numeric(5,2),
  scanned_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE compliance_results (
  tenant_id  uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  scan_id    uuid NOT NULL REFERENCES compliance_scans(id) ON DELETE CASCADE,
  control_id text NOT NULL REFERENCES compliance_controls(id),
  status     scan_status_t NOT NULL,
  detail     text,
  exception_reason text, exception_until timestamptz,
  PRIMARY KEY (scan_id, control_id)
);

-- ---------------------------------------------------------------------
-- 7. Prevention and response
-- ---------------------------------------------------------------------
CREATE TABLE allowlist_entries (                -- never block / never isolate
  id        uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  kind      text NOT NULL CHECK (kind IN ('ip','cidr','user','process')),
  value     text NOT NULL,
  reason    text,
  UNIQUE (tenant_id, kind, value)
);
CREATE TABLE response_tasks (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id    uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  host_id      uuid REFERENCES hosts(id) ON DELETE SET NULL,
  alert_id     uuid REFERENCES alerts(id) ON DELETE SET NULL,
  playbook_run_id uuid,                         -- FK added below
  action       text NOT NULL,                   -- block_ip, kill_process, disable_user, isolate_host
  params       jsonb NOT NULL,
  dry_run      boolean NOT NULL DEFAULT false,
  status       task_status_t NOT NULL DEFAULT 'pending_approval',
  requested_by uuid REFERENCES users(id),       -- null when raised by a playbook
  approved_by  uuid REFERENCES users(id),
  nonce        text NOT NULL,
  signature    bytea,                           -- ed25519 over canonical task JSON
  expires_at   timestamptz NOT NULL,
  executed_at  timestamptz,
  result       jsonb,
  rollback_of  uuid REFERENCES response_tasks(id),
  auto_expire_at timestamptz,                   -- e.g. IP block lifetime
  created_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX response_tasks_host_status ON response_tasks (host_id, status);
CREATE TABLE playbooks (
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id  uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  name       text NOT NULL,
  enabled    boolean NOT NULL DEFAULT false,
  mode       text NOT NULL DEFAULT 'dry_run' CHECK (mode IN ('dry_run','approval','auto')),
  trigger    jsonb NOT NULL,                    -- {"rule_key":"ssh-bruteforce","min_severity":"high"}
  conditions jsonb NOT NULL DEFAULT '[]',
  actions    jsonb NOT NULL,                    -- [{"action":"block_ip","ttl_minutes":120}]
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE playbook_runs (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id   uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  playbook_id uuid NOT NULL REFERENCES playbooks(id) ON DELETE CASCADE,
  alert_id    uuid REFERENCES alerts(id) ON DELETE SET NULL,
  status      text NOT NULL DEFAULT 'running',
  steps       jsonb NOT NULL DEFAULT '[]',
  started_at  timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz
);
ALTER TABLE response_tasks ADD CONSTRAINT response_tasks_run_fk
  FOREIGN KEY (playbook_run_id) REFERENCES playbook_runs(id) ON DELETE SET NULL;

-- ---------------------------------------------------------------------
-- 8. Audit log (append-only)
-- ---------------------------------------------------------------------
CREATE TABLE audit_log (
  id          bigserial PRIMARY KEY,
  tenant_id   uuid REFERENCES tenants(id) ON DELETE SET NULL,
  actor_type  text NOT NULL CHECK (actor_type IN ('user','system','agent','operator')),
  actor_id    uuid,
  action      text NOT NULL,                    -- login, token.revoke, plan.change, response.block_ip ...
  target_type text, target_id text,
  ip          inet,
  detail      jsonb NOT NULL DEFAULT '{}',
  at          timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX audit_tenant_time ON audit_log (tenant_id, at DESC);
-- In production: REVOKE UPDATE, DELETE ON audit_log FROM app_role;

-- ---------------------------------------------------------------------
-- 9. Row-level security: every tenant table is filtered by app.tenant_id
--    The API sets it per request:  SET LOCAL app.tenant_id = '<uuid>';
--    The app role must NOT be a superuser and must NOT own the tables.
-- ---------------------------------------------------------------------
DO $$
DECLARE t text;
BEGIN
  FOR t IN SELECT unnest(ARRAY[
    'memberships','enrollment_tokens','tenant_overrides','usage_daily','hosts','sensors',
    'subscriptions','invoices','payments','billing_events','tenant_rule_overrides','custom_rules',
    'suppressions','cases','alerts','case_alerts','comments','case_timeline',
    'notification_channels','notification_deliveries','fim_baselines','packages','vuln_findings',
    'compliance_scans','compliance_results','allowlist_entries','response_tasks','playbooks',
    'playbook_runs','audit_log'])
  LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format($p$CREATE POLICY tenant_isolation ON %I
      USING (tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid)
      WITH CHECK (tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid)$p$, t);
  END LOOP;
END $$;
-- Platform workers (detection, billing webhooks, schedulers) use a separate role with BYPASSRLS
-- and must always filter by tenant_id explicitly in code.
