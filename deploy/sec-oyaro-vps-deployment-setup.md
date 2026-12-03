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
├── schema_postgres.sql
├── schema_clickhouse.sql
├── staging/
│   ├── .env
│   └── state/
└── production/
    ├── .env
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
├── schema_postgres.sql
└── schema_clickhouse.sql
```

From the repository root, transfer the files with `scp`:

```bash
scp deploy/docker-compose.production.yml deploy/deploy.sh deploy/migrate.sh \
  deploy/rollback.sh docs/schema_postgres.sql docs/schema_clickhouse.sql \
  YOUR_SSH_USER@YOUR_VPS_HOST:/tmp/
```

Then, on the VPS, move them into place:

```bash
sudo mv /tmp/docker-compose.production.yml /tmp/deploy.sh /tmp/migrate.sh \
  /tmp/rollback.sh /tmp/schema_postgres.sql /tmp/schema_clickhouse.sql \
  /opt/sec-oyaro/
sudo chown "$USER":"$USER" /opt/sec-oyaro/docker-compose.production.yml \
  /opt/sec-oyaro/deploy.sh /opt/sec-oyaro/migrate.sh \
  /opt/sec-oyaro/rollback.sh /opt/sec-oyaro/schema_postgres.sql \
  /opt/sec-oyaro/schema_clickhouse.sql
sudo chmod 700 /opt/sec-oyaro/deploy.sh /opt/sec-oyaro/migrate.sh \
  /opt/sec-oyaro/rollback.sh
```

Replace `YOUR_SSH_USER` and `YOUR_VPS_HOST` with the appropriate SSH
username and VPS hostname or IP address.

## 4. Create environment files

Each environment must have its own `.env` file. This keeps staging and
production settings separate and allows each environment to use
different credentials and application configuration.

### 4.1 Staging environment

Create the staging environment file:

```bash
nano /opt/sec-oyaro/staging/.env
```

Add:

```dotenv
IMAGE_TAG=initial
UI_PORT=8081

POSTGRES_PASSWORD=REPLACE_WITH_STAGING_POSTGRES_PASSWORD
CLICKHOUSE_PASSWORD=REPLACE_WITH_STAGING_CLICKHOUSE_PASSWORD
```

### 4.2 Production environment

Create the production environment file:

```bash
nano /opt/sec-oyaro/production/.env
```

Add:

```dotenv
IMAGE_TAG=initial
UI_PORT=8082

POSTGRES_PASSWORD=REPLACE_WITH_PRODUCTION_POSTGRES_PASSWORD
CLICKHOUSE_PASSWORD=REPLACE_WITH_PRODUCTION_CLICKHOUSE_PASSWORD
```

### 4.3 Generate strong, unique passwords

Generate a password with:

```bash
openssl rand -hex 32
```

Run the command separately for each password. Use four different values:

1.  Staging PostgreSQL password
2.  Staging ClickHouse password
3.  Production PostgreSQL password
4.  Production ClickHouse password

Do not reuse staging credentials in production. Store the generated
credentials in an approved password manager and do not commit `.env`
files to Git.

### 4.4 Restrict environment-file permissions

Set the files so that only the owner can read and modify them:

```bash
chmod 600 /opt/sec-oyaro/staging/.env
chmod 600 /opt/sec-oyaro/production/.env
```

Confirm their permissions:

```bash
ls -l /opt/sec-oyaro/staging/.env \
      /opt/sec-oyaro/production/.env
```

The expected permission mode is `-rw-------` for each file.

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
- [ ] Created both environment files.
- [ ] Generated four unique database passwords.
- [ ] Set both `.env` files to permission mode `600`.
- [ ] Confirmed the Compose file's port mappings and
      environment-variable names match these files.
- [ ] Built and published the required images.
- [ ] Replaced the placeholder image tag with a published tag.

**Do not start the Compose projects until the image and configuration
checks are complete.**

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
overwriting an unversioned PostgreSQL schema. ClickHouse applies its
idempotent `CREATE ... IF NOT EXISTS` schema before each release. Back up
existing data and create an explicit migration when a database already has
unversioned application tables.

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
