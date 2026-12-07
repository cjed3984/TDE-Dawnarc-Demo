#!/usr/bin/env bash
# Llama a la API de integración como lo haría Hermes (plan B del guion, sin WhatsApp).
# Uso: scripts/simular_hermes.sh claro | dudoso | estado PED-0009 | pedidos | catalogo
set -euo pipefail

cd "$(dirname "$0")/.."
URL="${DAWNARC_API_URL:-http://127.0.0.1:8000/api/integration}"
KEY="${DAWNARC_INTEGRATION_KEY:-}"
if [[ -z "$KEY" && -f .env ]]; then
  KEY="$(grep -E '^DAWNARC_INTEGRATION_KEY=' .env | tail -1 | cut -d= -f2- | tr -d "\"'")"
fi
[[ -n "$KEY" ]] || { echo "Falta DAWNARC_INTEGRATION_KEY (en el entorno o en .env)" >&2; exit 1; }
PHONE="${PHONE:-34600000001}"  # Bar La Esquina

call() {  # método, ruta, [cuerpo JSON]
  local args=(-sS -X "$1" -H "X-API-Key: $KEY" -H "Content-Type: application/json" -w '\n%{http_code}\n')
  [[ $# -ge 3 ]] && args+=(--data-binary "$3")
  local out code
  out="$(curl "${args[@]}" "$URL$2")"
  code="${out##*$'\n'}"
  echo "${out%$'\n'*}" | python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin), ensure_ascii=False, indent=2))' 2>/dev/null || echo "${out%$'\n'*}"
  echo "HTTP $code"
}

order() {  # texto, líneas JSON
  local body
  body="$(python3 -c 'import json,sys,time; print(json.dumps({
    "external_id": f"sim-{time.time_ns()}", "customer_phone": sys.argv[1],
    "customer_name": "Bar La Esquina", "raw_text": sys.argv[2], "needs_review": False,
    "lines": json.loads(sys.argv[3])}, ensure_ascii=False))' "$PHONE" "$1" "$2")"
  call POST /orders "$body"
}

case "${1:-}" in
  claro)
    order "Hola, soy del Bar La Esquina. Mándame 3 packs de agua grande y 2 cajas de cerveza rubia." \
      '[{"product_code":"PRD-0001","product_text":"packs de agua grande","quantity":3,"confidence":0.95},
        {"product_code":"PRD-0014","product_text":"cajas de cerveza rubia","quantity":2,"confidence":0.95}]' ;;
  dudoso)
    order "Y apúntame también 4 de birra de la buena." \
      '[{"product_code":null,"product_text":"birra de la buena","quantity":4,"confidence":null}]' ;;
  estado)
    [[ -n "${2:-}" ]] || { echo "Uso: $0 estado PED-0009" >&2; exit 1; }
    call GET "/orders/$2?phone=$PHONE" ;;
  pedidos)
    call GET "/orders?phone=$PHONE&limit=3" ;;
  catalogo)
    call GET /catalog ;;
  *)
    echo "Uso: $0 claro | dudoso | estado PED-xxxx | pedidos | catalogo" >&2; exit 1 ;;
esac
