# VPS Deployment Configuration: Nginx, Directories, and Environment Files

This guide prepares a VPS for hosting two environments of **Sec Oyaro
Corp**:

- **Staging:** `staging.YOURDOMAIN.com`
- **Production:** `app.YOURDOMAIN.com`

It configures Nginx as a reverse proxy, creates separate deployment
directories, and prepares environment files for the two Docker Compose
projects.

> **Important:** Replace every `YOURDOMAIN.com` placeholder with your
> real domain before applying the Nginx or Certbot configuration. Do not
> start either Compose project until the required container images have
> been built and published.

## 1. Prerequisites

Before proceeding, make sure that:

- You have SSH access to the VPS with an account that can use `sudo`.
- Nginx is installed and running.
- Docker and the Docker Compose plugin are installed.
- Your domain's DNS can be managed.
- The `staging` and `app` DNS records will point to the VPS public IP
  address.
- The file `docker-compose.production.yml` is available and is
  configured to use the environment variables described below.

This guide assumes the application containers will expose their UI
services on the VPS loopback interface:

Environment Public hostname VPS application port

---

Staging `staging.YOURDOMAIN.com` `8081`
Production `app.YOURDOMAIN.com` `8082`

The ports are examples based on this deployment layout. Ensure they
match the port mappings in your Compose file.

## 2. Configure Nginx as a reverse proxy

Nginx will accept incoming HTTP requests for each subdomain and forward
them to the corresponding application port on the VPS.

### 2.1 Create the Nginx site configuration

Create the configuration file:

```bash
sudo nano /etc/nginx/sites-available/sec-oyaro-corp
```

Add the following configuration, replacing `YOURDOMAIN.com` with your
actual domain:

```nginx
server {
    listen 80;
    server_name staging.YOURDOMAIN.com;

    location / {
        proxy_pass http://127.0.0.1:8081;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

server {
    listen 80;
    server_name app.YOURDOMAIN.com;

    location / {
        proxy_pass http://127.0.0.1:8082;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

**What this configuration does:**

- `listen 80` makes each server block accept HTTP traffic.
- `server_name` selects the virtual host based on the requested
  subdomain.
- `proxy_pass` forwards requests to the appropriate local application
  port.
- `Host` preserves the original hostname sent by the client.
- `X-Real-IP` and `X-Forwarded-For` pass the client's IP information
  to the upstream application.
- `X-Forwarded-Proto` tells the application which protocol the
  original request used.

The `127.0.0.1` address keeps the upstream connection on the VPS itself.
The application ports should therefore not need to be exposed publicly
if Nginx is the intended public entry point.

### 2.2 Enable the Nginx site

Create a symbolic link from `sites-available` to `sites-enabled`:

```bash
sudo ln -s /etc/nginx/sites-available/sec-oyaro-corp \
  /etc/nginx/sites-enabled/sec-oyaro-corp
```

If the link already exists, do not create a duplicate. Inspect it and
update the existing configuration file instead.

Validate the Nginx configuration:

```bash
sudo nginx -t
```

Only reload Nginx if the test succeeds:

```bash
sudo systemctl reload nginx
```

If the test fails, read the reported file and line number, correct the
configuration, and run `sudo nginx -t` again before reloading.

### 2.3 Confirm DNS before enabling HTTPS

Create or verify these DNS records with your DNS provider:

Type Name/Host Value

---

A `staging` VPS public IPv4 address
A `app` VPS public IPv4 address

If you use IPv6, add appropriate AAAA records only when the VPS is
reachable over IPv6.

Check that both hostnames resolve to the expected VPS address:

```bash
dig +short staging.YOURDOMAIN.com
dig +short app.YOURDOMAIN.com
```

You can also test the HTTP virtual hosts after DNS has propagated:

```bash
curl -I http://staging.YOURDOMAIN.com
curl -I http://app.YOURDOMAIN.com
```

A successful DNS lookup only confirms name resolution; it does not
guarantee that the application is running or that the reverse proxy is
healthy.

### 2.4 Enable HTTPS with Certbot

> **Do not run this command until you have replaced the domain
> placeholders, both DNS records resolve to this VPS, and inbound HTTP
> traffic on port 80 is reachable.**

Request certificates and let Certbot update the Nginx configuration:

```bash
sudo certbot --nginx \
  -d staging.YOURDOMAIN.com \
  -d app.YOURDOMAIN.com
```

Follow the prompts and choose the HTTPS redirect option if appropriate
for your deployment.

After Certbot completes, verify the Nginx configuration:

```bash
sudo nginx -t
sudo systemctl reload nginx
```

Check certificate renewal configuration:

```bash
sudo certbot renew --dry-run
```

## 3. Prepare the VPS deployment directories

Keep deployment configuration separate from application source code.
This makes it easier to update the application without overwriting
environment-specific configuration.

Create the directory structure:

```bash
sudo mkdir -p /opt/sec-oyaro/staging
sudo mkdir -p /opt/sec-oyaro/production
```

Assign ownership to the deployment user:

```bash
sudo chown -R "$USER":"$USER" /opt/sec-oyaro
```

The resulting layout will be:

```text
/opt/sec-oyaro/
├── docker-compose.production.yml
├── deploy.sh
├── migrate.sh
├── rollback.sh
├── sops-env.sh
├── rotate-secrets.sh
├── backup.sh
├── restore-drill.sh
├── docker-compose.restore.yml
├── sec-oyaro-backup@.service
├── sec-oyaro-backup@.timer
├── monitoring/
├── migrations/
├── schema_postgres.sql
├── schema_clickhouse.sql
├── staging/
│   ├── .env.enc
│   └── state/
└── production/
    ├── .env.enc
    └── state/
```

Copy the production Compose file, deployment scripts, and database schemas
to the shared deployment directory:

```text
/opt/sec-oyaro/
├── docker-compose.production.yml
├── deploy.sh
├── migrate.sh
├── rollback.sh
├── sops-env.sh
├── rotate-secrets.sh
├── backup.sh
├── restore-drill.sh
├── docker-compose.restore.yml
├── sec-oyaro-backup@.service
├── sec-oyaro-backup@.timer
├── monitoring/
├── migrations/
├── schema_postgres.sql
└── schema_clickhouse.sql
```

From the repository root, transfer the files with `scp`:

```bash
scp deploy/docker-compose.production.yml deploy/deploy.sh deploy/migrate.sh \
  deploy/rollback.sh deploy/sops-env.sh deploy/rotate-secrets.sh \
  deploy/backup.sh deploy/restore-drill.sh deploy/docker-compose.restore.yml \
  deploy/systemd/sec-oyaro-backup@.service deploy/systemd/sec-oyaro-backup@.timer \
  docs/schema_postgres.sql docs/schema_clickhouse.sql \
  YOUR_SSH_USER@YOUR_VPS_HOST:/tmp/
scp -r deploy/monitoring docs/migrations YOUR_SSH_USER@YOUR_VPS_HOST:/tmp/
```

Then, on the VPS, move them into place:

```bash
sudo mv /tmp/docker-compose.production.yml /tmp/deploy.sh /tmp/migrate.sh \
  /tmp/rollback.sh /tmp/sops-env.sh /tmp/rotate-secrets.sh \
  /tmp/backup.sh /tmp/restore-drill.sh /tmp/docker-compose.restore.yml \
  /tmp/sec-oyaro-backup@.service /tmp/sec-oyaro-backup@.timer \
  /tmp/schema_postgres.sql /tmp/schema_clickhouse.sql /tmp/monitoring /tmp/migrations \
  /opt/sec-oyaro/
sudo chown "$USER":"$USER" /opt/sec-oyaro/docker-compose.production.yml \
  /opt/sec-oyaro/deploy.sh /opt/sec-oyaro/migrate.sh \
  /opt/sec-oyaro/rollback.sh /opt/sec-oyaro/sops-env.sh \
  /opt/sec-oyaro/rotate-secrets.sh /opt/sec-oyaro/backup.sh \
  /opt/sec-oyaro/restore-drill.sh /opt/sec-oyaro/docker-compose.restore.yml \
  /opt/sec-oyaro/sec-oyaro-backup@.service /opt/sec-oyaro/sec-oyaro-backup@.timer \
  /opt/sec-oyaro/schema_postgres.sql /opt/sec-oyaro/schema_clickhouse.sql
sudo chown -R "$USER":"$USER" /opt/sec-oyaro/migrations
sudo chmod 700 /opt/sec-oyaro/deploy.sh /opt/sec-oyaro/migrate.sh \
  /opt/sec-oyaro/rollback.sh /opt/sec-oyaro/sops-env.sh \
  /opt/sec-oyaro/rotate-secrets.sh /opt/sec-oyaro/backup.sh \
  /opt/sec-oyaro/restore-drill.sh
```

Replace `YOUR_SSH_USER` and `YOUR_VPS_HOST` with the appropriate SSH
username and VPS hostname or IP address.

## 4. Create environment files

Each environment must have its own SOPS-encrypted `.env.enc` file. The
decrypted file exists only temporarily during deployment; the VPS age
private key must remain outside the repository and readable only by the
deployment account.

The API sends verification messages over SMTP with STARTTLS. Set the SMTP
host and port, sender address, and public HTTPS URL of this environment in
each encrypted environment file. Set both SMTP username and password if
the provider requires authentication; otherwise leave both blank. Do not
commit SMTP credentials. For local development, copy `.env.example` and
set `PUBLIC_APP_URL=http://localhost:5173`; signup returns an explicit
service error until a reachable SMTP server and sender are configured.
Additional disposable email domains can be blocked with the optional
comma-separated `DISPOSABLE_EMAIL_DOMAINS` setting.

### Create Better Stack heartbeat monitors

The `STAGING_TOKEN` and `PRODUCTION_TOKEN` values in the examples below
are placeholders, not tokens to generate yourself. Better Stack creates a
different heartbeat URL for each monitor:

1. Sign in to [Better Stack](https://uptime.betterstack.com/).
2. Open **Heartbeats** in Better Stack Uptime and choose **Create
   heartbeat**.
3. Create a staging monitor, for example `Sec Oyaro staging backup`.
   Set its expected check-in interval to 30 hours; the backup runs nightly
   with up to 15 minutes of random delay.
4. Save the monitor and copy its heartbeat URL. It has this form:

   ```text
   https://uptime.betterstack.com/api/v1/heartbeat/<monitor-token>
   ```

5. Repeat to create a separate production monitor and copy its URL. Keep
   both URLs private: anyone with a URL can send check-ins to its monitor.

Put each copied URL in the matching environment file below, replacing the
entire example URL (including `STAGING_TOKEN` or `PRODUCTION_TOKEN`).
These URLs are credentials; they will be protected in the SOPS-encrypted
`.env.enc` files. Configure failure and recovery notifications for both
monitors, including your desired phone/SMS escalation.

### 4.1 Staging environment

Create a temporary staging dotenv file on a trusted workstation:

```bash
nano staging.env
```

Add:

```dotenv
IMAGE_TAG=initial
UI_PORT=8081

POSTGRES_PASSWORD=REPLACE_WITH_STAGING_POSTGRES_PASSWORD
CLICKHOUSE_PASSWORD=REPLACE_WITH_STAGING_CLICKHOUSE_PASSWORD
EVENT_INGEST_TOKEN=REPLACE_WITH_STAGING_INGEST_TOKEN
GRAFANA_ADMIN_PASSWORD=REPLACE_WITH_STAGING_GRAFANA_PASSWORD
POSTGRES_HOST_PORT=15432
CLICKHOUSE_HTTP_HOST_PORT=18123
RESTIC_REPOSITORY=REPLACE_WITH_RESTIC_REPOSITORY_URL
RESTIC_PASSWORD=REPLACE_WITH_A_LONG_RANDOM_RESTIC_PASSWORD
BACKUP_HEARTBEAT_URL=https://uptime.betterstack.com/api/v1/heartbeat/STAGING_TOKEN
SMTP_HOST=REPLACE_WITH_SMTP_HOST
SMTP_PORT=587
SMTP_USERNAME=REPLACE_WITH_SMTP_USERNAME
SMTP_PASSWORD=REPLACE_WITH_SMTP_PASSWORD
SMTP_FROM_EMAIL=REPLACE_WITH_VERIFIED_SENDER_ADDRESS
PUBLIC_APP_URL=https://REPLACE_WITH_STAGING_APP_HOST
UI_ORIGIN=https://REPLACE_WITH_STAGING_APP_HOST
```

### 4.2 Production environment

Create a temporary production dotenv file on a trusted workstation:

```bash
nano production.env
```

Add:

```dotenv
IMAGE_TAG=initial
UI_PORT=8082

POSTGRES_PASSWORD=REPLACE_WITH_PRODUCTION_POSTGRES_PASSWORD
CLICKHOUSE_PASSWORD=REPLACE_WITH_PRODUCTION_CLICKHOUSE_PASSWORD
EVENT_INGEST_TOKEN=REPLACE_WITH_PRODUCTION_INGEST_TOKEN
GRAFANA_ADMIN_PASSWORD=REPLACE_WITH_PRODUCTION_GRAFANA_PASSWORD
POSTGRES_HOST_PORT=25432
CLICKHOUSE_HTTP_HOST_PORT=28123
RESTIC_REPOSITORY=REPLACE_WITH_RESTIC_REPOSITORY_URL
RESTIC_PASSWORD=REPLACE_WITH_A_DIFFERENT_LONG_RANDOM_RESTIC_PASSWORD
BACKUP_HEARTBEAT_URL=https://uptime.betterstack.com/api/v1/heartbeat/PRODUCTION_TOKEN
SMTP_HOST=REPLACE_WITH_SMTP_HOST
SMTP_PORT=587
SMTP_USERNAME=REPLACE_WITH_SMTP_USERNAME
SMTP_PASSWORD=REPLACE_WITH_SMTP_PASSWORD
SMTP_FROM_EMAIL=REPLACE_WITH_VERIFIED_SENDER_ADDRESS
PUBLIC_APP_URL=https://REPLACE_WITH_PRODUCTION_APP_HOST
UI_ORIGIN=https://REPLACE_WITH_PRODUCTION_APP_HOST
```

### 4.3 Generate strong, unique secrets

Generate each password/token independently:

```bash
openssl rand -hex 32
```

Use different values for:

1.  Staging PostgreSQL password
2.  Staging ClickHouse password
3.  Production PostgreSQL password
4.  Production ClickHouse password
5.  Staging event-ingestion bearer token
6.  Production event-ingestion bearer token
7.  A unique Grafana administrator password in each environment
8.  A Restic repository password for staging
9.  A different Restic repository password for production

Do not reuse staging credentials in production. Keep the plaintext
dotenv files and age private key in an approved secrets manager; never
commit them to Git.

### 4.4 Encrypt environment files with SOPS and age

Install `sops` and `age` on the trusted workstation and VPS. Generate an
age key on the VPS and keep it outside `/opt/sec-oyaro`:

```bash
sudo install -d -m 700 -o "$USER" -g "$USER" /etc/sops/age
age-keygen -o /etc/sops/age/keys.txt
chmod 600 /etc/sops/age/keys.txt
age-keygen -y /etc/sops/age/keys.txt
```

The last command prints the public `age1...` recipient. Keep the private
key on the VPS and store the recipient in your password manager. On the
workstation, encrypt each file for that recipient:

```bash
export AGE_RECIPIENT=age1REPLACE_WITH_VPS_PUBLIC_RECIPIENT
sops encrypt --age "$AGE_RECIPIENT" --input-type dotenv --output-type dotenv \
  staging.env > staging.env.enc
sops encrypt --age "$AGE_RECIPIENT" --input-type dotenv --output-type dotenv \
  production.env > production.env.enc
```

Copy only the encrypted files to the VPS:

```bash
scp staging.env.enc YOUR_SSH_USER@YOUR_VPS_HOST:/opt/sec-oyaro/staging/.env.enc
scp production.env.enc YOUR_SSH_USER@YOUR_VPS_HOST:/opt/sec-oyaro/production/.env.enc
```

The GitHub deployment workflows set
`SOPS_AGE_KEY_FILE=/etc/sops/age/keys.txt`; for a manual deploy, export
that variable in the shell first. Restrict `.env.enc` to owner read/write.
The deploy scripts decrypt it to a mode-600 temporary file, pass that
file to Compose, and remove it on exit. Keep encrypted and plaintext
files out of the repository. Avoid printing decrypted values into CI or
shell logs.

## 5. Important deployment notes

### `IMAGE_TAG=initial` is a placeholder

The value `initial` is not a guarantee that an image exists. It is a
temporary tag to be replaced with a tag that has actually been built and
published to the container registry.

Do not start either Compose project until:

- The application images have been built.
- The images have been pushed to the intended registry.
- The Compose file references the correct image names and tags.
- The `IMAGE_TAG` value in the relevant `.env` file matches a
  published image.
- The required environment variables are present.

### Keep staging and production isolated

At minimum:

- Use different database passwords for each environment.
- Use separate application ports.
- Avoid pointing staging at production databases or storage.
- Confirm that persistent Docker volumes are not accidentally shared
  between environments.
- Restrict access to production credentials and backups.

### Protect the environment files

Make sure `.env` files are excluded from source control. For example,
add the following entries to the repository's `.gitignore` if they are
not already covered:

```gitignore
.env
.env.*
!.env.example
```

An `.env.example` file may contain variable names and safe placeholder
values, but it must not contain real credentials.

## 6. Pre-deployment verification checklist

Use this checklist before starting the application containers:

- [ ] Replaced `YOURDOMAIN.com` in the Nginx configuration.
- [ ] Confirmed the staging and production DNS records point to the
      VPS.
- [ ] Enabled the Nginx site.
- [ ] `sudo nginx -t` completes successfully.
- [ ] Nginx has been reloaded.
- [ ] Confirmed both HTTP hostnames reach the expected virtual hosts.
- [ ] Issued HTTPS certificates with Certbot.
- [ ] Confirmed certificate renewal with
      `sudo certbot renew --dry-run`.
- [ ] Created `/opt/sec-oyaro/staging` and
      `/opt/sec-oyaro/production`.
- [ ] Copied the Compose file to
      `/opt/sec-oyaro/docker-compose.production.yml`.
- [ ] Installed `sops` and `age` on the VPS and workstation.
- [ ] Created an age key outside the deployment directory.
- [ ] Created and uploaded both `.env.enc` files.
- [ ] Generated separate database, ingestion-token, and Grafana secrets.
- [ ] Confirmed the Compose file's port mappings and
      environment-variable names match these files.
- [ ] Built and published the required images.
- [ ] Replaced the placeholder image tag with a published tag.

**Do not start the Compose projects until the image and configuration
checks are complete.**

## 8. Observability, uptime alerts, and secret rotation

The production Compose project starts Prometheus, Grafana, PostgreSQL and
Redis exporters, a blackbox probe, and the Redis Streams event worker.
Prometheus scrapes API request counts/latency, worker stream lag/pending
age, ClickHouse's native metrics endpoint, and the exporters. Grafana's
`Sec Oyaro Platform` dashboard and Prometheus alert rules are provisioned
from the deployment bundle.

Prometheus and Grafana are bound to `127.0.0.1` on VPS ports 9090 and 3000;
do not expose them on the public interface. To access Grafana, create an
SSH tunnel from your workstation:

```bash
ssh -L 3000:127.0.0.1:3000 YOUR_SSH_USER@YOUR_VPS_HOST
```

Then open `http://localhost:3000` and sign in with `admin` and the
environment's Grafana password. The dashboard shows API p95 latency,
request rate, service scrape health, ClickHouse query rate, Redis
undelivered queue lag, and pending messages.

Prometheus runs inside the VPS. It cannot provide an independent alert
when the VPS or its network is unreachable. Create an external Better
Stack uptime monitor for the public staging and production
`https://<hostname>/healthz` endpoints. Configure a 30-second check
interval, alert on the first failed check (or the shortest supported
retry window), and add an SMS/phone-call escalation policy for your
verified phone number. Configure a recovery notification too. Exact
delivery time depends on Better Stack plan, probe location, and carrier;
run a deliberate test outage and verify end-to-end phone delivery before
relying on a two-minute target.

For code-free secret rotation, edit the encrypted file with SOPS:

```bash
sops edit /opt/sec-oyaro/staging/.env.enc
```

Then recreate only the affected containers with the same Compose project,
image tag, and decrypted env file. This restarts containers but does not
rebuild or redeploy application code. The event-ingestion token can be
rotated by changing `EVENT_INGEST_TOKEN` and recreating `api`; clients
must then use the new token. For database passwords, first rotate the
database role password in PostgreSQL/ClickHouse using a controlled
overlap or maintenance procedure, then update the encrypted dotenv and
recreate the API, worker, and corresponding exporter. Updating the
PostgreSQL/ClickHouse container environment alone does not change an
existing database user's password. Grafana's persisted administrator
password may need an explicit Grafana CLI reset as well as an encrypted
dotenv update.

### Connect desktop database tools over SSH

The PostgreSQL and ClickHouse container sections in
`docker-compose.production.yml` publish their client ports only on the
VPS loopback interface. The staging and production mappings use separate
host ports so both environments can run at once. Set the following values
in each environment's encrypted dotenv file (the examples in section 4
include them):

| Environment | `POSTGRES_HOST_PORT` | `CLICKHOUSE_HTTP_HOST_PORT` |
| ----------- | -------------------: | --------------------------: |
| Staging     |              `15432` |                     `18123` |
| Production  |              `25432` |                     `28123` |

If you already created `.env.enc`, update it on the VPS with SOPS:

```bash
SOPS_AGE_KEY_FILE=/etc/sops/age/keys.txt \
  sops edit /opt/sec-oyaro/staging/.env.enc
```

For production, edit `/opt/sec-oyaro/production/.env.enc`. Do not add host
firewall rules or change these Compose bindings to `0.0.0.0`: remote
database access should go through SSH, not directly over the public
internet. The encrypted values alone do not open the ports: run the
normal deployment workflow so it copies the updated Compose file and
recreates the PostgreSQL and ClickHouse containers with these
loopback-only mappings. No database data is removed; named volumes are
preserved.

On your workstation, open a tunnel for the environment you want to view
and leave the command running. Replace the SSH user and host with your
VPS connection details.

Staging:

```bash
ssh -N \
  -L 15432:127.0.0.1:15432 \
  -L 18123:127.0.0.1:18123 \
  YOUR_SSH_USER@YOUR_VPS_HOST
```

Production:

```bash
ssh -N \
  -L 25432:127.0.0.1:25432 \
  -L 28123:127.0.0.1:28123 \
  YOUR_SSH_USER@YOUR_VPS_HOST
```

You can use these mappings in desktop clients:

- **pgAdmin 4:** Register a server and set **Host name/address** to
  `127.0.0.1`, **Port** to the staging `15432` or production `25432`,
  **Maintenance database** to `platform`, and **Username** to `platform`.
  Enter the matching PostgreSQL password from your approved password
  manager. Keep SSL at `Prefer` or `Disable` unless PostgreSQL TLS is
  configured; SSH encrypts the tunnel.
- **ClickHouse GUI:** DBeaver Community supports ClickHouse. Create a
  ClickHouse connection using host `127.0.0.1`, HTTP port `18123`
  (staging) or `28123` (production), database `sec`, user `platform`,
  and that environment's ClickHouse password. Use the HTTP protocol.
  The `sec.events` table should then be available in the navigator.
- **Built-in ClickHouse web UI:** If enabled by the installed ClickHouse
  image, open `http://127.0.0.1:18123/play` for staging or
  `http://127.0.0.1:28123/play` for production while the tunnel is open,
  then authenticate as `platform`. DBeaver is the fallback if `/play`
  is unavailable.

The PostgreSQL image uses its normal `5432` container port, and the
ClickHouse server image's HTTP interface uses `8123`; Compose maps those
container ports to the loopback-only host ports above. The ClickHouse
native TCP port `9000` is intentionally not published. Close the SSH
tunnel when finished.

### Nightly encrypted database backups

The production ClickHouse image mounts a dedicated backup disk at
`/var/lib/clickhouse/backups`. `backup.sh` creates a PostgreSQL custom
dump and a native ClickHouse `BACKUP DATABASE sec`, then sends both
artifacts to a Restic repository. Restic encrypts repository data using
`RESTIC_PASSWORD`; use a different encryption password and repository for
each environment. Choose either a dedicated SFTP server or BorgBase as
the offsite storage backend below. The repository location and
credentials go in the SOPS-encrypted environment file.

On Ubuntu/Debian, install Restic and the required archive/network tools:

```bash
sudo apt-get update
sudo apt-get install -y restic curl tar openssl
```

SOPS, age, and Docker Compose should already be installed from the
previous setup steps. Keep repository credentials and the Restic
encryption password out of the repository. SOPS encrypts each
environment's `RESTIC_REPOSITORY`, `RESTIC_PASSWORD`, and Better Stack
heartbeat URL in `.env.enc`.

#### Option A: dedicated SFTP server

Create a dedicated SFTP account and a separate repository path for each
environment on storage outside the VPS failure domain. Configure a
dedicated SSH key for the deployment account and pin the SFTP server's
host key in that account's `~/.ssh/known_hosts`. Use repository URLs such
as:

```dotenv
RESTIC_REPOSITORY=sftp:BACKUP_USER@BACKUP_HOST:/srv/restic/sec-oyaro/staging
```

Use `/srv/restic/sec-oyaro/production` for production, and set a unique
`RESTIC_PASSWORD` for each Restic repository.

#### Option B: BorgBase-managed storage

BorgBase offers native Restic repositories. Restic connects to them over
HTTPS; do not use an SFTP-style URL or an SSH key for this option.

1. Sign in to [BorgBase](https://www.borgbase.com/) and create a
   repository with **Restic** selected as its format.
2. Create separate repositories for staging and production. Choose a
   storage region and consider quota limits so one environment cannot
   consume all account storage.
3. Open BorgBase's setup instructions for the repository and copy its
   complete URL. It has this form:

   ```text
   rest:https://<repository-user>:<borgbase-repository-password>@<repository-id>.repo.borgbase.com
   ```

4. Put that exact URL in the matching environment's
   `RESTIC_REPOSITORY`. The URL contains BorgBase authentication
   credentials; store it only in the SOPS-encrypted `.env.enc` file.
5. Set `RESTIC_PASSWORD` to a separate, strong, unique Restic encryption
   password. BorgBase's repository password in the URL and Restic's
   `RESTIC_PASSWORD` serve different purposes. Save both securely in an
   approved password manager and keep a protected recovery copy of the
   Restic password; losing it makes the encrypted snapshots
   unrecoverable.
6. Configure BorgBase repository monitoring to alert when no new backup
   arrives within a little more than the nightly interval. Configure an
   email, Pushover, or webhook alert in the BorgBase account. Keep the
   Better Stack heartbeat as an additional independent signal for job
   failures and phone escalation.

See BorgBase's [Restic setup guide](https://docs.borgbase.com/setup/restic)
and [repository monitoring settings](https://docs.borgbase.com/repositories/settings).

Initialize each repository and run a first backup manually:

```bash
SOPS_AGE_KEY_FILE=/etc/sops/age/keys.txt \
  /opt/sec-oyaro/backup.sh staging --init
SOPS_AGE_KEY_FILE=/etc/sops/age/keys.txt \
  /opt/sec-oyaro/backup.sh production --init
```

Only use `--init` for a new, empty repository. Subsequent runs omit it.
Each successful run performs a repository integrity check and retains
the last 7 daily, 5 weekly, and 12 monthly snapshots per environment.
`--prune` reclaims space remotely. Failed runs call the configured
Better Stack heartbeat's `/fail` endpoint; without that call, a missed
heartbeat also alerts.

After installing the timers, run a deliberate test failure and verify the
phone alert for each monitor. A heartbeat monitor is external to the VPS,
so it can also alert when the VPS is unreachable. For BorgBase, also enable
its repository-level missed-backup alert; this can detect a backup that
silently stops running even if the client cannot send its Better Stack
failure notification.

Install the included systemd service and timer on the VPS. Change
`User=sec-oyaro` in the service file to the actual deployment account if
it differs; that account must be able to access Docker, the age key, and
the encrypted environment files. For the SFTP option, it must also have
the SFTP SSH key and known-hosts entry. BorgBase's HTTPS URL credentials
are loaded from the encrypted environment file instead.

```bash
sudo install -m 644 /opt/sec-oyaro/sec-oyaro-backup@.service \
  /etc/systemd/system/
sudo install -m 644 /opt/sec-oyaro/sec-oyaro-backup@.timer \
  /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now \
  sec-oyaro-backup@staging.timer sec-oyaro-backup@production.timer
systemctl list-timers 'sec-oyaro-backup@*'
```

Inspect status and logs with:

```bash
systemctl status sec-oyaro-backup@staging.service
journalctl -u sec-oyaro-backup@staging.service --since today
```

### Quarterly clean-machine restore drill

At least quarterly, provision a separate clean Linux machine with Docker,
Restic, SOPS, age, `openssl`, and `tar`. Copy the encrypted environment
file, `sops-env.sh`, `restore-drill.sh`, `docker-compose.restore.yml`, and
the `monitoring/` directory to `/opt/sec-oyaro`; provision the age private
key and required offsite credentials from your secured recovery store.
For BorgBase, the encrypted environment file provides the HTTPS
repository URL and BorgBase authentication; for SFTP, provision the SSH
identity and host key. Do not copy or attach the production Docker
volumes. Run:

```bash
SOPS_AGE_KEY_FILE=/etc/sops/age/keys.txt \
  /opt/sec-oyaro/restore-drill.sh production latest
```

The script downloads the selected snapshot, starts isolated empty
PostgreSQL and ClickHouse containers with fresh volumes, restores both
databases, queries the restored tenant and event tables, prints their
row counts and elapsed seconds, and removes only its uniquely named test
containers and volumes on exit. Save the command output and snapshot ID
with the quarterly recovery evidence. Investigate any failed restore or
query before considering the drill successful.

## 7. Configure GitHub Actions deployments

The workflows in `.github/workflows/` run this release sequence:

1. Pull requests to `main` and `develop` run API/UI linting, type checks,
   unit tests, pre-commit checks, and production Docker image builds. Images
   are not published for pull requests.
2. After a successful push to `main`, the tested commit's API and UI images
   are pushed to GitHub Container Registry (GHCR), tagged with the full
   commit SHA, and deployed to staging. Deployment waits for PostgreSQL and
   ClickHouse, applies their schemas, and seeds demo data in staging only
   before starting the application image.
3. Production deployment starts after staging succeeds, then waits for the
   required approval configured on the `production` GitHub Environment.
4. A manual rollback workflow deploys the environment's previous successful
   image and verifies its health.

### 7.1 Protect merges to `main`

These settings are made on GitHub in your repository; they are not files
you edit in the code.

1. Open `https://github.com/Brianoyaro/sec_oyaro_corp`.
2. Select **Settings** in the repository navigation.
3. Under **Code and automation**, select **Rules → Rulesets**.
4. Select **New ruleset → New branch ruleset**.
5. Name it `Protect main`, set **Enforcement status** to **Active**, and
   under **Target branches** choose **Add target → Include default branch**
   (or add the branch name `main`).
6. Under **Rules**, enable **Require a pull request before merging**.
   Choose the required number of approvals that fits your team.
7. Enable **Require status checks to pass**. If GitHub asks you to
   search/select checks, first make sure a pull request has run the
   `Code Quality` workflow. Then select these job checks:
   - `API Quality`
   - `UI Quality`
   - `Pre-commit Checks`
   - `Docker Image Build`
8. Save the ruleset.

If you do not see **Rulesets**, use **Settings → Branches → Add branch
protection rule**, enter `main` as the branch name pattern, and enable
**Require a pull request before merging** and **Require status checks to
pass before merging**. Select the same four checks and save the rule.

Do not enable administrator bypass unless that is an explicit repository
policy. After saving, open a pull request targeting `main`; GitHub should
show the four checks as required before the merge button is enabled.

### 7.2 Create GitHub Environments and secrets

#### Create the deployment SSH key

Use a computer you trust (not a public/shared computer). In a terminal,
generate a key pair dedicated to GitHub Actions:

```bash
ssh-keygen -t ed25519 -C "github-actions-sec-oyaro" -f ./sec-oyaro-deploy-key
```

When asked for a passphrase, press Enter twice to leave it empty so the
automated workflow can use the key. Keep `sec-oyaro-deploy-key` private;
never upload or commit that file. The file
`sec-oyaro-deploy-key.pub` is the public half and is safe to install on
the VPS.

Add the public key to the VPS deployment account's
`~/.ssh/authorized_keys`. For example, from the directory containing the
key, run:

```bash
ssh-copy-id -i ./sec-oyaro-deploy-key.pub YOUR_VPS_USER@YOUR_VPS_HOST
```

Replace both placeholders with your actual VPS username and DNS name/IP.
If `ssh-copy-id` is unavailable, append the contents of
`sec-oyaro-deploy-key.pub` to that account's `~/.ssh/authorized_keys`
using your VPS provider's console. Confirm you can log in with the new
key before adding it to GitHub:

```bash
ssh -i ./sec-oyaro-deploy-key YOUR_VPS_USER@YOUR_VPS_HOST
```

The VPS account must own `/opt/sec-oyaro` and be able to run Docker
commands. Log out after confirming access.

#### Verify the VPS host key

GitHub Actions checks the VPS identity using `VPS_KNOWN_HOSTS`. On the
VPS (using its provider console or an already trusted SSH connection),
display the SSH server's Ed25519 host-key fingerprint:

```bash
sudo ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

On your computer, obtain the host-key line:

```bash
ssh-keyscan -t ed25519 YOUR_VPS_HOST
```

Compare the fingerprint from `ssh-keyscan` with the fingerprint
displayed directly on the VPS. Only use the output if they match. Save
the complete matching line (it begins with the host name/IP and
`ssh-ed25519`); that complete line is the value for `VPS_KNOWN_HOSTS`.
Do not use an unverified scan result.

#### Create environments and save secrets

Create two GitHub Environments with these exact names:
`staging` and `production`.

For each environment:

1. Go to the repository's **Settings → Environments**.
2. Select **New environment**, enter `staging`, and select **Configure
   environment**.
3. Under **Environment secrets**, select **Add secret**. Add each secret
   below, using the same secret name in both environments. Use the
   appropriate staging or production VPS value if they are different.
4. Repeat for an environment named `production`.

| Secret                | Value                                                                    |
| --------------------- | ------------------------------------------------------------------------ |
| `VPS_HOST`            | VPS DNS name or IP address, without `ssh://`                             |
| `VPS_USER`            | SSH account that owns `/opt/sec-oyaro` and can run Docker                |
| `VPS_SSH_PRIVATE_KEY` | Entire contents of `sec-oyaro-deploy-key` (the private file, not `.pub`) |
| `VPS_KNOWN_HOSTS`     | Complete host-key line verified in the previous section                  |

Use the same host and deployment key in both environments if both deploy
to this VPS. To copy the private key contents, open the private key file
in a text editor, copy every line including the `BEGIN` and `END` lines,
and paste it into the `VPS_SSH_PRIVATE_KEY` secret value. Never paste the
private key into an issue, pull request, chat, or repository file.

#### Require production approval

1. Open **Settings → Environments → production**.
2. Under **Deployment protection rules**, enable **Required reviewers**.
3. Add the person/team responsible for production approval and save.
4. Under **Deployment branches and tags**, restrict deployments to
   `main` if that option is available.

The `Deploy to Production` job uses this environment and cannot proceed
until an authorized reviewer approves it. A reviewer generally cannot
approve their own deployment.

### 7.3 Allow the VPS to pull images

The build workflow publishes to `ghcr.io/brianoyaro/sec-oyaro-api` and
`ghcr.io/brianoyaro/sec-oyaro-ui`. The VPS must be able to pull these
packages. Either make both packages public in their GHCR package settings,
or authenticate the deployment account once on the VPS with a GitHub token
that has only `read:packages` access:

```bash
read -rsp "GHCR read token: " GHCR_READ_TOKEN
printf '\n'
printf '%s' "$GHCR_READ_TOKEN" |
  docker login ghcr.io --username YOUR_GITHUB_USERNAME --password-stdin
unset GHCR_READ_TOKEN
```

Run this as the same Linux account used by `VPS_USER`, so Docker Compose can
reuse that account's registry credentials. Prefer a credential helper if
available. Do not put the token in a repository file or a GitHub Actions
command-line argument.

### 7.4 Verify the first release

After merging a pull request to `main`, follow the **Code Quality**, **Build
and Publish Images**, and **Deploy to Staging** workflow runs. Confirm the
staging URL and `/healthz` before approving the pending **Deploy to
Production** run. A failed quality, image build, image pull, or staging
health check prevents progression to production.

The PostgreSQL baseline is recorded in `schema_migrations` and is applied
only to an empty, unversioned database. Deployment stops rather than
overwriting an unversioned PostgreSQL schema. Ordered SQL files in
`migrations/` are then applied once each in their own transaction and
recorded in `schema_migrations`; the deploy copies this directory before
running migrations. ClickHouse applies its idempotent
`CREATE ... IF NOT EXISTS` schema before each release. Back up existing
data and reconcile databases with unversioned application tables before
deployment.

### Troubleshoot signup and browser CORS errors

The local Vite origin `http://localhost:5173` is allowed by the API. A browser
message saying that `Access-Control-Allow-Origin` is missing does not always
mean the origin list is wrong: an unhandled API exception can produce a 500
response outside the CORS middleware. Check the API response and logs as well
as the browser console.

1. Confirm the API and database are running, then check API health:

   ```bash
   docker compose ps api postgres
   curl -i http://localhost:8000/healthz
   ```

2. Check the CORS preflight. The response should be `200` and include
   `Access-Control-Allow-Origin: http://localhost:5173`:

   ```bash
   curl -i -X OPTIONS http://localhost:8000/api/auth/signup \
     -H 'Origin: http://localhost:5173' \
     -H 'Access-Control-Request-Method: POST' \
     -H 'Access-Control-Request-Headers: content-type'
   ```

   If the UI is using another host, scheme, or port (for example
   `http://127.0.0.1:5173`), it is a different origin. Add the exact origin to
   the comma-separated `UI_ORIGIN` setting and recreate the API service.

3. Confirm an actual API response includes the CORS header without creating an
   account. This example uses a blocked disposable domain and should return
   `422`:

   ```bash
   curl -i -X POST http://localhost:8000/api/auth/signup \
     -H 'Origin: http://localhost:5173' \
     -H 'Content-Type: application/json' \
     --data '{"tenant_name":"CORS check","email":"cors-check@mailinator.com","password":"Example-only-password-123"}'
   ```

   In browser DevTools **Network**, inspect both the `OPTIONS` and `POST`
   requests. If preflight succeeds but `POST` returns `500`, use its request
   time to find the traceback below; the browser can mask that server error as
   a CORS failure.

4. Inspect the API and PostgreSQL logs for database, migration, or SMTP errors:

   ```bash
   docker compose logs --tail=100 api postgres
   ```

   For a local database, confirm the signup migration is recorded:

   ```bash
   docker compose exec -T postgres psql -U platform -d platform \
     -c 'SELECT version, applied_at FROM schema_migrations ORDER BY version;'
   ```

   If it is missing, run `make migrate`. Make sure local SMTP settings in
   `.env` include a reachable `SMTP_HOST`, a valid `SMTP_FROM_EMAIL`, and the
   correct `PUBLIC_APP_URL`; set both `SMTP_USERNAME` and `SMTP_PASSWORD` when
   authentication is required. After changing API code or Compose settings,
   rebuild and recreate the local API/UI containers with
   `docker compose up -d --build api ui`.

   If VS Code reports unresolved FastAPI imports while the API tests pass,
   select the project environment with **Python: Select Interpreter**:
   `api/.venv/bin/python` (on Windows, `api\.venv\Scripts\python.exe`).

## 8. Rollback runbook

The VPS keeps the last successful image tag separately for staging and
production. To roll back directly on the VPS, use one command:

```bash
/opt/sec-oyaro/rollback.sh staging
# Or, for production:
/opt/sec-oyaro/rollback.sh production
```

The script pulls and deploys the previous successful SHA-tagged images,
waits for the UI/API health check, and updates the saved image history only
when deployment succeeds. It refuses to run if no previous successful
deployment is recorded. Production rollback should follow your incident
approval policy.

Alternatively, run **Actions → Roll Back Deployment → Run workflow**, select
`staging` or `production`, and start the workflow. The production environment
approval rule applies to this workflow too.

After rollback, check the selected environment's workflow/deploy logs and
public health endpoint. Investigate the failed release before approving a
new production deployment.
