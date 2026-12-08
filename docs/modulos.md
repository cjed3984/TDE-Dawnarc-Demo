# Trabajo por módulos

Qué tiene que hacer cada módulo de la demo. Es la referencia que usa el senior para escribir los encargos en `trabajo/`: puede dividir un módulo en varios encargos, juntar dos, hacer él una parte o cambiar el orden, siempre respetando las fronteras de `CLAUDE.md` §6.1 y los contratos de §7.

Orden natural: **núcleo** (solo) → **pedidos**, **almacén** y **web** (en paralelo) → **integración y despliegue**.

---

## 1. Núcleo (en `main`)

Lectura previa: `CLAUDE.md` entero, `docs/spec_almacen_picking.md` §A y §10, `docs/contrato_hermes.md` y `docs/guia_estilo.md` §8.

Objetivo: que pedidos, almacén y web puedan desarrollarse en paralelo sin pisarse. **Solo** esto:

1. **Proyecto:** `pyproject.toml` (deps de `CLAUDE.md` §4), `Makefile` (`install`, `run`, `test`, `lint`, `seed`, `reset-demo`), `.gitignore` (incluye `.env`, `data/`, `__pycache__`), `.env.example`, `NOTAS_COORDINACION.md` vacío con una cabecera y `README.md` inicial.
2. **Núcleo:** `config.py` (lee las variables de §4), `db.py` (engine, `SessionLocal`, `get_session`), `errors.py` (`DomainError(code, detail, status)` y su manejador → `{"detail", "code"}`), `main.py` (crea la app, monta `/static`, sirve la landing en `/` y el panel en `/panel/`, incluye los routers de cada módulo, `GET /api/health`, `GET /api/public/config` → `{"whatsapp_number"}`, `GET /api/users`).
3. **`models.py`:** **todas** las tablas de `CLAUDE.md` §8, con un bloque comentado por módulo (`# --- Pedidos ---`, `# --- Almacén ---`). Restricciones: únicos, `quantity > 0`, `stock >= 0`.
4. **`auth.py`:** usuario actual por `X-User-Id` (dependencia `current_user`), tabla `ACTION → set[Role]` y dependencia `require(action)`. Acciones iniciales: las del §12 de la especificación del picking más `orders.review`, `orders.update_status`, `stock.adjust`. Los módulos podrán añadir acciones en su bloque.
5. **Routers vacíos** que montan bien: `orders/router.py`, `integration/router.py`, `dashboard/router.py`, `warehouse/router.py`, cada uno con un `APIRouter` y su prefijo, para que cada módulo solo tenga que rellenarlos.
6. **Stubs de los contratos** de `CLAUDE.md` §7.1 en `warehouse/service.py` y `orders/service.py` con la firma exacta y `raise NotImplementedError`.
7. **Panel stub** (`static/panel/`): `index.html` que importa `app.js` y las vistas; `api.js`, `app.js` y `ui.js` con las firmas de `CLAUDE.md` §7.3 funcionando de forma básica (router por hash, selector de usuario guardado en `localStorage`, `toast` simple); `styles.css` copiando `marca/tokens.css`. Vistas vacías `views/*.js` que registran su ruta y pintan «Pendiente». El módulo web lo pondrá bonito después.
8. **Landing:** no se hace *stub*; la hace Web en paralelo con el núcleo (también copia fuentes e imágenes a `static/fonts/` y `static/img/`). `main.py` sirve `static/landing/index.html` en `/` si existe.
9. **Seed** (`seed.py`, `python -m dawnarc.seed [--reset]`), reproducible con `random.Random(DAWNARC_SEED)`:
   - **Usuarios:** «Antonio (Gerente)», «Marta (Gestora de almacén)», «Rafa (Encargado)», «Luis (Mozo)», «Ana (Moza)», «Javi (Mozo)».
   - **Clientes ficticios** (teléfonos `346000000NN`): 01 Bar La Esquina, 02 Restaurante El Faro, 03 Cafetería Sol y Sombra, 04 Taberna El Puerto, 05 Chiringuito La Ola, 06 Bodega San Juan, 07 Hotel Mirador, 08 Kiosko Paseo. Todos de «Málaga».
   - **Productos** (unos 40, de una distribuidora de alimentación y bebidas, con nombres **genéricos sin marcas**) y sus alias en minúsculas. Imprescindibles para el guion: `PRD-0001` «Agua mineral 1,5 L (pack de 6)» con alias `agua`, `agua grande`, `botellas de agua`; `PRD-0014` «Cerveza rubia 33 cl (caja de 24)» con alias `cerveza`, `cerveza rubia`, `tercios`; un producto «Cerveza especial 33 cl (caja de 24)» con alias `cerveza especial`. **Ningún alias puede ser «birra»** (el paso 3 del guion depende de que no se reconozca). El resto: refrescos, zumos, vino, aceite, harina, conservas, servilletas, etc.
   - **Almacén:** layout de 6 × 20 × 2 (ver `docs/spec_almacen_picking.md` §A). Cada producto en 1 ubicación (el 10 % en 2), repartidos por todo el almacén. Agua y cerveza rubia con ≥ 60 unidades; 4 productos por debajo de `min_stock`; 1 producto con stock 0.
   - **Pedidos** para que el tablero no esté vacío: 8 pedidos de hoy y ayer en estados variados (`ENTREGADO`, `EN_REPARTO`, `PREPARADO`, `CONFIRMADO`), con sus `order_events`. Uno de ellos, de **Restaurante El Faro**, `CONFIRMADO` con **12 líneas** repartidas por el almacén (paso 4 del guion). Las rutas de los pedidos ya preparados se crean en la integración llamando al servicio de almacén desde el seed (deja el hueco marcado).
10. **Docker:** `Dockerfile` (python:3.12-slim, usuario no root, `uvicorn dawnarc.main:app --host 0.0.0.0 --port 8000`), `docker-compose.yml` (servicio `dawnarc` con volumen `./data`, `env_file: .env`, puerto `127.0.0.1:8000:8000`, `restart: unless-stopped`; servicio `caddy` con 80/443, volúmenes `caddy_data` y `caddy_config`), `Caddyfile`:
    - `{$DAWNARC_DOMAIN}`; (el inicio de sesión lo hace ya la app: `dawnarc/sessions.py`, D-22) para `/panel*` y `/api/*`, **excepto** `/api/health` y `/api/public/*`;
    - `/api/integration/*` → `respond 404` (no se expone a internet);
    - el resto → `reverse_proxy dawnarc:8000`.
11. **`tests/test_platform.py`:** `/api/health` responde, la app arranca con todos los routers, el seed es reproducible (misma semilla y misma fecha de referencia `now` → mismo hash del volcado; el seed acepta `now` como parámetro porque los pedidos son «de hoy y ayer»), `/api/integration/catalog` sin clave → `401` (aunque el router esté vacío, la dependencia de la clave ya va montada).
12. Commit, etiqueta `nucleo` y anota en `NOTAS_COORDINACION.md` cualquier decisión.

**Fuera del núcleo:** lógica de pedidos, de almacén y diseño visual.


---

## 2. Pedidos

Lectura previa: `CLAUDE.md` entero (sobre todo §7 y §8), `docs/contrato_hermes.md`, `docs/guia_estilo.md` §7–§10 y `docs/guion_demo.md` pasos 2, 3, 6 y 7.

### Archivos del módulo

`src/dawnarc/orders/`, `src/dawnarc/integration/`, `src/dawnarc/dashboard/`, `static/panel/views/orders.js`, `static/panel/views/dashboard.js`, `tests/orders/`, `tests/integration/` y el bloque `# --- Pedidos ---` de `models.py` y de `auth.py`.

### Qué hay que construir

#### 1. Servicio de pedidos (`orders/service.py`)

- Crear pedido (desde la integración o manual desde el panel), con sus líneas, su primer `order_events` y la evaluación de confirmación automática de `CLAUDE.md` §8.2 (usa `warehouse.service.check_availability`).
- Transiciones de estado según §8.1, cada una con su evento y el actor. `409 TRANSICION_NO_PERMITIDA` si no procede.
- Revisión: editar líneas (producto, cantidad, añadir y quitar) **solo** en `PENDIENTE_REVISION`; al confirmar se vuelve a comprobar que todas las líneas tienen producto y stock (si no, `409` con el motivo).
- `mark_prepared(session, order_id, user_id)` del contrato §7.1 (lo llama Almacén).
- Etiquetas en español de los estados (§8.1) y textos `message_for_customer` del contrato.

#### 2. Reconocimiento de productos (`orders/matching.py`)

Exactamente como `docs/contrato_hermes.md` §5. Función pura, con pruebas: alias exacto, nombre aproximado, texto sin coincidencia («birra de la buena» con el seed → sin reconocer), tildes y mayúsculas.

#### 3. API para Hermes (`integration/router.py`)

Todo `docs/contrato_hermes.md` (§2–§4), con la dependencia de clave ya preparada en el núcleo y las pruebas del §6.

#### 4. API del panel (`orders/router.py`, prefijo `/api/orders`)

| Método y ruta | Uso |
|---|---|
| `GET /api/orders?status=&since=` | Lista para el tablero (incluye cliente, nº de líneas, `needs_review`, `updated_at`). `since` (ISO) para el *polling*: solo lo cambiado desde entonces |
| `GET /api/orders/{id}` | Detalle: líneas con producto y disponibilidad, `raw_text`, `review_reasons`, eventos, ruta asociada si la hay (id y estado) |
| `POST /api/orders` | Pedido manual `{customer_id, lines:[{product_id, quantity}]}` |
| `PUT /api/orders/{id}/lines` | Reemplaza las líneas (solo en revisión) |
| `POST /api/orders/{id}/status` | `{status, note?}`: confirmar, cancelar, salir a reparto, entregado |
| `GET /api/customers` | Para el formulario manual |

Permisos: ver, todos; crear, revisar y cambiar estado, `GERENTE`, `GESTOR_ALMACEN` y `ENCARGADO`.

#### 5. Resumen (`dashboard/router.py`, `GET /api/dashboard`)

Pedidos de hoy por estado, % confirmados automáticamente hoy, pedidos en revisión ahora, metros de picking ahorrados (suma de `baseline_distance − distance` de las rutas completadas; etiqueta «simulación»), productos bajo mínimo (número y los 5 primeros).

#### 6. Vistas

- **`#/orders` (tablero):** columnas por estado (En revisión, Confirmado, En preparación, Preparado, En reparto; Entregado y Cancelado plegables), tarjetas con referencia, cliente, nº de líneas, origen (icono de WhatsApp o manual) y antigüedad. *Polling* cada 3 s con `since`; un pedido nuevo entra con `.highlight-new` y `toast("Nuevo pedido por WhatsApp · PED-0042")`. Botón «Nuevo pedido».
- **`#/orders/:id` (detalle):** a la izquierda la burbuja `.chat-bubble` con el mensaje original; a la derecha las líneas interpretadas (producto, cantidad, disponibilidad; si está en revisión, editables con un selector de producto con búsqueda); motivos de revisión en una `.note`; botones según el estado (**Confirmar pedido**, **Cancelar**, **Generar ruta** → `POST /api/warehouse/orders/{id}/routes` y navega a `#/routes/{route_id}`, **Salir a reparto**, **Entregado**); historial `.timeline`.
- **`#/` (resumen):** fila de `.kpi` y lista de bajo mínimo con enlace a `#/stock`.

Solo clases de la guía de estilo §8. Si falta un componente, se pide en `NOTAS_COORDINACION.md`.

### Criterios de aceptación

- Pruebas del contrato con Hermes (§6) y de transiciones, revisión y confirmación automática en verde.
- Con `scripts`/`curl` contra la rama del trabajo, los pasos 2, 3 y 6 del guion funcionan (con un *stub* de almacén que devuelva stock suficiente si almacén aún no está integrado).
- Sin `NotImplementedError` propios al terminar.

---

## 3. Almacén

Lectura previa: `CLAUDE.md` entero (sobre todo §7 y §8.3), **`docs/spec_almacen_picking.md` completo** (primero el bloque A, que prevalece) y `docs/guia_estilo.md` §7–§10.

### Archivos del módulo

`src/dawnarc/routing/`, `src/dawnarc/warehouse/`, `static/panel/views/stock.js`, `views/route.js`, `views/mobile.js`, `static/panel/map.js`, `tests/routing/`, `tests/warehouse/` y el bloque `# --- Almacén ---` de `models.py` y de `auth.py`.

### Qué hay que construir, en este orden

1. **Geometría** (`warehouse/geometry.py`): §5 de la especificación, con la prueba contra Dijkstra.
2. **Heurísticas** (`routing/`): §6 y §7 completas (retorno, forma de S, punto medio, mayor espacio, combinada, orden sin optimizar), `validate_route`, registro `HEURISTICS`. El ejemplo resuelto del §8 debe reproducir las seis distancias exactas. Pruebas de propiedades del §16.2 con hypothesis y el oráculo de fuerza bruta **solo en tests**. `mypy --strict` en este paquete.
3. **Asignación** (`warehouse/allocation.py`): §9 y sus pruebas.
4. **Servicio** (`warehouse/service.py`): `check_availability` y `create_picking_route` del contrato `CLAUDE.md` §7.1; lista de preparación; comparar; recalcular; anular; confirmar parada. En la **última parada**, en una sola transacción: movimientos `SALIDA_PEDIDO`, descuento de `inventory` y `orders.service.mark_prepared()`. Movimientos manuales `ENTRADA` y `AJUSTE` sin dejar el stock en negativo.
5. **API** (`warehouse/router.py`): tabla B de la especificación, con permisos y errores en español.
6. **Vistas:** `#/stock`, `#/routes/:id` (plano con `map.js`) y `#/m/:id` (móvil), según el bloque C y el §13 de la especificación. El plano usa los colores de la guía de estilo (paradas pendientes en `--muted`, recogidas en `--teal`, recorrido en `--accent`, depósito con el símbolo de DawnArc si cabe). Probado a 360 px de ancho.

Mientras pedidos no esté integrado, `mark_prepared` es un *stub*: las pruebas lo simulan (monkeypatch) y crean pedidos `CONFIRMADO` directamente en la BD.

### Criterios de aceptación

- `pytest tests/routing tests/warehouse` en verde, con las seis distancias del §8 y las propiedades 1–7 del §16.2; cobertura ≥ 90 % en `routing` y `allocation` (medida con `coverage`, ver bloque A de la especificación).
- Ruta de 80 líneas en < 100 ms (test `@pytest.mark.slow`).
- Flujo del §20 de la especificación (adaptado: el pedido ya existe) funcionando solo con el navegador.
- Al completar una ruta, el stock baja y quedan los movimientos.

---

## 4. Web

Lectura previa: `CLAUDE.md` entero (sobre todo §7.3 y §9), **`docs/guia_estilo.md` completa**, `docs/contexto/canvas.md`, `docs/contexto/mapa_empatia.png` y `docs/guion_demo.md`. Los recursos de marca están en `marca/`.

### Archivos del módulo

`static/landing/`, `static/panel/index.html`, `app.js`, `api.js`, `ui.js`, `styles.css`, `static/fonts/` y `static/img/`.

### Qué hay que construir

#### 1. Landing (`static/landing/`)

Una sola página estática (HTML + CSS + un JS pequeño), sin dependencias externas, según la guía de estilo §6:

- Hero synthwave: cielo morado, sol y rejilla de cuadrados en perspectiva con horizonte recto y ligera curvatura solo en los extremos; logo para fondo oscuro; lema «Ilumina tu negocio»; botones **Ver la demo** (`/panel/`) y **Pide por WhatsApp** (`https://wa.me/<número>` con el número de `GET /api/public/config`; si no hay número, el botón no se muestra).
- Secciones: el problema (el lunes de Antonio: pedidos tecleados a mano, stock que no cuadra, picking a ciegas, rutas improvisadas) · la solución (los tres módulos: WMS, Rutas, Agente de IA) · cómo funciona (4 pasos) · la cifra del 71,5 % con la nota «en un pedido simulado del prototipo» · el modelo (suscripción mensual por módulo, sin inversión inicial, precio a consultar) · vídeo del anuncio si existe `static/img/anuncio.mp4` (si no, la sección no aparece) · pie con el aviso de empresa ficticia (`CLAUDE.md` §9).
- Metadatos: título, descripción, favicon y `og:image` con los recursos de `marca/`.
- Responsive desde 360 px, accesible (contraste AA, `alt`, foco visible, `prefers-reduced-motion`). Peso total de la página < 500 kB sin el vídeo.

#### 2. Sistema de diseño del panel

Convertir el *stub* del núcleo en el panel definitivo **sin cambiar las firmas** de `CLAUDE.md` §7.3:

- `styles.css`: los tokens de `marca/tokens.css` y **todas** las clases de la guía de estilo §8, con modo claro y oscuro (`data-theme` en `<html>`, recordado en `localStorage` con `try/catch`).
- `index.html` y `app.js`: estructura de la guía §7 (barra lateral oscura con símbolo y navegación, cabecera con título, selector de usuario e interruptor de tema), router por hash con parámetros y limpieza de la vista anterior, vista 404.
- `ui.js`: `toast`, `statusBadge` (colores de la guía §9), `el` y, si hace falta, un `confirmDialog` accesible.
- `api.js`: `X-User-Id`, JSON, errores como `ApiError` y un `toast` de error por defecto.
- Una página interna `#/design` (no enlazada en el menú) que muestra todos los componentes con datos de ejemplo: sirve de referencia a los demás módulos y para comprobar el resultado.

### Criterios de aceptación

- La landing se ve bien en 360, 768 y 1440 px, en Chrome y Firefox, y no carga nada de fuera.
- `#/design` muestra todos los componentes de la guía §8 en claro y oscuro.
- Las vistas «Pendiente» de los otros módulos siguen cargando con el nuevo shell (el contrato no se ha roto).
---

## 5. Integración y despliegue

Cuando pedidos, almacén y web estén revisados:

1. Fusionar en `main` (orden sugerido: almacén → pedidos → web), resolviendo conflictos según las fronteras de cada módulo.
2. Completar el seed con las rutas de los pedidos ya preparados (llamando a `create_picking_route` y completándolas).
3. Escribir `scripts/simular_hermes.sh` (bash + curl, lee `DAWNARC_INTEGRATION_KEY` de `.env`): `claro` y `dudoso` envían los mensajes del guion con el teléfono del Bar La Esquina y un `external_id` nuevo; `estado <REF>` consulta el pedido; `catalogo` lista el catálogo.
4. Ejecutar **entero** `docs/guion_demo.md` con el script y con el navegador (puedes usar Playwright si está disponible). Corregir o devolver al trabajo correspondiente lo que falle.
5. Pasar `/ponytail-review` sobre `main` y arreglar los «Must fix».
6. **Docker en el portátil:** `docker compose up --build` funciona con un `.env` local (si Docker está instalado). El despliegue en el VPS **no** lo hace ningún agente: lo hace Blas siguiendo `docs/instalacion_y_despliegue.md`, que hay que mantener al día si cambia algo.
7. README final: qué es, requisitos, variables, arranque local, despliegue, cómo reiniciar los datos de la demo, cómo conectar Hermes (apunta a `integracion_hermes/`), cómo apagarlo y borrar los datos al acabar el mes.
8. Marcar la lista de `CLAUDE.md` §11.
