# 09 · «Empezar ruta» del mozo y explicación de las heurísticas
- **Objetivo:** (1) que el mozo empiece su ruta con un botón y el plano le marque el tramo hasta su siguiente parada, que avanza con cada escaneo; (2) que en la simulación cualquiera (también el Visitante) entienda cómo funciona cada heurística.
- **Lee antes:** tus encargos 04 y 07, NOTAS D-22, y `/tmp/claude-1001/picking-prototype/docs/heuristics.md` (textos y ejemplo).
- **Archivos que son tuyos:** `views/mobile.js`, `views/simulator.js`, `map.js`, `warehouse/service.py`, `warehouse/router.py`, `warehouse/schemas.py`, tu bloque de `styles.css`, `tests/warehouse/`.
- **Antes de tocar `views/simulator.js`** haz `git merge main`: en `main` la vista se llama ya «Picking guiado», va en `#/picking` y no tiene «Anterior». El senior te avisará cuando esté firmado en `main`; empieza por la parte 1 (`mobile.js`), que no choca.
- **Qué hacer:**
  1. **Mozo (`#/m/:id`)**:
     - Con la ruta `GENERADA`, en vez de la tarjeta de escaneo, un botón grande **«Empezar ruta»** y el plano con la ruta completa.
     - Al pulsarlo, `POST /api/warehouse/routes/{id}/start`: pasa a `EN_CURSO` (solo el mozo asignado o un encargado; mismo permiso que confirmar; idempotente si ya está en curso; `409` si está completada, anulada o recalculada). Con `order_events` si tu servicio los usa para el pedido.
     - Ya en curso, el plano resalta **el tramo actual** (desde el depósito o la última parada recogida hasta la parada pendiente), con lo recorrido en atenuado, y aparece la tarjeta de escaneo. Cada escaneo correcto pasa al tramo siguiente. Sin botón de volver atrás.
     - Si la primera confirmación llega sin «Empezar» (por ejemplo, desde otro dispositivo), se comporta igual que ahora.
     - Pruebas del endpoint: permisos, idempotencia y estados.
  2. **Simulación (`#/picking`)**:
     - Bajo el selector de heurística, **«¿Cómo funciona?»** con una explicación de 3 a 5 frases de la heurística elegida (de `docs/heuristics.md` del prototipo, adaptada; sin jerga sin explicar).
     - Con «La mejor», una tabla pequeña con la distancia de cada heurística y la ganadora destacada (usa la comparación que ya existe, sin guardar nada; el Visitante debe poder verla: si `compare` pide `routes.compare`, expón las distancias en la respuesta de `preview` para `best`).
- **Fuera de este encargo:** login, menú, pedidos, Telegram.
- **Criterios de aceptación:** `make test` y `make lint` en verde; capturas a 360 px de `#/m/:id` antes y después de «Empezar ruta» (Luis) y de `#/picking` con «La mejor» y la explicación (como Visitante, usuario 7).
- **Rama y worktree:** `trabajo/almacen` en `../wt-almacen`.
- **Al terminar:** `git add` y una línea en NOTAS (el commit firmado lo hace el senior).
