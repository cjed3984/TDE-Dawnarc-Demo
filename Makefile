# DawnArc · demo. Rutas relativas a propósito: la carpeta del proyecto tiene espacios.
PY ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
export PYTHONPATH := src

.PHONY: install run test lint seed reset-demo

install:
	python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'

run:
	$(PY) -m uvicorn dawnarc.main:app --reload --port 8000

test:
	$(PY) -m pytest

lint:
	$(PY) -m ruff check src tests
	$(PY) -m ruff format --check src tests
	$(PY) -m mypy --strict src/dawnarc/routing src/dawnarc/warehouse/geometry.py

seed:
	$(PY) -m dawnarc.seed

# Con docker compose en marcha reinicia los datos dentro del contenedor; si no, en local.
reset-demo:
	@if docker compose ps -q dawnarc 2>/dev/null | grep -q .; then \
		docker compose exec dawnarc python -m dawnarc.seed --reset; \
	else \
		$(PY) -m dawnarc.seed --reset; \
	fi
