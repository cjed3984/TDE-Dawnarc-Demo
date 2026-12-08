# 11 · Web: Telegram en la landing y menú de altas
- **Objetivo:** que la landing presente el canal de pedidos como «WhatsApp y Telegram» y que su botón de prueba abra el bot de Telegram de la demo; y que el panel tenga en el menú la entrada de altas de clientes.
- **Lee antes:** CLAUDE.md §7.3, NOTAS D-24, `docs/contrato_hermes.md` §7 (para entender qué son las altas). Haz `git merge main` antes de empezar.
- **Archivos que son tuyos:** `static/landing/`, `static/panel/index.html`, `app.js`, `ui.js`, `styles.css`, `static/img/`.
- **Contratos que usas:** `GET /api/public/config` ahora devuelve `{"telegram_bot": "dawnarc_orders_bot"}` (sin `@`; ya no existe `whatsapp_number`).
- **Qué hacer:**
  1. **Landing:** donde hoy se habla del agente de WhatsApp, que diga que los pedidos llegan por **WhatsApp y Telegram** (el producto admite los dos). El botón de prueba abre `https://t.me/<telegram_bot>` (texto tipo «Pruébalo en Telegram» y el `@` visible). Sin enlaces `wa.me`: en la demo no hay número de WhatsApp. Explica en una frase que la primera vez el bot pide los datos del negocio y el equipo los verifica antes de aceptar pedidos («nadie puede pedir en tu nombre»). Si `telegram_bot` no llega, no se muestra el botón.
  2. **Panel:** entrada de menú «Altas» → `#/registrations` con `data-can="registrations.view"` (junto a Pedidos), y su título en el mapa de títulos de `app.js`. La vista la hace el agente de pedidos (`views/registrations.js`); añade su `import` en `index.html`/`main.js` donde importas las demás.
  3. Revisa que ningún texto de la landing ni del panel diga que la demo va «por WhatsApp» cuando se refiere a la demo en vivo.
- **Fuera de este encargo:** la vista de altas en sí, la API, el *plugin* de Hermes.
- **Criterios de aceptación:** `make test` y `make lint` en verde; capturas de la landing (claro y oscuro, 360 px y escritorio) y del menú como Antonio, Luis y Visitante. Hasta que llegue `views/registrations.js`, el import puede romper la carga: coordina con el senior (puedes dejar el import comentado con `// DECISIÓN:` y lo activo al integrar).
- **Rama y worktree:** `trabajo/web` en `../wt-web`.
- **Al terminar:** `git add` y una línea en NOTAS (el commit firmado lo hace el senior).
