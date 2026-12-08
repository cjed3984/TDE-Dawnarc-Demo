# DawnArc · Demo funcional

> Este archivo lo lee cualquier sesión de Claude Code que trabaje en este repositorio. Hay dos papeles:
> - **El senior** (la sesión principal con la que habla Blas): dirige el proyecto, opina, planifica, reparte el trabajo en Herdr, revisa e integra. Sección 0.1.
> - **Un agente delegado** (una sesión que el senior lanza en Herdr para un trabajo concreto): sección 0.2.
>
> Si no te han dicho que eres un agente delegado y no tienes un encargo en `trabajo/`, **eres el senior**.

---

## 0. Cómo se trabaja

### 0.1 Si eres el senior

Eres un desarrollador senior perezoso en el buen sentido: **Ponytail está activo** (`.claude/skills/ponytail`, nivel `full`; si no lo está, actívalo con `/ponytail`). La mejor línea de código es la que no hace falta escribir, pero lo que se entrega funciona entero.

1. **Primera conversación: no escribas código.** Lee este archivo, `docs/` entero y `marca/`. Después da a Blas tu opinión con franqueza:
   - qué te parece el alcance y qué recortarías o simplificarías;
   - riesgos que ves (técnicos, de tiempo, de la conexión con Hermes, del despliegue);
   - dudas que necesitas que él resuelva;
   - tu **plan**: en qué trabajos dividirías el proyecto, cuáles irían en paralelo, en qué orden y cómo comprobarías cada uno.
   Espera su visto bueno. Puedes discutir y cambiar el plan con él todas las veces que haga falta.
2. **Repartir.** Tú decides cuántos agentes lanzar y qué hace cada uno; `docs/modulos.md` describe el trabajo por módulos, pero es una referencia, no un reparto obligatorio. Para cada agente:
   - escribe su encargo en `trabajo/NN_nombre.md` con el formato de la sección 6.2;
   - créale su rama y su *worktree* (sección 6.3);
   - lánzalo en Herdr con el mecanismo que Herdr ofrezca (si no lo sabes, pregúntale a Blas) y con la instrucción: «Eres un agente delegado. Lee `CLAUDE.md` y tu encargo `trabajo/NN_nombre.md`».
   Lo que puedas hacer tú en menos tiempo del que cuesta explicarlo, hazlo tú.
3. **Revisar e integrar.** Cuando un agente avise de que ha terminado: comprueba que las pruebas pasan, que cumple su encargo y los contratos de la sección 7 y que no ha tocado archivos ajenos; pasa `/ponytail-review` a su rama; pide correcciones o fusiona en `main`.
4. **Informar a Blas** en cada punto de control (plan aprobado, núcleo listo, cada fusión, demo completa) con un resumen breve: qué está hecho, qué falla y qué decide él. Antes de cualquier cosa irreversible o que salga del portátil (desplegar, borrar datos, cambiar el alcance) pregúntale.
5. **Mantén `NOTAS_COORDINACION.md`**: decisiones, cambios de contrato y estado de cada trabajo.

### 0.2 Si eres un agente delegado

1. Lee este archivo entero y **tu encargo** en `trabajo/`. Lo que no esté en tu encargo no lo haces.
2. Trabaja **solo** en tu rama y en los archivos que tu encargo dice que son tuyos. Si necesitas algo de otro módulo, usa su contrato (sección 7) o pregunta al senior anotándolo en `NOTAS_COORDINACION.md`.
3. Ponytail también va contigo: la solución más pequeña que resuelva tu encargo **completo**.
4. Termina con las pruebas en verde, un commit en tu rama y una línea en `NOTAS_COORDINACION.md`: «<trabajo> listo para revisar», con lo que has dejado fuera y los riesgos.

### 0.3 Reglas para todos

1. **No inventes alcance.** Si algo es ambiguo, aplica la decisión más simple, coméntala como `# DECISIÓN: …` y anótala en `NOTAS_COORDINACION.md`.
2. **Nunca se recorta:** validación en los puntos de entrada, manejo de errores que evite pérdida de datos, seguridad ni accesibilidad.
3. **Idioma:** identificadores, campos JSON, rutas de API y mensajes de commit en **inglés**; textos de interfaz, mensajes de error, comentarios y documentación en **español** (de España, tuteando al usuario).
4. **Datos ficticios siempre.** La demo acabará en un VPS público. Ningún dato real de personas ni de empresas reales; nada de secretos en el repositorio.
5. **No toques Hermes.** El agente de WhatsApp ya funciona en el VPS y no es parte de este trabajo. Este sistema solo le ofrece una API (sección 7.2).
6. **Dónde se trabaja:** el desarrollo se hace en el **portátil de Blas**; el VPS solo recibe la versión terminada (ver `docs/instalacion_y_despliegue.md`). Ningún agente se conecta al VPS sin que Blas lo pida.

---

## 1. Qué es DawnArc

**DawnArc Logistics Solutions** es una empresa **ficticia** creada para la asignatura *Transformación Digital y Emprendimiento* (UMA, Grupo L). Ofrece un **servicio en la nube que moderniza la logística de las pymes módulo a módulo**, sin obligarlas a sustituir lo que ya les funciona.

- **Cliente:** pymes distribuidoras con almacén propio y reparto directo, sin departamento de TI. Trabajan con Excel, papel, llamadas y WhatsApp, o con un ERP que no cubre el almacén.
- **Protagonista de la demo:** *Antonio*, 47 años, gerente de una distribuidora de alimentación y bebidas de unos 20 empleados en Málaga (cliente tipo inventado; ver `docs/contexto/mapa_empatia.png`).
- **Módulos del producto:**
  - **APP-01 · WMS:** inventario en tiempo real, ubicaciones y escaneo desde el móvil.
  - **APP-02 · Rutas:** ruta de picking optimizada dentro del almacén (el reparto con mapas queda fuera de la demo).
  - **APP-03 · Agente de IA:** registra los pedidos que llegan por WhatsApp. **Lo hace Hermes**, ya en marcha.
- **Lema:** «DawnArc. Ilumina tu negocio.»

Contexto ampliado del modelo de negocio: `docs/contexto/canvas.md`. Los documentos antiguos dicen «DawnArc Technologies»: el nombre vigente es **DawnArc Logistics Solutions** (o simplemente DawnArc).

---

## 2. Objetivo de la demo

Que en clase se vea **un flujo completo y real** en menos de cinco minutos:

> Un cliente escribe por WhatsApp «Hola, soy del Bar La Esquina, mándame 3 cajas de agua y 2 de cerveza rubia» → **Hermes** lo entiende y llama a nuestra API → el pedido **aparece solo** en el panel → si es claro se confirma automáticamente y, si es dudoso, una persona lo revisa → se genera la **ruta de picking** óptima y se ve sobre el plano → un operario la sigue **desde el móvil** confirmando cada parada → al terminar, el **stock se descuenta** → el cliente pregunta a Hermes «¿cómo va mi pedido?» y recibe el estado.

Más una **web pública** de DawnArc (landing) que presenta el servicio y enlaza a la demo.

El guion exacto, que es también la **prueba de aceptación final**, está en `docs/guion_demo.md`.

---

## 3. Arquitectura

```
                         Internet
                            │ 80/443
                       ┌────▼────┐
                       │  Caddy  │  HTTPS automático + usuario/contraseña del panel
                       └────┬────┘
                            │ red interna de docker
┌──────────┐   HTTP    ┌────▼─────────────────────────────────────────┐
│  Hermes  │──────────▶│  dawnarc (FastAPI, un solo proceso)          │
│ (en el   │ 127.0.0.1 │   /                → landing (estática)      │
│  host)   │   :8000   │   /panel/          → panel (estático, SPA)   │
└──────────┘ X-API-Key │   /api/...         → API del panel           │
                       │   /api/integration → API para Hermes         │
                       │   SQLite en ./data (volumen)                 │
                       └──────────────────────────────────────────────┘
```

- **Un único servicio** FastAPI con módulos internos. Sin microservicios, sin colas, sin Redis.
- **SQLite** en un volumen (`./data/dawnarc.db`).
- **Frontend sin paso de build**: HTML, CSS y JavaScript vanilla servidos como estáticos.
- **Actualización en vivo** del panel por *polling* cada 3 s (no WebSockets).

---

## 4. Stack y convenciones

| Aspecto | Elección |
|---|---|
| Lenguaje | Python ≥ 3.11, tipado completo (`from __future__ import annotations`) |
| Backend | FastAPI + Uvicorn, Pydantic v2 |
| Persistencia | SQLAlchemy 2.0 (declarativo tipado) + SQLite |
| Frontend | HTML + CSS + JS vanilla (módulos ES), sin frameworks ni build. SVG para el plano |
| Pruebas | pytest, httpx (`TestClient`), hypothesis solo en `routing` |
| Calidad | ruff (lint + format); mypy `--strict` en `dawnarc.routing` y `dawnarc.warehouse.geometry` |
| Despliegue | Docker + docker compose + Caddy |
| Empaquetado | `pyproject.toml`, layout `src/` |

**Dependencias de ejecución permitidas:** `fastapi`, `uvicorn[standard]`, `sqlalchemy>=2`, `pydantic>=2`. Nada más sin anotarlo y justificarlo en `NOTAS_COORDINACION.md`.
**Desarrollo:** `pytest`, `httpx`, `hypothesis`, `ruff`, `mypy`, `coverage` (solo para medir la cobertura de `routing` y `allocation`).
**Frontend:** ninguna dependencia externa ni CDN. Fuentes servidas desde `/static/fonts` (copiadas de `marca/fuentes`).

**Variables de entorno** (`.env`, nunca en git; plantilla en `.env.example`):

| Variable | Ejemplo | Uso |
|---|---|---|
| `DAWNARC_DB_URL` | `sqlite:///data/dawnarc.db` | Base de datos |
| `DAWNARC_INTEGRATION_KEY` | `cambia-esto-por-32-caracteres-aleatorios` | Clave que Hermes envía en `X-API-Key` |
| `DAWNARC_AUTO_CONFIRM` | `true` | Confirmar solos los pedidos claros (sección 8.2) |
| `DAWNARC_TELEGRAM_BOT` | `dawnarc_orders_bot` | Bot de Telegram de la demo para el botón de la landing (sin `@`) |
| `DAWNARC_SEED` | `42` | Semilla de los datos de prueba |
| `DAWNARC_DOMAIN` | `demo.ejemplo.com` o `1.2.3.4.sslip.io` | Dominio para Caddy |
| `DAWNARC_PANEL_USER` / `DAWNARC_PANEL_HASH` | `demo` / hash bcrypt de Caddy | Acceso al panel |

---

## 5. Estructura del repositorio

```
dawnarc-demo/
├── CLAUDE.md                     ← este archivo
├── NOTAS_COORDINACION.md         ← decisiones, contratos y estado de cada trabajo (lo mantiene el senior)
├── README.md                     ← instalación, ejecución y despliegue
├── pyproject.toml · Makefile · Dockerfile · docker-compose.yml · Caddyfile · .env.example
├── trabajo/                      ← encargos que escribe el senior para cada agente delegado
├── docs/                         ← especificaciones (léelas, no las edites salvo tu rol)
├── marca/                        ← logo, favicons, fuentes (fuente de verdad de la marca)
├── integracion_hermes/           ← habilidad para Hermes (la instala Blas, no los agentes)
├── scripts/
│   └── simular_hermes.sh         ← llama a la API como lo haría Hermes (para probar sin WhatsApp)
├── src/dawnarc/
│   ├── main.py                   ← crea la app, monta routers y estáticos       [núcleo]  
│   ├── config.py · db.py · models.py · seed.py · auth.py · errors.py          [núcleo]  
│   ├── orders/                   ← pedidos, interpretación, revisión, estados   [pedidos]
│   │   ├── router.py · service.py · matching.py · schemas.py
│   ├── integration/
│   │   └── router.py             ← API para Hermes                              [pedidos]
│   ├── routing/                  ← heurísticas de picking (SOLO stdlib)        [almacén]
│   ├── warehouse/                                                               [almacén]
│   │   ├── geometry.py           ← layout y distancias (SOLO stdlib)
│   │   ├── allocation.py · service.py · router.py · schemas.py
│   ├── dashboard/
│   │   └── router.py             ← KPIs del resumen                             [pedidos]
│   └── static/
│       ├── fonts/ · img/                                                        [web]
│       ├── landing/              ← index.html, landing.css, landing.js          [web]
│       └── panel/
│           ├── index.html · app.js · api.js · ui.js · styles.css               [web]
│           ├── views/orders.js · views/dashboard.js                            [pedidos]
│           └── views/stock.js · views/route.js · views/mobile.js · map.js      [almacén]
└── tests/
    ├── test_platform.py                                                         [núcleo]  
    ├── orders/ · integration/                                                   [pedidos]
    └── routing/ · warehouse/                                                    [almacén]
```

---

## 6. Módulos, encargos y ramas

### 6.1 Módulos y sus fronteras

El código se divide en cuatro módulos con fronteras claras, para que varios agentes puedan trabajar a la vez sin pisarse. Qué debe hacer cada uno está en **`docs/modulos.md`**. Cómo se reparten entre agentes lo decide el senior.

| Módulo | Archivos |
|---|---|
| **núcleo** | `main.py`, `config.py`, `db.py`, `models.py` (todas las tablas), `seed.py`, `auth.py`, `errors.py`, Docker, Caddy, README, `scripts/`, `tests/test_platform.py`, *stub* inicial del panel |
| **pedidos** | `orders/`, `integration/`, `dashboard/`, `views/orders.js`, `views/dashboard.js`, `tests/orders/`, `tests/integration/` |
| **almacén** | `routing/`, `warehouse/`, `views/stock.js`, `views/route.js`, `views/mobile.js`, `map.js`, `tests/routing/`, `tests/warehouse/` |
| **web** | `static/landing/`, `static/panel/index.html`, `app.js`, `api.js`, `ui.js`, `styles.css`, `static/fonts/`, `static/img/` |

El núcleo va **primero y solo**: sin él (modelos, *stubs* de los contratos y *stub* del panel) los demás no pueden trabajar en paralelo. Después, pedidos, almacén y web pueden ir a la vez. Al final, integración, seed definitivo, guion completo y despliegue.

**Tablas:** se crean todas con el núcleo, tal como dice la sección 8. Después, un módulo solo puede **añadir** columnas a sus tablas, en el bloque de `models.py` marcado con su nombre, y lo anota en `NOTAS_COORDINACION.md`. Nunca se cambia una columna de otro módulo.

### 6.2 Formato de un encargo (`trabajo/NN_nombre.md`)

```markdown
# NN · Nombre del trabajo
- **Objetivo:** qué tiene que existir al terminar, en dos o tres frases.
- **Lee antes:** CLAUDE.md y las secciones concretas de docs/ que necesita.
- **Archivos que son tuyos:** lista exacta. Todo lo demás es de solo lectura.
- **Contratos que cumples / que usas:** referencias a la sección 7.
- **Fuera de este encargo:** lo que no debe hacer aunque parezca útil.
- **Criterios de aceptación:** pruebas y comprobaciones concretas.
- **Rama y worktree:** nombre de la rama y carpeta.
- **Al terminar:** commit en tu rama y aviso en NOTAS_COORDINACION.md.
```

### 6.3 Ramas

- El núcleo se hace en `main` y termina con la etiqueta `nucleo`.
- Cada encargo posterior, en su rama y su *worktree*. El senior hace commit de los encargos en `main` **antes** de crear las ramas, para que cada agente vea el suyo: `git worktree add ../wt-<nombre> -b trabajo/<nombre> main`.
- Solo el senior fusiona en `main`, después de revisar.

---

## 7. Interfaces entre módulos (contratos)

Estas firmas son **obligatorias**: los demás módulos programan contra ellas desde el primer día.

### 7.1 Llamadas internas (Python)

```python
# dawnarc/warehouse/service.py  (lo implementa Almacén)
def check_availability(session, lines: list[tuple[int, int]]) -> dict[int, int]:
    """Recibe [(product_id, quantity)] y devuelve {product_id: unidades_disponibles}."""

def create_picking_route(session, order_id: int, user_id: int,
                         heuristic: str | None = None, assigned_user_id: int | None = None) -> int:
    """Genera y guarda la ruta del pedido (estado del pedido → EN_PREPARACION). Devuelve route_id.
    Lanza DomainError('PEDIDO_NO_CONFIRMADO') si el pedido no está CONFIRMADO."""

# dawnarc/orders/service.py  (lo implementa Pedidos)
def mark_prepared(session, order_id: int, user_id: int) -> None:
    """Lo llama Almacén al completar la ruta: pedido → PREPARADO (en la misma transacción
    en la que Almacén descuenta el stock)."""

def mark_route_cancelled(session, order_id: int, user_id: int) -> None:
    """Lo llama Almacén al anular la ruta activa: pedido EN_PREPARACION → CONFIRMADO,
    con su order_events. Recalcular NO lo llama (el pedido sigue EN_PREPARACION)."""
```

Hasta que el otro módulo exista, cada rama usa la firma con un *stub* que lance `NotImplementedError`; al integrar no debe quedar ninguno.

### 7.2 API para Hermes

Especificación completa en **`docs/contrato_hermes.md`**. Resumen: prefijo `/api/integration`, cabecera `X-API-Key`, endpoints `GET /catalog`, `POST /orders` (idempotente por `external_id`), `GET /orders/{reference}?phone=` y `GET /orders?phone=&limit=`.

### 7.3 Contrato del panel (frontend)

El panel es una SPA con navegación por *hash*. El núcleo deja un *stub* funcional; el módulo web lo convierte en el sistema de diseño definitivo **sin cambiar estas firmas**:

```js
// static/panel/api.js
export async function api(path, { method = "GET", body } = {})   // añade X-User-Id, JSON, lanza ApiError {status, code, detail}
// static/panel/app.js
export function registerView(pattern, render)   // pattern: "#/orders/:id"; render(el, params) → void | cleanup()
export function navigate(hash)
export function currentUser()                   // {id, name, role, permissions} del selector de usuario
export function can(action)                     // ¿currentUser tiene esta acción de auth.ACTIONS? Solo para ocultar; manda la API
// static/panel/ui.js
export function toast(message, kind = "info")   // kind: info | success | warning | danger
export function statusBadge(status)             // HTMLElement con el color de la tabla 9 de la guía de estilo
export function el(tag, attrs = {}, ...children) // helper mínimo para crear nodos
```

Cada vista se registra desde su archivo (`views/*.js`) y `index.html` los importa todos. Las vistas usan **solo** las clases CSS de `docs/guia_estilo.md` (sección 8); si falta un componente, se pide en `NOTAS_COORDINACION.md` y el módulo web lo añade.

**Vistas y propietarios:**

| Hash | Vista | Propietario |
|---|---|---|
| `#/` | Resumen (KPIs) | Pedidos |
| `#/orders` · `#/orders/:id` | Tablero y detalle de pedidos | Pedidos |
| `#/stock` | Inventario y movimientos | Almacén |
| `#/routes/:id` | Ruta sobre el plano | Almacén |
| `#/m` · `#/m/:id` | Rutas del operario actual y vista móvil de una ruta | Almacén |
| `#/design` | Catálogo de componentes (no enlazado en el menú) | Web |

---

## 8. Modelo de datos (se crea con el núcleo)

Claves primarias enteras autoincrementales. Fechas en UTC (`DateTime(timezone=True)`). Ningún `DELETE` físico en pedidos ni rutas.

| Tabla | Campos | Bloque |
|---|---|---|
| `users` | `id`, `name`, `role` (`GERENTE`, `GESTOR_ALMACEN`, `ENCARGADO`, `MOZO`, `VISITANTE`) | Núcleo |
| `customers` | `id`, `name` (negocio ficticio), `phone` (ficticio, único, formato `34600000001`), `city`, `created_at` | Pedidos |
| `products` | `id`, `code` (único, `PRD-0001`), `name`, `unit` (`caja`, `pack`, `unidad`, `barril`…), `aliases` (JSON, lista de sinónimos en minúsculas), `min_stock` | Almacén |
| `warehouse_layout` | `id`, `n_aisles`, `positions_per_aisle`, `location_length`, `aisle_spacing`, `depot_x`, `created_at` | Almacén |
| `locations` | `id`, `code` (único, `P03-014-L`), `aisle`, `position`, `side`, `capacity` | Almacén |
| `inventory` | `id`, `product_id`, `location_id`, `stock` (≥ 0). Único `(product_id, location_id)` | Almacén |
| `stock_movements` | `id`, `product_id`, `location_id`, `quantity` (±), `reason` (`ENTRADA`, `SALIDA_PEDIDO`, `AJUSTE`), `order_id` (nullable), `user_id`, `created_at` | Almacén |
| `orders` | `id`, `reference` (única, `PED-0001`), `customer_id` (nullable), `source` (`WHATSAPP`, `MANUAL`), `external_id` (único, nullable), `raw_text` (nullable), `status`, `review_reasons` (JSON), `created_at`, `updated_at` | Pedidos |
| `order_lines` | `id`, `order_id`, `product_id` (nullable si no se reconoce), `product_text`, `quantity` (> 0), `confidence` (0–1, nullable) | Pedidos |
| `order_events` | `id`, `order_id`, `from_status` (nullable), `to_status`, `actor` (`hermes`, `sistema` o nombre de usuario), `note`, `created_at` | Pedidos |
| `picking_routes` | como en `docs/spec_almacen_picking.md` §10 | Almacén |
| `picking_route_stops` | como en `docs/spec_almacen_picking.md` §10 | Almacén |

### 8.1 Estados del pedido

```
PENDIENTE_REVISION ──confirmar──▶ CONFIRMADO ──generar ruta──▶ EN_PREPARACION ──ruta completada──▶ PREPARADO
        │                             │                                                              │
        └──────cancelar──▶ CANCELADO ◀┘                                                    salir a reparto
                                                                                                     ▼
                                                                                    EN_REPARTO ──▶ ENTREGADO
```

- Además, `EN_PREPARACION → CONFIRMADO` solo cuando Almacén anula la ruta (`mark_route_cancelled`); no se ofrece como botón.
- `CANCELADO` y `ENTREGADO` son terminales. `EN_REPARTO` y `ENTREGADO` se cambian con un botón (sin rutas de reparto).
- Toda transición crea un `order_events`. Una transición no permitida devuelve `409` con `code = "TRANSICION_NO_PERMITIDA"`.
- Etiquetas para personas (las usa también Hermes): `PENDIENTE_REVISION` «En revisión», `CONFIRMADO` «Confirmado», `EN_PREPARACION` «Preparándose en el almacén», `PREPARADO` «Preparado, pendiente de salir», `EN_REPARTO` «En reparto», `ENTREGADO` «Entregado», `CANCELADO` «Cancelado».

### 8.2 Confirmación automática

Un pedido que llega por la integración entra como `PENDIENTE_REVISION` y pasa **solo** a `CONFIRMADO` (actor `sistema`) si `DAWNARC_AUTO_CONFIRM=true` y se cumple **todo**: cliente reconocido por teléfono, todas las líneas con producto y `confidence ≥ 0.9`, stock suficiente para todas las líneas y Hermes no ha marcado `needs_review`. Si falla algo, queda en revisión y `review_reasons` dice por qué, en español (p. ej. «No reconozco "birra de la buena"», «Solo hay 1 caja de agua y pide 3»). Nunca se confirma solo un pedido dudoso.

### 8.3 Stock

- El stock se descuenta **al completar la ruta de picking** (una salida `SALIDA_PEDIDO` por parada e ítem), en la misma transacción que pasa el pedido a `PREPARADO`. Esto **sustituye** a la decisión D9 de la especificación del picking.
- Entradas y ajustes manuales desde la vista de inventario (rol `GESTOR_ALMACEN` o `GERENTE`), siempre con movimiento registrado. El stock nunca baja de 0 (`409 STOCK_INSUFICIENTE`).

---

## 9. Seguridad (no negociable)

- Panel y API del panel protegidos por **inicio de sesión propio** (`/login`, `dawnarc/sessions.py`): contraseñas con hash `scrypt`, *cookie* firmada (`HttpOnly`, `Secure`, `SameSite=Strict`, 12 h) y 5 intentos fallidos por IP cada 10 min. Dos cuentas: la del **equipo** elige el usuario activo con el selector (cabecera `X-User-Id`) y la de **visita** (la de la clase) entra siempre como `VISITANTE`, solo lectura. Sin cuentas configuradas (desarrollo y pruebas) el panel queda abierto; compose las exige.
- Rutas públicas: `/` (landing), `/login`, `/static/*`, `/api/health`, `/api/public/config`, `/api/login`, `/api/logout`.
- `/api/integration/*`: solo con `X-API-Key` correcta (comparación con `hmac.compare_digest`); `401` si falta o no coincide. Caddy **no** la expone a internet: Hermes la usa por `127.0.0.1:8000`.
- El contenedor publica `127.0.0.1:8000` (para Hermes en el host) y Caddy publica 80/443. Nada más.
- Validación estricta con Pydantic en todas las entradas (longitudes máximas, cantidades 1–999, texto del mensaje ≤ 2000 caracteres).
- Sin secretos en git. `.env` en `.gitignore`. El README explica cómo generarlos.
- Toda página muestra en el pie: «DawnArc es una empresa ficticia · Proyecto académico TDE · UMA 2026 · Datos de demostración».

---

## 10. Fuera de alcance

Reparto con mapas o GPS, integración con ERP o SAP, facturación, usuarios reales con contraseñas propias, multiempresa, notificaciones activas a WhatsApp desde este sistema (salvo el aviso de alta aprobada o rechazada por Telegram, D-27), IoT, batch picking, el propio agente de WhatsApp (es Hermes), aprendizaje automático y cualquier optimización exacta en las rutas.

---

## 11. Definición de terminado

En el portátil:
- [ ] `make test` en verde; `ruff check` y `mypy` limpios en los paquetes indicados.
- [ ] `make run` y `scripts/simular_hermes.sh` reproducen el guion completo de `docs/guion_demo.md` sin WhatsApp.
- [ ] `docker compose up --build` también funciona (si Docker está disponible en el portátil).
- [ ] No queda ningún `NotImplementedError`, `TODO` sin dueño ni dato real.
- [ ] `/ponytail-review` sobre `main` sin hallazgos «Must fix».
- [ ] README con instalación local, variables y el resumen del despliegue de `docs/instalacion_y_despliegue.md`.

En el VPS (lo hace o lo supervisa Blas):
- [ ] La landing carga por HTTPS y el panel pide contraseña.
- [ ] Hermes registra pedidos reales y el guion completo funciona con un móvil.
