# 06 · Vistas de pedidos según permisos
- **Objetivo:** que el Visitante vea el resumen, el tablero y el detalle de los pedidos (cómo llegan y cómo avanzan) sin ningún botón ni formulario que no pueda usar.
- **Lee antes:** CLAUDE.md §7.3 (`can()` nuevo) y §9, `NOTAS_COORDINACION.md` D-19.
- **Archivos que son tuyos:** `views/orders.js`, `views/dashboard.js`, `tests/orders/`.
- **Qué hacer:** sustituye `canManage` y cualquier comprobación de rol por `can("orders.create" | "orders.review" | "orders.update_status" | "routes.generate" | "routes.compare")`. Con el Visitante: sin «Nuevo pedido», sin editar líneas, sin cambiar estado ni generar rutas; el resto igual, con el *polling* y el resalte de pedidos nuevos. El mozo ya no ve pedidos (la API le da 403): no hace falta tratarlo en tus vistas, el menú lo redirige.
- **Fuera de este encargo:** menú y router (web), almacén, backend de pedidos (salvo pruebas), Telegram.
- **Criterios de aceptación:** `make test` en verde; capturas del tablero y de un detalle en revisión como Visitante (usuario 7) sin botones de acción.
- **Rama y worktree:** `trabajo/pedidos` en `../wt-pedidos` (haz `git merge main` primero).
- **Al terminar:** commit en tu rama (sin push) y una línea en tu sección de `NOTAS_COORDINACION.md`.
