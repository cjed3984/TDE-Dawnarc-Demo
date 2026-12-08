# 05 · Menú y acceso por rol, modo visita
- **Objetivo:** que cada usuario vea solo sus pestañas y que la cuenta de visita se note: sin selector de usuario y con un aviso de «solo lectura».
- **Lee antes:** CLAUDE.md §7.3 (`can()` nuevo, ya está en `app.js`) y §9, `NOTAS_COORDINACION.md` D-19.
- **Archivos que son tuyos:** `index.html`, `app.js`, `ui.js`, `styles.css` (no toques el bloque `/* === almacén: picking guiado === */` si aparece), `views/design.js`, la landing.
- **Qué hacer:**
  1. Menú por permisos con `can()`: Resumen y Pedidos (`orders.view`), Inventario (`stock.view`), **Mis rutas** `#/m` (`routes.confirm_stop`). El mozo solo ve «Mis rutas».
  2. Guardia en el router: si el usuario no puede ver una vista, redirige a su inicio (`#/m` si solo tiene rutas; si no, `#/`) con un toast. Al cambiar de usuario en el selector, igual.
  3. Modo visita: si `/api/users` devuelve un único usuario con rol `VISITANTE`, oculta el selector y muestra un distintivo «Modo visita · solo lectura» en la cabecera y, una vez, una explicación corta (qué puede ver: los pedidos que llegan y cómo se preparan).
  4. Etiquetas de rol en el selector correctas (incluido Visitante, que en la cuenta del equipo también aparece).
- **Fuera de este encargo:** las vistas de pedidos y de almacén (otros agentes), backend, Telegram.
- **Criterios de aceptación:** `make test` en verde; capturas de la barra lateral como Antonio, Luis y Visitante (usuario 7), y de la redirección de Luis desde `#/orders`.
- **Rama y worktree:** `trabajo/web` en `../wt-web` (haz `git merge main` primero).
- **Al terminar:** commit en tu rama (sin push) y una línea en tu sección de `NOTAS_COORDINACION.md`.
