#!/usr/bin/env bash
# Arranca la demo de DawnArc en local: crea el entorno la primera vez, carga los datos ficticios y abre el servidor.
# Uso: scripts/demo_local.sh [--reset]   (--reset vuelve a cargar los datos de demostración desde cero)
# Requisitos: Python 3.11 o superior. Sin .env el panel queda abierto (sin contraseña) y el bot no se conecta.
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ ! -x .venv/bin/python ]]; then
  echo "Creando el entorno de Python (solo la primera vez)…"
  python3 -m venv .venv
  .venv/bin/pip install -q -e .
fi

export PYTHONPATH=src
mkdir -p data
if [[ "${1:-}" == "--reset" || ! -f data/dawnarc.db ]]; then
  .venv/bin/python -m dawnarc.seed --reset
fi

PORT="${PORT:-8000}"
echo
echo "DawnArc en marcha:  http://127.0.0.1:$PORT/       (web pública)"
echo "                    http://127.0.0.1:$PORT/demo   (demo guiada)"
echo "                    http://127.0.0.1:$PORT/panel/ (demo interactiva)"
echo "Pulsa Ctrl+C para pararlo."
exec .venv/bin/python -m uvicorn dawnarc.main:app --host 127.0.0.1 --port "$PORT"
