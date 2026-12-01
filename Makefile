
.PHONY: up down restart logs ps seed reset build

up:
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
	docker compose exec api python scripts/seed.py

build:
	docker compose build

reset:
	docker compose down -v
	docker compose up --build -d
