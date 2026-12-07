# Contrato de integración con Hermes

Hermes es el agente de WhatsApp que ya funciona en el VPS. Recibe los mensajes de los clientes, entiende qué piden y **llama a esta API** para registrar pedidos y consultar su estado. Este documento es el contrato: el módulo de pedidos lo implementa y Blas configura Hermes para usarlo (`integracion_hermes/SKILL.md`).

## 1. Conexión

| | |
|---|---|
| URL base | `http://127.0.0.1:8000/api/integration` (Hermes corre en el mismo VPS) |
| Autenticación | Cabecera `X-API-Key: <DAWNARC_INTEGRATION_KEY>` en todas las llamadas |
| Formato | JSON UTF-8 |
| Errores | `{"detail": "mensaje en español", "code": "CODIGO"}` |

Códigos: `200` lectura o pedido repetido, `201` pedido creado, `401` clave ausente o incorrecta, `404` no existe, `422` datos inválidos.

## 2. `GET /catalog`

Catálogo para que Hermes pueda traducir lo que escribe el cliente a productos concretos.

```json
[
  {"code": "PRD-0001", "name": "Agua mineral 1,5 L (pack de 6)", "unit": "pack",
   "aliases": ["agua", "agua grande", "botellas de agua"], "available": true},
  {"code": "PRD-0014", "name": "Cerveza rubia 33 cl (caja de 24)", "unit": "caja",
   "aliases": ["cerveza", "cerveza rubia", "tercios"], "available": true}
]
```

`available` es `true` si hay stock mayor que 0. No se exponen cantidades exactas.

## 3. `POST /orders`

Registra un pedido. **Idempotente por `external_id`**: si Hermes reintenta con el mismo `external_id`, se devuelve el pedido ya creado con `200` y no se duplica.

**Petición**

```json
{
  "external_id": "wamid.HBgLMzQ2MDAwMDAwMDE",
  "customer_phone": "34600000001",
  "customer_name": "Bar La Esquina",
  "raw_text": "Hola, soy del Bar La Esquina, mándame 3 cajas de agua y 2 de cerveza rubia",
  "needs_review": false,
  "lines": [
    {"product_code": "PRD-0001", "product_text": "cajas de agua", "quantity": 3, "confidence": 0.95},
    {"product_code": null, "product_text": "cerveza rubia", "quantity": 2, "confidence": null}
  ]
}
```

| Campo | Regla |
|---|---|
| `external_id` | Obligatorio, ≤ 128 caracteres. El id del mensaje de WhatsApp sirve. |
| `customer_phone` | Obligatorio, solo dígitos, 8–15. Se busca el cliente por teléfono; si no existe se crea con `customer_name` (o «Cliente nuevo») y el pedido va a revisión. |
| `raw_text` | Obligatorio, ≤ 2000 caracteres. Se guarda tal cual para que la persona que revisa vea el mensaje original. |
| `needs_review` | Opcional (`false`). Hermes lo pone a `true` si duda de algo. |
| `lines` | 1–50 líneas. `quantity` entero 1–999. `product_text` obligatorio, ≤ 200 caracteres. `product_code` opcional: si falta, el servidor intenta reconocer `product_text` (sección 5). `confidence` opcional, 0–1; si Hermes envía un `product_code` válido sin `confidence`, se toma 1.0. |

**Respuesta `201`**

```json
{
  "reference": "PED-0042",
  "status": "CONFIRMADO",
  "status_label": "Confirmado",
  "needs_review": false,
  "review_reasons": [],
  "lines": [
    {"product_text": "cajas de agua", "product_code": "PRD-0001",
     "product_name": "Agua mineral 1,5 L (pack de 6)", "quantity": 3, "matched": true, "available": true},
    {"product_text": "cerveza rubia", "product_code": "PRD-0014",
     "product_name": "Cerveza rubia 33 cl (caja de 24)", "quantity": 2, "matched": true, "available": true}
  ],
  "message_for_customer": "¡Hecho! Tu pedido PED-0042 está confirmado: 3 × Agua mineral 1,5 L (pack de 6) y 2 × Cerveza rubia 33 cl (caja de 24). Te avisamos cuando salga."
}
```

Si queda en revisión, `status` es `PENDIENTE_REVISION`, `review_reasons` explica por qué y `message_for_customer` es del estilo: «Recibido, tu pedido PED-0043 lo revisa ahora una persona del equipo porque no tengo claro "birra de la buena". En breve te confirmamos.» Hermes puede reenviar ese texto tal cual o reformularlo.

## 4. `GET /orders/{reference}?phone=34600000001`

Estado de un pedido. El parámetro `phone` es obligatorio y debe coincidir con el cliente del pedido (si no, `404`, para no revelar pedidos ajenos).

```json
{
  "reference": "PED-0042",
  "status": "EN_PREPARACION",
  "status_label": "Preparándose en el almacén",
  "updated_at": "2026-12-09T10:31:00Z",
  "lines": [{"product_name": "Agua mineral 1,5 L (pack de 6)", "quantity": 3}],
  "message_for_customer": "Tu pedido PED-0042 se está preparando ahora mismo en el almacén."
}
```

## 4.1 `GET /orders?phone=34600000001&limit=3` (obligatorio)

Para «¿cómo va mi pedido?» sin número (paso 6 del guion): devuelve una lista con los últimos pedidos de ese cliente, del más reciente al más antiguo, con el mismo formato que §4. `phone` obligatorio; `limit` 1–10, por defecto 3. Teléfono sin pedidos → `[]` (no `404`).

## 5. Reconocimiento de productos en el servidor (`orders/matching.py`)

Solo biblioteca estándar. Para cada línea sin `product_code`:

1. Normalizar el texto: minúsculas, sin tildes, sin palabras vacías de cantidad («caja», «cajas», «de», «unidades», «pack»…).
2. Coincidencia exacta con un alias o con el nombre normalizado → `confidence = 1.0`.
3. Si no, `difflib.get_close_matches` contra nombres y alias con `cutoff = 0.75`; `confidence` = ratio de `SequenceMatcher`.
4. Si nada supera el corte → `product_id = null`, la línea queda sin reconocer y el pedido va a revisión.

Si Hermes envía `product_code` pero no existe, se trata como no reconocido (no `422`), para que el pedido no se pierda.

## 6. Pruebas obligatorias

- Sin clave o con clave errónea → `401`.
- Mismo `external_id` dos veces → un solo pedido, segunda respuesta `200`.
- Pedido claro con cliente conocido y stock → `CONFIRMADO` automáticamente.
- Producto no reconocido, stock insuficiente, cliente nuevo o `needs_review: true` → `PENDIENTE_REVISION` con su motivo.
- `GET /orders/{ref}` con teléfono distinto → `404`.
- Mensaje de más de 2000 caracteres o cantidad 0 → `422`.
