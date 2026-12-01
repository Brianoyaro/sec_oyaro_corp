Platform Monorepo

Local development environment for the Platform API and UI.

Technology stack
API: Python 3.12, FastAPI
UI: React, TypeScript, Vite
Relational database: PostgreSQL 16
Analytics database: ClickHouse 24.8
Cache: Redis 7
Orchestration: Docker Compose
Prerequisites
Docker Engine
Docker Compose v2
Make
Getting started

1. Clone the repository
   bash
   git clone <your-repository-url>
   cd platform

2. Configure environment variables
   bash
   cp .env.example .env

3. Start the development stack
   bash
   make up

This builds and starts all five services, waiting for their healthchecks.

4. Seed demo data
   bash
   make seed

Creates a demo tenant (demo-tenant-001) and five sample events.

5. Open the application
   Service URL
   React UI http://localhost:5173
   FastAPI http://localhost:8000
   API documentation http://localhost:8000/docs
   PostgreSQL localhost:5432
   ClickHouse HTTP http://localhost:8123
   Redis localhost:6379
6. Check service health
   bash
   docker compose ps
   curl http://localhost:8000/healthz

7. Explore and develop
   bash
   make logs
   make ps

Edit files under apps/api or apps/ui and rebuild when necessary.

Available commands
Command Description
make up Build and start all services
make down Stop services
make restart Restart services
make logs Follow service logs
make ps Show service status
make seed Seed demo tenant and events
make build Build Docker images
make reset Delete volumes and recreate stack

Warning: make reset deletes all persisted development data.

Architecture
text
Browser
|
v
React UI :5173
|
v
FastAPI :8000
/ | \
 v v v
PostgreSQL ClickHouse Redis
:5432 :8123 :6379

API endpoints
GET / — API information
GET /healthz — Dependency health
GET /api/events — Recent sample events

Your daily development workflow
Once configured, your routine becomes:

Write code

Work in api, ui, billing, detect, or other modules.

Format

bash
make format
Run quality checks

bash
make check
Stage and commit

bash
git add .
git commit -m "feat: implement event detection"
Pre-commit runs automatically.

Push

bash
git push
GitHub Actions runs the same quality checks.
