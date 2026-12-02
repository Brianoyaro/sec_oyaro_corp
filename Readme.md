# Platform Monorepo

A local development environment for the Platform API and UI, orchestrated using Docker Compose. The monorepo provides a unified workspace for developing, running, and testing the platform's services.

## Technology Stack

| Component               | Technology              | Version     |
| ----------------------- | ----------------------- | ----------- |
| API                     | Python, FastAPI         | Python 3.12 |
| UI                      | React, TypeScript, Vite | —           |
| Relational Database     | PostgreSQL              | 16          |
| Analytics Database      | ClickHouse              | 24.8        |
| Cache                   | Redis                   | 7           |
| Container Orchestration | Docker Compose          | v2          |

## Prerequisites

Ensure the following tools are installed before setting up the project:

- Docker Engine
- Docker Compose v2
- Make
- Git

## Getting Started

### 1. Clone the Repository

```bash
git clone <your-repository-url>
cd platform
```

### 2. Configure Environment Variables

Create your local environment configuration from the provided example:

```bash
cp .env.example .env
```

Update `.env` with the appropriate configuration if necessary.

**Important:** Never commit your `.env` file or expose credentials and secrets in version control.

### 3. Start the Development Stack

Build and start all five services:

```bash
make up
```

Docker Compose builds the required images, starts the containers, and waits for the configured health checks.

### 4. Seed Demo Data

Populate the development environment with sample data:

```bash
make seed
```

This creates:

- Demo tenant: `demo-tenant-001`
- Five sample events

### 5. Access the Services

Once the stack is running, the services are accessible at the following addresses:

| Service                     | URL / Address              |
| --------------------------- | -------------------------- |
| React UI                    | http://localhost:5173      |
| FastAPI                     | http://localhost:8000      |
| API Documentation (Swagger) | http://localhost:8000/docs |
| PostgreSQL                  | `localhost:5432`           |
| ClickHouse HTTP             | http://localhost:8123      |
| Redis                       | `localhost:6379`           |

### 6. Verify Service Health

Check the status of all containers:

```bash
docker compose ps
```

Check the API health endpoint:

```bash
curl http://localhost:8000/healthz
```

### 7. Explore and Develop

Follow service logs:

```bash
make logs
```

Check the status of running services:

```bash
make ps
```

The main application code is organized under `apps/`. Make changes within the relevant application or module and rebuild or restart services when required.

## Available Commands

The project provides a Makefile to simplify common development operations.

| Command        | Description                                     |
| -------------- | ----------------------------------------------- |
| `make up`      | Build and start all services                    |
| `make down`    | Stop all services                               |
| `make restart` | Restart services                                |
| `make logs`    | Follow service logs                             |
| `make ps`      | Display service status                          |
| `make seed`    | Seed the demo tenant and sample events          |
| `make build`   | Build Docker images                             |
| `make reset`   | Delete persisted volumes and recreate the stack |
| `make format`  | Format project code                             |
| `make check`   | Run project quality checks                      |

**Warning:** `make reset` deletes persisted development data, including database volumes. Use it with caution.

## Architecture

The platform uses a service-oriented architecture with React as the frontend, FastAPI as the backend, and dedicated infrastructure services for transactional data, analytics, and caching.

```text
                    Browser
                       |
                       v
                React UI :5173
                       |
                       v
                FastAPI :8000
                       |
          +------------+------------+
          |            |            |
          v            v            v
     PostgreSQL    ClickHouse     Redis
       :5432         :8123        :6379
          |            |            |
          v            v            v
    Transactional   Analytics     Caching
       Data           Data
```

### Service Responsibilities

- **React UI:** Provides the frontend application and user interface.
- **FastAPI:** Exposes REST API endpoints and handles backend application logic.
- **PostgreSQL:** Stores relational application data, including tenant and transactional information.
- **ClickHouse:** Handles analytical queries and event-oriented workloads.
- **Redis:** Provides caching and fast in-memory data access.
- **Docker Compose:** Manages local service orchestration, networking, and dependencies.

## API Endpoints

The following endpoints are available in the development environment:

| Method | Endpoint      | Description                      |
| ------ | ------------- | -------------------------------- |
| GET    | `/`           | Returns API information          |
| GET    | `/healthz`    | Checks API and dependency health |
| GET    | `/api/events` | Retrieves recent sample events   |

For interactive API exploration, visit:

http://localhost:8000/docs

## Daily Development Workflow

Once the development environment is configured, follow this workflow when contributing to the project.

### 1. Write Code

Work within the relevant application or module:

```text
apps/
├── api/
├── ui/
├── billing/
├── detect/
└── ...
```

### 2. Format Code

Run the project's formatting tools:

```bash
make format
```

### 3. Run Quality Checks

Execute the configured linting, testing, and other quality checks:

```bash
make check
```

### 4. Stage and Commit Changes

```bash
git add .
git commit -m "feat: implement event detection"
```

Pre-commit hooks run automatically during the commit process.

### 5. Push Changes

```bash
git push
```

GitHub Actions automatically runs the configured quality checks against pushed changes.

## Development Notes

- Keep application-specific configuration in the appropriate application directory.
- Use environment variables for configuration and secrets.
- Avoid committing generated files, local environment files, or sensitive credentials.
- Ensure new services include appropriate Docker health checks where applicable.
- Run `make check` before pushing changes.
- Use `make reset` only when you intentionally want to recreate the development environment and discard persisted data.
