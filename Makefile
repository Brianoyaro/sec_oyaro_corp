
.PHONY: up down restart logs ps seed migrate reset build lint format format-check typecheck check pre-commit python-code-security

up:
	docker compose up -d --wait postgres clickhouse redis
	./deploy/migrate.sh local
	docker compose up --build -d

down:
	docker compose down

restart:
	docker compose restart

logs:
	docker compose logs -f

ps:
	docker compose ps

seed:
	docker compose exec api python -m scripts.seed

migrate:
	docker compose up -d --wait postgres clickhouse redis
	./deploy/migrate.sh local

build:
	docker compose build

reset:
	docker compose down -v
	$(MAKE) up


lint:
	cd api && uv run ruff check .
	cd ui && npm run lint

format:
	cd api && uv run ruff check --fix .
	cd api && uv run ruff format .
	cd ui && npx prettier --write "src/**/*.{ts,tsx,css,json}"

format-check:
	cd api && uv run ruff format --check .
	cd ui && npm run format:check

typecheck:
	cd api && uv run mypy .
	cd ui && npm run typecheck

pre-commit:
	pre-commit run --all-files

python-code-security:
	cd api && uv run bandit -r .

check: lint typecheck format-check
