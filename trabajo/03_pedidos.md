# 03 · Pedidos (servicio, Hermes, panel de pedidos y resumen)

- **Objetivo:** el módulo Pedidos completo: servicio con estados, revisión y confirmación automática; reconocimiento de productos; la API para Hermes entera; la API del panel; el resumen; y las vistas `#/`, `#/orders` y `#/orders/:id`. Los pasos 2, 3, 6 y 7 del guion funcionan.
- **Lee antes:** `CLAUDE.md` entero (sobre todo §7, §8 y §9); **`docs/contrato_hermes.md`** completo; `docs/modulos.md` §2; `docs/guia_estilo.md` §7–§10; `docs/guion_demo.md` (pasos 2, 3, 4, 6 y 7); `docs/spec_almacen_picking.md` bloque B (para saber qué endpoints de almacén llama tu vista de detalle).

## Qué hay ya en el núcleo (úsalo, no lo dupliques)

- `dawnarc/models.py`: todas las tablas y los enums `OrderStatus`, `OrderSource`, `Role`. Las relaciones `Order.lines`, `Order.events`, `Order.customer`, `OrderLine.product` ya existen.
- `dawnarc/db.py`: `get_session` **no hace commit**: cada endpoint que escribe llama a `session.commit()` antes de responder. `utcnow()` para fechas (con zona UTC).
- `dawnarc/errors.py`: `DomainError(code, detail, status=409)` → `{"detail", "code"}`.
- `dawnarc/auth.py`: `current_user`, `require("orders.review")`, etc. Tus acciones van en el bloque `# --- Pedidos ---`.
- `main.py` ya monta tus routers (`orders/router.py` con prefijo `/api`, `dashboard/router.py` con `/api/dashboard`, `integration/router.py` con `/api/integration`) y **ya exige** `X-API-Key` en todo `/api/integration` (no la repitas).
- `tests/conftest.py`: fixtures `session`, `seeded` (datos de demostración, fecha fija), `client` (TestClient con la BD de la prueba y la clave `TEST_KEY`) y `user_headers(id)`. Usuarios del seed: 1 Antonio (GERENTE), 2 Marta (GESTOR_ALMACEN), 3 Rafa (ENCARGADO), 4 Luis, 5 Ana, 6 Javi (MOZO). Pedidos sembrados `PED-0001`…`PED-0008`; los nuevos siguen la numeración.
- `scripts/simular_hermes.sh claro|dudoso|estado REF|pedidos|catalogo`: las peticiones del guion.

## Qué construyes

Todo `docs/modulos.md` §2 y `docs/contrato_hermes.md`, en particular:
1. `orders/matching.py`: función pura, exactamente como el contrato §5, con pruebas (alias exacto, nombre aproximado, «birra de la buena» con el seed → sin reconocer, tildes y mayúsculas).
2. `orders/service.py`: crear pedido (integración y manual), confirmación automática (`CLAUDE.md` §8.2, usando `warehouse.service.check_availability`), transiciones §8.1 con su `order_events` (actor `hermes`, `sistema` o el nombre del usuario), revisión (editar líneas solo en `PENDIENTE_REVISION`; al confirmar se vuelve a comprobar producto y stock), `mark_prepared` y `mark_route_cancelled` (contrato §7.1, firmas exactas), etiquetas de estado y `message_for_customer`.
3. `integration/router.py`: `GET /catalog`, `POST /orders` (idempotente por `external_id`: el repetido devuelve `200`), `GET /orders/{reference}?phone=` y `GET /orders?phone=&limit=` (contrato §4 y §4.1). Validación Pydantic estricta (longitudes, cantidades 1–999, `raw_text` ≤ 2000, 1–50 líneas, teléfono 8–15 dígitos).
4. `orders/router.py` y `orders/schemas.py`: la tabla de `docs/modulos.md` §2.4 (lista con `since` para el *polling*, detalle con disponibilidad, eventos y ruta asociada si la hay; pedido manual; reemplazar líneas; cambiar estado; `GET /api/customers`; y `GET /api/products?q=` si lo necesitas para el selector de producto, o usa `GET /api/warehouse/products`). Para la ruta asociada, lee la tabla `picking_routes` (la última no anulada ni recalculada).
5. `dashboard/router.py`: `GET /api/dashboard` (modulos §2.5). «Hoy» = día en UTC (`# DECISIÓN:` ya tomada).
6. Vistas `static/panel/views/orders.js` (tablero y detalle) y `views/dashboard.js` (resumen), según modulos §2.6 y la guía §7: *polling* cada 3 s con `since`, `.highlight-new` y `toast("Nuevo pedido por WhatsApp · PED-0042")` para lo que llega nuevo, burbuja `.chat-bubble`, líneas editables con selector de producto con búsqueda, motivos en `.note`, botones según el estado (**Confirmar pedido**, **Cancelar**, **Comparar heurísticas** → `POST /api/warehouse/orders/{id}/compare` y tabla, **Generar ruta** con selector de heurística y de mozo → `POST /api/warehouse/orders/{id}/routes` y navega a `#/routes/{route_id}`, **Salir a reparto**, **Entregado**), historial `.timeline`. Las vistas devuelven una función de limpieza que para el *polling*. Usa **solo** las firmas de `CLAUDE.md` §7.3 y las clases de la guía §8.

Mientras Almacén no esté integrado, `check_availability` y `create_picking_route` son *stubs*: en tus pruebas simúlalos con `monkeypatch` (por ejemplo, stock suficiente salvo en el caso que pruebe la falta). Los botones de almacén pueden fallar en tu rama; se comprueban al integrar.

- **Archivos que son tuyos:** `src/dawnarc/orders/`, `src/dawnarc/integration/`, `src/dawnarc/dashboard/`, `src/dawnarc/static/panel/views/orders.js`, `views/dashboard.js`, `tests/orders/`, `tests/integration/`, y los bloques `# --- Pedidos ---` de `models.py` (solo **añadir** columnas, anotándolo) y de `auth.py`. Tu sección de `NOTAS_COORDINACION.md`. Todo lo demás es de solo lectura.
- **Contratos que cumples:** `mark_prepared`, `mark_route_cancelled` (§7.1), API para Hermes (§7.2, `docs/contrato_hermes.md`). **Que usas:** `check_availability`, `create_picking_route` (§7.1), API de almacén (bloque B de la especificación), contrato del panel (§7.3).
- **Fuera de este encargo:** almacén (rutas, inventario, plano, móvil), seed, estilos o shell del panel (Web), Docker, `scripts/`. Si te falta una clase CSS o algo del núcleo, pídelo en tu sección de `NOTAS_COORDINACION.md`.
- **Criterios de aceptación:**
  - `.venv/bin/python -m pytest tests/orders tests/integration` en verde: todas las pruebas del contrato §6, transiciones permitidas y prohibidas (`409 TRANSICION_NO_PERMITIDA`), revisión, confirmación automática (cada motivo de revisión por separado), `mark_prepared`, `mark_route_cancelled`, permisos (un mozo no confirma pedidos: `403`), `since`.
  - `ruff check` y `ruff format --check` limpios en tus archivos. Ningún `NotImplementedError` propio.
  - Con `make run` (y `check_availability` simulado si hace falta) y `scripts/simular_hermes.sh`, los pasos 2, 3 y 6 del guion funcionan en el navegador: el pedido aparece solo, el dudoso se corrige y se confirma, y el estado se consulta.
- **Entorno:** en tu *worktree*, `.venv` ya enlazado (no instales el proyecto con `pip install -e`). `cp .env.example .env` y pon una clave cualquiera para probar el script. Capturas, si las necesitas: `firefox --headless --no-remote --profile "$(mktemp -d)" --window-size=1440,900 --screenshot /tmp/x.png URL` (el panel necesita el usuario elegido: `localStorage`; para capturas basta el usuario por defecto, Antonio).
- **Rama y worktree:** `trabajo/pedidos` en `../wt-pedidos`.
- **Al terminar:** commit en tu rama (mensaje en inglés) y en tu sección de `NOTAS_COORDINACION.md`: «03 pedidos listo para revisar», lo que has dejado fuera y los riesgos.
