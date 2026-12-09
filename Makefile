COMPOSE = docker compose -f deploy/docker-compose.yml --env-file .env

.PHONY: lint fmt test up down clean logs test-integration

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy src tests

fmt:
	uv run ruff format .
	uv run ruff check --fix .

test:
	uv run pytest

# Servisleri ayağa kaldırır ve hepsi sağlıklı olana kadar bekler.
up:
	$(COMPOSE) up -d --build --wait

# Servisleri durdurur; veriler (volume'lar) korunur.
down:
	$(COMPOSE) down

# Servisleri durdurur ve TÜM verileri siler (MLflow geçmişi, artefaktlar).
clean:
	$(COMPOSE) down -v

logs:
	$(COMPOSE) logs -f

# .env'deki değişkenleri yükleyip yalnızca entegrasyon testlerini koşar.
test-integration:
	set -a && . ./.env && set +a && uv run pytest -m integration -v
