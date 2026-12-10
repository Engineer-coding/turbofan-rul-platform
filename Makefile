COMPOSE = docker compose -f deploy/docker-compose.yml --env-file .env

.PHONY: lint fmt test up down clean logs test-integration data figures kernel

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy src tests

fmt:
	uv run ruff format .
	uv run ruff check --fix .

test:
	uv run pytest

# NASA C-MAPSS verisini data/raw/cmapss/ altına indirir (varsa dokunmaz).
data:
	uv run python -m rul.data.download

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

# .env'yi uv (dotenv biçimi, Compose ile aynı) yükler; kabukta çalıştırılmaz.
test-integration:
	uv run --env-file .env pytest -m integration -v

# Veri kartı grafiklerini configs/preprocessing.toml kararlarıyla docs/figures/ altına üretir.
figures:
	uv run python -m rul.eda.figures

# Proje ortamını (.venv) Jupyter/VS Code için "Python 3.12 (rul)" kernel'i olarak kaydeder.
kernel:
	uv run python -m ipykernel install --user --name rul --display-name "Python 3.12 (rul)"
