# 01 · Almacén (picking, inventario y vistas de almacén)

- **Objetivo:** el módulo Almacén completo: geometría, las cinco heurísticas más el orden sin optimizar, asignación de ubicaciones, servicio con los contratos de `CLAUDE.md` §7.1, API `/api/warehouse/...` y las vistas `#/stock`, `#/routes/:id`, `#/m` y `#/m/:id`. Al completar una ruta, el stock baja en la misma transacción que el pedido pasa a `PREPARADO`.
- **Lee antes:** `CLAUDE.md` entero (sobre todo §7, §8 y §8.3); **`docs/spec_almacen_picking.md` completo** (primero el bloque A, que prevalece); `docs/guia_estilo.md` §7–§10; `docs/modulos.md` §3; `docs/guion_demo.md` pasos 4 y 5.

## Trabajas en dos fases

**Fase A (empieza ya, sin núcleo):** solo biblioteca estándar, sin BD ni API.
1. `src/dawnarc/warehouse/geometry.py`: `WarehouseLayout` y `shortest_distance` (§5). Prueba contra Dijkstra.
2. `src/dawnarc/routing/`: tipos, utilidades, `baseline`, `return_`, `s_shape`, `two_sided`, `midpoint`, `largest_gap`, `combined`, registro `HEURISTICS`, `validate_route`, `compute_route`, `compute_baseline`, `compare_heuristics` (§6, §7). El ejemplo del §8 reproduce las seis distancias exactas. Propiedades 1–7 del §16.2 con hypothesis; el oráculo de fuerza bruta va en `tests/routing/brute_force.py` (solo en tests).
3. `src/dawnarc/warehouse/allocation.py` (§9) y sus pruebas.
4. `mypy --strict src/dawnarc/routing src/dawnarc/warehouse/geometry.py` limpio; cobertura ≥ 90 % (bloque A de la especificación); test `@pytest.mark.slow` de 80 líneas en < 100 ms (layout 10 × 30).
5. Commit en tu rama.

**Fase B (cuando exista la etiqueta `nucleo`):** compruébalo con `git tag -l nucleo`. Si aún no existe, escribe en tu sección de `NOTAS_COORDINACION.md` «Fase A lista, espero al núcleo», haz commit y espera: el senior te avisará. Cuando exista: `git merge nucleo`, y entonces:
6. `warehouse/service.py`: sustituye los *stubs* de `check_availability` y `create_picking_route` (firmas exactas de §7.1); comparar, recalcular, anular (llama a `orders.service.mark_route_cancelled`), confirmar parada y, en la **última**, en una sola transacción: un `stock_movements` `SALIDA_PEDIDO` por parada e ítem, descuento de `inventory` y `orders.service.mark_prepared()`. Movimientos manuales `ENTRADA`/`AJUSTE` sin bajar de 0 (`409 STOCK_INSUFICIENTE`).
7. `warehouse/router.py` y `warehouse/schemas.py`: tabla B de la especificación, con permisos (`require(...)` de `dawnarc/auth.py`; añade tus acciones en el bloque `# --- Almacén ---`) y errores en español (`DomainError` de `dawnarc/errors.py`). Sin ningún `DELETE` (`405`).
8. Vistas `static/panel/views/stock.js`, `views/route.js`, `views/mobile.js` y `static/panel/map.js` (bloque C y §13). Usan **solo** `api()`, `registerView()`, `navigate()`, `currentUser()`, `toast()`, `statusBadge()`, `el()` (§7.3) y las clases de la guía de estilo §8. El plano: paradas pendientes en `--muted`, recogidas en `--teal`, recorrido en `--accent`. `#/m/:id` legible a 360 px, botones ≥ 48 px. `#/m` lista las rutas `GENERADA`/`EN_CURSO` del usuario actual. Enlace «Abrir en el móvil» en `#/routes/:id` (sin QR).
9. Mientras Pedidos no esté integrado, `mark_prepared` y `mark_route_cancelled` son *stubs*: en tus pruebas, simúlalos con `monkeypatch` y crea pedidos `CONFIRMADO` directamente en la BD.

- **Archivos que son tuyos:** `src/dawnarc/routing/`, `src/dawnarc/warehouse/` (salvo `__init__.py`, que ya existe), `src/dawnarc/static/panel/views/stock.js`, `views/route.js`, `views/mobile.js`, `src/dawnarc/static/panel/map.js`, `tests/routing/`, `tests/warehouse/`, y los bloques `# --- Almacén ---` de `models.py` (solo **añadir** columnas, anotándolo) y de `auth.py`. Tu sección de `NOTAS_COORDINACION.md`. Todo lo demás es de solo lectura.
- **Contratos que cumples:** `check_availability` y `create_picking_route` (§7.1). **Que usas:** `mark_prepared`, `mark_route_cancelled` (§7.1), contrato del panel (§7.3), `DomainError`, `current_user`, `require`, `get_session` del núcleo.
- **Fuera de este encargo:** pedidos, integración con Hermes, resumen, seed (lo hace el núcleo), estilos o shell del panel (Web), CLI (§15), Docker. Si te falta una clase CSS o algo del núcleo, pídelo en tu sección de `NOTAS_COORDINACION.md`.
- **Criterios de aceptación:**
  - `.venv/bin/python -m pytest tests/routing tests/warehouse` en verde (seis distancias del §8, propiedades 1–7, Dijkstra, asignación, servicio, API con permisos, escaneo incorrecto, parada fuera de orden, `405` en `DELETE`, stock descontado y movimientos creados al completar, anular → pedido `CONFIRMADO` vía el contrato).
  - Cobertura ≥ 90 % en `routing` y `allocation`; `mypy --strict` limpio en `routing` y `geometry`; `ruff check` y `ruff format --check` limpios en tus archivos.
  - Con `make run` (tras la fase B), el flujo del §20 de la especificación (con un pedido `CONFIRMADO` del seed) funciona solo con el navegador.
- **Entorno:** en tu *worktree*, `ln -s ../dawnarc-demo-kit/.venv .venv` (ya tiene todas las dependencias; **no** instales el proyecto con `pip install -e`). Ejecuta las pruebas con `.venv/bin/python -m pytest ...`. Capturas de pantalla, si las necesitas: `firefox --headless --no-remote --profile "$(mktemp -d)" --window-size=360,800 --screenshot /tmp/x.png URL`.
- **Rama y worktree:** `trabajo/almacen` en `../wt-almacen`.
- **Al terminar:** commit en tu rama (mensaje en inglés) y en tu sección de `NOTAS_COORDINACION.md`: «01 almacén listo para revisar», lo que has dejado fuera y los riesgos.
