# Contrato de integración con Hermes

Hermes es el agente de mensajería que ya funciona en el VPS (en la demo, el bot de Telegram `@dawnarc_orders_bot`, perfil `comercial`; el producto admite WhatsApp y Telegram). Recibe los mensajes de los clientes, entiende qué piden y **llama a esta API** para registrar pedidos y consultar su estado. Este documento es el contrato: el módulo de pedidos lo implementa y Blas configura Hermes para usarlo (`integracion_hermes/SKILL.md`).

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

## 7. Telegram: clientes verificados (D-24)

En Telegram, **nadie puede pedir en nombre de otro**. La primera vez, el cliente rellena un formulario de alta; una persona del equipo lo revisa en el panel (`#/registrations`) y, al aprobarlo, esa cuenta de Telegram queda asociada a un cliente. Solo entonces puede pedir y consultar sus pedidos.

**Identidad.** Todas las rutas de esta sección exigen, además de `X-API-Key`, la cabecera `X-Telegram-User-Id` (solo dígitos, 1–20). La pone **el *plugin* de Hermes** (`integracion_hermes/plugin/`) a partir de la sesión de Telegram (`HERMES_SESSION_ACTOR_ID`); el modelo no la ve ni puede cambiarla, porque no es un parámetro de ninguna herramienta. Sin cabecera válida → `422`. El *plugin* nunca usa las rutas por teléfono de §3–§4.

Errores propios: `403 CLIENTE_NO_VERIFICADO` (sin alta aprobada), `409 ALTA_PENDIENTE`, `409 YA_VERIFICADO`. Cada `detail` está escrito para poder enseñárselo al cliente tal cual.

### 7.1 `GET /telegram/me`

Quién es esta cuenta para DawnArc. Lo primero que consulta el bot en cada conversación.

```json
{
  "status": "VERIFICADO",
  "customer": {"name": "Bar La Esquina", "city": "Málaga"},
  "rejection_reason": null,
  "profile": {
    "usual_products": [
      {"code": "PRD-0001", "name": "Agua mineral 1,5 L (pack de 6)", "usual_quantity": 3, "times_ordered": 4}
    ],
    "last_order": { "...": "mismo formato que §4" },
    "order_every_days": 7.0,
    "next_order_expected": "2026-12-15",
    "order_due": false
  },
  "message_for_customer": "¡Hola de nuevo, Bar La Esquina! ¿Te preparo lo de siempre?"
}
```

- `status`: `SIN_ALTA` (nunca la pidió), `PENDIENTE` (la está revisando el equipo), `RECHAZADA` (la última se rechazó: `rejection_reason` dice por qué y puede volver a pedirla) o `VERIFICADO`. Si la cuenta tiene un alta aprobada, manda esa.
- `customer` y `profile` solo con `VERIFICADO` (si no, `null`).
- `profile` (heurística, `orders/profile.py`, solo con pedidos no cancelados):
  - `usual_products`: hasta 5, ordenados por `times_ordered` (pedidos en los que aparece) y luego por unidades totales; `usual_quantity` es la cantidad que más repite (empate: la del pedido más reciente).
  - `last_order`: el último pedido (formato §4) o `null`.
  - `order_every_days`: mediana de días entre pedidos, con 1 decimal; `null` con menos de 3 pedidos. `next_order_expected` = fecha del último + esa mediana (`null` si no hay mediana); `order_due` = hoy ≥ esa fecha.
- `message_for_customer`: saludo adecuado al estado (pedir el formulario, «lo está revisando el equipo», motivo del rechazo o saludo con sugerencia).

### 7.2 `POST /telegram/registrations`

Envía el formulario de alta. `201` con la misma respuesta que §7.1 (`status: PENDIENTE`).

```json
{
  "business_name": "Bar La Esquina", "tax_id": "B00000001",
  "address": "Calle Ficticia 1", "city": "Málaga",
  "contact_name": "Lucía Martín", "phone": "34600000001",
  "telegram_name": "Lucía"
}
```

| Campo | Regla |
|---|---|
| `business_name`, `contact_name` | Obligatorios, 2–120 caracteres (se recortan espacios). |
| `tax_id` | CIF: obligatorio, 9 caracteres, letra + 7 dígitos + dígito o letra (`^[A-Za-z]\d{7}[0-9A-Za-z]$`, se guarda en mayúsculas). No se comprueba el dígito de control. |
| `address` | Obligatoria, 5–200. `city`: obligatoria, 2–80. |
| `phone` | Como en §3 (solo dígitos, 8–15). |
| `telegram_name` | Opcional, ≤ 120. Lo pone el *plugin* con el nombre de la cuenta, para que quien revisa sepa quién escribe. |

Con un alta `PENDIENTE` → `409 ALTA_PENDIENTE`; ya `VERIFICADO` → `409 YA_VERIFICADO`. Tras un rechazo sí se puede volver a enviar (crea otra fila).

### 7.3 `POST /telegram/orders`

Como §3, pero **sin** `customer_phone` ni `customer_name`: el cliente es el asociado a la cuenta. `external_id` es opcional; el servidor lo guarda como `tg:<telegram_user_id>:<external_id>` (idempotente por cuenta) y, si falta, genera uno. El pedido se guarda con `source = TELEGRAM` y sigue las reglas de confirmación automática de CLAUDE.md §8.2 (el cliente está reconocido). Sin alta aprobada → `403 CLIENTE_NO_VERIFICADO`. Respuesta: la de §3.

### 7.4 `GET /telegram/orders?limit=3` y `GET /telegram/orders/{reference}`

Como §4 y §4.1, pero solo con los pedidos del cliente asociado (un pedido de otro cliente → `404`). Sin alta aprobada → `403 CLIENTE_NO_VERIFICADO`.

### 7.5 Panel (API del panel, no de integración)

- `GET /api/registrations?status=PENDIENTE` (`registrations.view`): lista, la más reciente primero; sin `status`, todas.
- `POST /api/registrations/{id}/approve` (`registrations.review`: gerente y encargado) con `{"customer_id": null}` → crea un cliente nuevo con los datos del formulario (`verified = true`); si ya hay un cliente con ese teléfono → `409 TELEFONO_EN_USO` (hay que asociarlo). Con `{"customer_id": 3}` → lo asocia a ese cliente existente (varias cuentas de Telegram pueden ser del mismo cliente).
- `POST /api/registrations/{id}/reject` con `{"reason": "…"}` (1–300; se le enseña al cliente).
- Solo se revisa un alta `PENDIENTE`; si no → `409 ALTA_YA_REVISADA`. Se guardan `reviewed_by` (nombre del usuario) y `reviewed_at`.

### 7.7 Avisos para el cliente (D-27)

Al aprobar o rechazar un alta, la app guarda un aviso para esa cuenta de Telegram. La app no tiene salida a internet: los envía el *plugin* de Hermes, que cada 15 s los recoge y los manda por la API de Telegram con el token del bot del perfil (sin pasar por el modelo).

- `GET /telegram/notifications` (solo `X-API-Key`): hasta 20 pendientes, el más antiguo primero: `[{"id": 1, "telegram_user_id": "123", "text": "¡Listo! …"}]`.
- `POST /telegram/notifications/{id}/ack` → `204` (idempotente); id inexistente → `404`. El *plugin* lo llama solo si Telegram aceptó el mensaje (o lo rechazó para siempre, p. ej. el usuario bloqueó el bot).

### 7.6 Pruebas obligatorias

- Sin `X-Telegram-User-Id` o con letras → `422`; sin clave → `401`.
- Pedir o consultar pedidos sin alta, con alta pendiente o rechazada → `403`.
- Alta → aprobada (nuevo y asociado) → `me` `VERIFICADO` → pedido con `source = TELEGRAM` y el cliente correcto, sin poder elegir otro.
- La cuenta A no ve los pedidos de la cuenta B ni los de otro cliente (`404`).
- Mismo `external_id` de dos cuentas distintas → dos pedidos; de la misma → uno.
- Doble alta pendiente → `409`; aprobar dos veces → `409`; teléfono en uso → `409`; el Visitante y el mozo no pueden aprobar (`403`).
- Heurística: menos de 3 pedidos → sin cadencia; mediana y cantidad habitual con datos fijos.
