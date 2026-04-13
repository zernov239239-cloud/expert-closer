.PHONY: help build up down logs shell migrate init-db import-niches setup-sheets warmup

help:
	@echo "Expert Closer - Makefile commands"
	@echo ""
	@echo "  make build         - Build Docker images"
	@echo "  make up            - Start all services"
	@echo "  make down          - Stop all services"
	@echo "  make logs          - View logs"
	@echo "  make shell         - Open shell in backend container"
	@echo "  make migrate       - Run database migrations"
	@echo "  make init-db       - Initialize database with schema"
	@echo "  make import-niches - Import niches from JSON"
	@echo "  make setup-sheets  - Setup Google Sheets"
	@echo "  make warmup        - Warmup Instagram accounts"
	@echo "  make clean         - Remove all containers and volumes"

build:
	docker-compose build

up:
	docker-compose up -d
	@echo "✅ System started!"
	@echo "📊 API: http://localhost:8000"
	@echo "📊 Docs: http://localhost:8000/docs"

down:
	docker-compose down

logs:
	docker-compose logs -f

shell:
	docker-compose exec backend bash

migrate:
	docker-compose exec backend alembic upgrade head

init-db:
	docker-compose exec -T postgres psql -U expert_closer -d expert_closer < scripts/init_db.sql

import-niches:
	docker-compose exec backend python scripts/import_niches.py /app/data/niches.json

setup-sheets:
	@echo "Enter path to Google credentials JSON:"
	@read CREDS; \
	docker-compose exec backend python scripts/setup_sheets.py $$CREDS

warmup:
	docker-compose exec backend python scripts/warmup_accounts.py

clean:
	docker-compose down -v
	rm -rf postgres_data redis_data

restart: down up

status:
	docker-compose ps

test:
	docker-compose exec backend pytest

celery-logs:
	docker-compose logs -f celery_worker

beat-logs:
	docker-compose logs -f celery_beat