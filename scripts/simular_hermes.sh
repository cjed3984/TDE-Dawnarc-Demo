#!/usr/bin/env bash
# Llama a la API de integración como lo haría Hermes (plan B del guion, sin WhatsApp).
# Uso: scripts/simular_hermes.sh claro | dudoso | estado PED-0009 | pedidos | catalogo
#      scripts/simular_hermes.sh telegram [claro|dudoso|estado REF|me]   (sin nada: todo el recorrido)
set -euo pipefail

cd "$(dirname "$0")/.."
URL="${DAWNARC_API_URL:-http://127.0.0.1:8000/api/integration}"
KEY="${DAWNARC_INTEGRATION_KEY:-}"
if [[ -z "$KEY" && -f .env ]]; then
  KEY="$(grep -E '^DAWNARC_INTEGRATION_KEY=' .env | tail -1 | cut -d= -f2- | tr -d "\"'")"
fi
[[ -n "$KEY" ]] || { echo "Falta DAWNARC_INTEGRATION_KEY (en el entorno o en .env)" >&2; exit 1; }
PHONE="${PHONE:-34600000001}"  # Bar La Esquina

TG_ID="${TG_ID:-9990000002}"  # cuenta de Telegram de prueba (ficticia)
EXTRA=()  # cabeceras añadidas (Telegram)

call() {  # método, ruta, [cuerpo JSON]
  local args=(-sS -X "$1" -H "X-API-Key: $KEY" -H "Content-Type: application/json" -w '\n%{http_code}\n' "${EXTRA[@]}")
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

CLARO_TEXT="Hola, soy del Bar La Esquina. Mándame 3 packs de agua grande y 2 cajas de cerveza rubia."
CLARO_LINES='[{"product_code":"PRD-0001","product_text":"packs de agua grande","quantity":3,"confidence":0.95},
  {"product_code":"PRD-0014","product_text":"cajas de cerveza rubia","quantity":2,"confidence":0.95}]'
DUDOSO_TEXT="Y apúntame también 4 de birra de la buena."
DUDOSO_LINES='[{"product_code":null,"product_text":"birra de la buena","quantity":4,"confidence":null}]'

tg_order() {  # texto, líneas JSON
  call POST /telegram/orders "$(python3 -c 'import json,sys; print(json.dumps(
    {"raw_text": sys.argv[1], "lines": json.loads(sys.argv[2])}, ensure_ascii=False))' "$1" "$2")"
}

tg_status() {  # estado de la cuenta: SIN_ALTA, PENDIENTE, RECHAZADA o VERIFICADO
  curl -sS -H "X-API-Key: $KEY" "${EXTRA[@]}" "$URL/telegram/me" |
    python3 -c 'import json,sys; print(json.load(sys.stdin)["status"])'
}

telegram() {
  EXTRA=(-H "X-Telegram-User-Id: $TG_ID")
  case "${1:-}" in
    claro) tg_order "$CLARO_TEXT" "$CLARO_LINES" ;;
    dudoso) tg_order "$DUDOSO_TEXT" "$DUDOSO_LINES" ;;
    me) call GET /telegram/me ;;
    estado)
      if [[ -n "${2:-}" ]]; then call GET "/telegram/orders/$2"; else call GET "/telegram/orders?limit=3"; fi ;;
    "")
      local status
      status="$(tg_status)"
      if [[ "$status" == SIN_ALTA || "$status" == RECHAZADA ]]; then
        echo "== Envío el formulario de alta =="
        call POST /telegram/registrations '{"business_name":"Bar La Esquina","tax_id":"B00000001",
          "address":"Calle Ficticia 1","city":"Málaga","contact_name":"Lucía Martín",
          "phone":"34600000001","telegram_name":"Lucía (prueba)"}'
        status="$(tg_status)"
      fi
      if [[ "$status" != VERIFICADO ]]; then
        echo
        echo ">> Ahora apruébala en el panel (#/registrations): «Asociar a este cliente» → Bar La Esquina."
        echo ">> Después vuelve a ejecutar: $0 telegram"
        return 0
      fi
      echo "== Quién soy ==" && call GET /telegram/me
      echo "== Pedido ==" && tg_order "$CLARO_TEXT" "$CLARO_LINES"
      echo "== Estado ==" && call GET "/telegram/orders?limit=1" ;;
    *) echo "Uso: $0 telegram [claro|dudoso|estado REF|me]" >&2; exit 1 ;;
  esac
}

case "${1:-}" in
  telegram)
    telegram "${2:-}" "${3:-}" ;;
  claro)
    order "$CLARO_TEXT" "$CLARO_LINES" ;;
  dudoso)
    order "$DUDOSO_TEXT" "$DUDOSO_LINES" ;;
  estado)
    [[ -n "${2:-}" ]] || { echo "Uso: $0 estado PED-0009" >&2; exit 1; }
    call GET "/orders/$2?phone=$PHONE" ;;
  pedidos)
    call GET "/orders?phone=$PHONE&limit=3" ;;
  catalogo)
    call GET /catalog ;;
  *)
    echo "Uso: $0 telegram | claro | dudoso | estado PED-xxxx | pedidos | catalogo" >&2; exit 1 ;;
esac
