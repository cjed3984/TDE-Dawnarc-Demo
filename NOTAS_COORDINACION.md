# Notas de coordinación

Decisiones, cambios de contrato y estado de cada trabajo. Cada agente escribe **solo en su sección** (así las fusiones no chocan).

## Senior · decisiones

- D-01 · Alcance completo (Blas, 7 dic): no se recorta nada de `docs/`.
- D-02 · Anular ruta devuelve el pedido a `CONFIRMADO` con `orders.service.mark_route_cancelled()` (nuevo contrato en `CLAUDE.md` §7.1).
- D-03 · `GET /api/integration/orders?phone=&limit=` es obligatorio (paso 6 del guion).
- D-04 · `coverage` añadido como dependencia de desarrollo para medir el 90 % de `routing` y `allocation`.
- D-05 · `#/m` (sin id) lista las rutas activas del operario actual.
- D-06 · La landing no tiene *stub* del núcleo: la hace Web desde el principio.
- D-07 · Entorno: un solo `.venv` en la carpeta principal **solo con dependencias** (sin instalar el proyecto). Cada *worktree* enlaza `ln -s ../dawnarc-demo-kit/.venv .venv`; pytest usa `pythonpath = ["src", "."]`, así cada *worktree* prueba su propio código.
- D-08 · Hermes con `product_code` válido y sin `confidence` → se toma 1.0.
- D-09 · `get_session` no hace commit: cada endpoint que escribe llama a `session.commit()`; si algo falla, se deshace todo (así «misma transacción» es literal).
- D-10 · Fechas con `UTCDateTime` (SQLite no guarda zona): se devuelven siempre con `tzinfo=UTC`. «Hoy» en el resumen = día UTC.
- D-11 · Usuarios con nombre corto (`Antonio`) y rol aparte; el selector muestra «Antonio (Gerente)». `order_events.actor` = nombre corto, `hermes` o `sistema`.
- D-12 · Columnas extra del núcleo: `stock_movements.note` (el POST de movimientos lleva `note?`) y `picking_routes.created_by`.
- D-13 · Si la BD está vacía al arrancar, la app ejecuta el seed sola (primer arranque en Docker).
- D-14 · El seed recibe `now` (los pedidos son «de hoy y ayer»); el test de reproducibilidad fija `now`. Las rutas de los pedidos ya preparados se crean al integrar (marca `INTEGRACIÓN (senior)` en `seed.py`).
- D-16 · Revisión (ponytail-review sobre main): la confirmación (automática y manual) descuenta lo prometido a otros pedidos `CONFIRMADO` sin ruta; `check_availability` no cambia de contrato. Recalcular solo en `GENERADA` (`409 RUTA_EN_CURSO`; en curso: anular y generar otra). Las pruebas de pedidos usan el `check_availability` real (sin *stubs*).
- D-17 · Pruebas en navegador del senior con Firefox por Marionette (cliente propio en el *scratchpad*, fuera del repo): guion completo con clics, de la llegada del pedido al stock descontado.
- D-19 · Permisos (8 dic 2026): rol `VISITANTE` (usuario 7 del seed). Caddy con dos cuentas: equipo (`DAWNARC_PANEL_*`, elige usuario) y visita (`DAWNARC_VISITOR_*`, siempre Visitante, solo lectura); Caddy fija `X-Panel-Account` y `auth.current_user` lo respeta. `/api/users` incluye `permissions`; `app.js` exporta `can(action)`. El mozo ya no ve pedidos (`orders.view` = STAFF + VISITANTE); nueva acción `stock.view`. Encargos 04 (almacén), 05 (web), 06 (pedidos).
- D-29 · El aviso de alta despierta al agente (8 dic 2026, Blas): el aviso directo dejaba al modelo con el «PENDIENTE» antiguo en su contexto y rechazó un pedido de un cliente ya aprobado. Ahora el *plugin* mete el aviso en la conversación (`ctx.inject_message`, con `allow_gateway_injection` para `dawnarc`) y el agente contesta tras comprobar con `dawnarc_my_account`; mensaje directo solo si Hermes no lo acepta. Las herramientas piden comprobar el estado en cada mensaje mientras no esté verificado.
- D-28 · Comandos del bot público (8 dic 2026, Blas): el perfil `comercial` no tenía `allow_admin_from` y Hermes, sin esa lista, trata a todos como administradores (cualquiera podía ejecutar cualquier comando). Ahora solo la cuenta de Blas es administradora; el resto, `/help` y `/whoami`, y el menú de Telegram solo enseña `/help`. Copia previa: `config.yaml.antes-comandos`.
- D-27 · Avisos de alta (8 dic 2026, Blas): al aprobar o rechazar, la app guarda un aviso en la tabla nueva `telegram_notifications`; el *plugin* los recoge cada 15 s desde un hilo de la pasarela (al registrar no hay bucle asyncio, así que `ctx.spawn_task` no sirve) y los envía por la API de Telegram con `TELEGRAM_BOT_TOKEN` del perfil (la app sigue sin salida a internet). Hermes no tiene API pública de envío proactivo (`platform_handler`, que sugirió, no existe). Cambia CLAUDE.md §10 (notificaciones activas) solo para esto. La respuesta a `SIN_ALTA`/`RECHAZADA` lleva una plantilla para responder en un solo mensaje. El *plugin* lee los secretos con `agent.secret_scope.get_secret` (la pasarela es multiperfil).
- D-26 · Instalación del *plugin* en Hermes (8 dic 2026, Blas): copia en `~/.hermes/plugins/dawnarc` y enlace simbólico en `profiles/comercial/plugins/dawnarc`. El README del *plugin* es la documentación para los agentes de Hermes. El `SOUL.md` y la memoria del perfil `comercial` los escribe el propio Hermes en su formato (la memoria solo con la función del bot y sus herramientas, nunca datos de clientes).
- D-25 · Privacidad: la cuenta de visita (contraseña pública en clase) ve las altas y los pedidos con los datos personales como «oculto» (teléfono, ID y nombre de Telegram, CIF, dirección, contacto): las altas por Telegram pueden ser de personas reales. Encargos 10 y 11 fusionados.
- D-24 · **Telegram con altas verificadas** (8 dic 2026, decidido con Blas). Canal de la demo: bot `@dawnarc_orders_bot` (perfil `comercial` de Hermes); el producto dice «WhatsApp y Telegram». La primera vez el cliente rellena un formulario (negocio, CIF ficticio, dirección y ciudad, contacto, teléfono); lo aprueban, asocian o rechazan el gerente o el encargado en `#/registrations`. La identidad la pone el *plugin* (`X-Telegram-User-Id` desde la sesión), nunca el modelo. Tabla nueva `registrations` (no se tocan tablas existentes: la BD del VPS sigue valiendo), `OrderSource.TELEGRAM`, acciones `registrations.view|review`, `DAWNARC_TELEGRAM_BOT` sustituye a `DAWNARC_WHATSAPP_NUMBER`. Contrato: `docs/contrato_hermes.md` §7. El senior instala el *plugin* y restringe el perfil (autorizado por Blas). Encargos 10 (pedidos) y 11 (web).
- D-23 · Encargos 08 (login) y 09 (empezar ruta, explicación de heurísticas) fusionados y desplegados (8 dic 2026). En el VPS las cuentas usan hash scrypt y hay `DAWNARC_SESSION_SECRET`.
- D-22 · Inicio de sesión propio (8 dic 2026): fuera el `basic_auth` de Caddy (ventana del navegador). `dawnarc/sessions.py`: `/api/login|logout|session`, cookie firmada con el hash de la contraseña dentro (cambiarla cierra sesiones), scrypt (`dawnarc/passwords.py`, `scripts/hash_password.py`), 5 fallos/IP/10 min. Ya no existe `X-Panel-Account`. Página `/login` y «Salir»: encargo 08 (web). Simulador renombrado «Picking guiado» (`#/picking`), sin «Anterior».
- D-21 · Encargos 04-06 fusionados y desplegados (8 dic 2026). En el VPS: `demo` es la cuenta de visita y `equipo` la del equipo (contraseña en `/root/dawnarc-panel.txt`; se cambia con `sudo scripts/cambiar_acceso.sh equipo|visita`). Usuario Visitante añadido a la BD existente sin reiniciarla.
- D-20 · **En espera: Telegram y alta verificada con Hermes.** Bot `@dawnarc_orders_bot` = perfil `comercial` de Hermes v0.23.6. Diseño acordado con Hermes y comprobado en su código: *plugin* propio con herramientas `dawnarc_*` sin parámetro de identidad; el ID sale de `get_session_env("HERMES_SESSION_ACTOR_ID")` (`gateway/session_context.py`, fijado en `gateway/run.py:3758`) y va a la API en `X-Telegram-User-Id` con la clave; falla cerrado si no es chat privado de Telegram. El perfil, en Telegram, solo con el *toolset* `dawnarc` (`platform_toolsets`), sin terminal, archivos, web, subagentes, conector móvil ni memoria (la memoria es común a todos los clientes del perfil); la adaptación por cliente la da nuestra API (historial, sugerencias, notas). Pendiente de Blas: quién instala el *plugin*, WhatsApp frente a Telegram en el producto, campos del formulario y quién verifica altas.
- D-18 · Despliegue (8 dic 2026): VPS Debian 13 sin WordPress (solo Hermes). SSH solo con clave y sin root, ufw (22 limitado, 80, 443), actualizaciones automáticas, Docker oficial con `no-new-privileges`. Demo en `/srv/dawnarc` (código de root), usuarios de sistema `dawnarc` (901) y `dawnarc-caddy` (902), dominio `62.83.175.55.sslip.io` con certificado de Let's Encrypt. La app solo en red interna sin salida; Caddy publica `127.0.0.1:8000` solo con la API de Hermes. CSP sin scripts en línea (`theme.js`, `main.js`). Modelo completo en `docs/instalacion_y_despliegue.md` §4.
- D-15 · Docker: el contenedor corre con `DAWNARC_UID` (por defecto 1000) para poder escribir en `./data` del host.

## Estado

| Trabajo | Agente | Rama | Estado |
|---|---|---|---|
| 00 núcleo | senior | `main` | hecho (etiqueta `nucleo`) |
| 01 almacén | `almacen` (Sonnet) | `trabajo/almacen` | fusionado |
| 02 web | `web` (Sonnet) | `trabajo/web` | fusionado |
| 03 pedidos | `pedidos` (Sonnet) | `trabajo/pedidos` | fusionado |

## Almacén

- **01 almacén listo para revisar** (fases A y B). Geometría, heurísticas, asignación, servicio, API `/api/warehouse/...` y vistas `#/stock`, `#/routes/:id`, `#/m`, `#/m/:id` y `map.js`. Sin columnas nuevas en `models.py` ni acciones nuevas en `auth.py`. Ningún `NotImplementedError` propio.
- Probado en Firefox (con `mark_prepared`/`mark_route_cancelled` simulados) con el panel provisional y con el de `trabajo/web` (commit `e97c453`): ruta de 12 paradas, comparar, recalcular, móvil a 360 px, escaneo erróneo, stock descontado, entrada manual. Anular solo está probado por API.
- **Para Pedidos** · respuestas que consume el detalle del pedido:
  - `POST /api/warehouse/orders/{id}/compare` → `{order_id, reference, baseline_distance, results: [{heuristic, name, distance, improvement_pct}], shortages: [{line_id, product_id, product_name, requested, available}]}` (`results` ya viene ordenado por distancia).
  - `POST /api/warehouse/orders/{id}/routes` con `{heuristic?, assigned_user_id?}` → `201` y el detalle de la ruta; el id es **`id`** (no `route_id`).
  - `GET /api/heuristics` → `[{key, name, description}]`; `GET /api/warehouse/products?q=` → `[{id, code, name, unit, min_stock, stock, below_min, locations}]` (vale como buscador de productos).
  - `create_picking_route` cambia el pedido a `EN_PREPARACION` y crea su `order_events` (no hay función de Pedidos para eso).
  - `warehouse.service` importa `orders.service` dentro de las funciones, así que Pedidos puede importar `check_availability` arriba sin ciclo.
- **Para integrar (seed):** `create_picking_route(session, order_id, user_id, assigned_user_id=...)` y `confirm_stop(session, route_id, seq, scanned_code, user)`; ninguna hace commit. Completar una ruta descuenta stock.
- `DECISIÓN`: las rutas activas **reservan** stock (`check_availability` y la asignación lo restan). El stock real baja solo al completar.
- `DECISIÓN`: si no hay stock de ninguna línea no se crea la ruta (`409 SIN_STOCK`). Si al completar falta stock (ajuste manual de por medio), `409 STOCK_INSUFICIENTE` y no cambia nada.
- `DECISIÓN`: recalcular sin `heuristic` usa la de por defecto y conserva el operario. No se puede reasignar una ruta (anular y generar otra).
- `DECISIÓN`: el parámetro `locations` de `allocate()` es `{location_id: (aisle, position)}`.
- No hecho: QR, `docs/heuristics.md` (la variante de dos lados está documentada en `routing/two_sided.py`), control de `locations.capacity` en las entradas, CLI.
- **Senior:** pruebas de almacén adaptadas a `main` (con el servicio de pedidos real; cuentan solo lo del pedido de prueba). `pytest` completo en verde (99) tras fusionar `9a1bdea`. Solo he cambiado `tests/warehouse/test_api.py` y esta sección. Listo para revisar.
- **Pulido visual listo para revisar (sin push):** a 360 px caben ya las tablas de inventario, movimientos y paradas (menos columnas) y «Solo bajo mínimo» es un botón grande; solo toqué `views/stock.js` y `views/route.js`.
  - Para **Web** (menor): a 360 px el selector de usuario corta «Luis (Mozo de almacén)».
  - Para el **senior**: `firefox` por Marionette no baja de 500 px de ancho; para ver 360 px de verdad hay que cargar el panel en un `iframe` de 360 px.
- **04 picking guiado listo para revisar** (sin push). `#/m/:id` con plano, parada actual resaltada y escaneo simulado; «Mis rutas» (activas primero; STAFF ve las activas de todos); `can()` en las vistas; productos, ubicaciones y movimientos piden `stock.view`.
  - ⚠️ **Senior, falta una línea en `auth.py` (fuera de mi encargo):** `"routes.view_all": WATCHERS`. Sin ella el Visitante recibe 403 en `#/routes/:id` y `#/m/:id` y ve «Mis rutas» vacía. Solo da lectura: confirmar, generar y anular tienen su propia acción. Las capturas de Visitante están hechas con ese cambio simulado en memoria.
  - Con el Visitante quedan los enlaces «Abrir en el móvil», «Ver pedido» y «Ver ruta» (navegación, no acciones).
- **07 simulador listo para revisar** (preparado con `git add`, sin commit). `#/simulator[/:id]`, heurística `best` («La mejor»; la ruta real guarda la ganadora), `POST /api/warehouse/orders/{id}/preview` y `GET /api/warehouse/simulator/orders` (nuevo: el mozo no puede leer `/api/orders`; a él no se le manda el nombre del cliente). La vista se importa en `main.js` (ya no en `index.html`). «Comparar» devuelve ahora 6 filas.
- **09 empezar ruta y heurísticas listo para revisar** (preparado con `git add`). `POST /api/warehouse/routes/{id}/start`; el detalle de ruta trae `waypoint_index` por parada y `preview` trae `comparison` con «La mejor». Sin `order_events` (el pedido no cambia de estado).
  - **Senior:** `docs/guion_demo.md` paso 5 necesita «pulsar **Empezar ruta**» antes de escanear. Una ruta empezada ya no se puede recalcular (D-16), aunque no haya paradas recogidas.

## Web

- **Senior: 12 demo interactiva preparada con `git add`, sin commit.** `/demo` (`static/demo/`, ruta `GET /demo` en `main.py` y su prueba en `test_platform.py`) y botón «Demo interactiva» en la landing. `demo.js` solo hace un `fetch` (`/api/public/config`), en el cierre; no usa la API ni la sesión.
- DECISIÓN: con las dos líneas del Bar La Esquina el recorrido ingenuo coincide con el optimizado (68,0 m, 0 %), así que el «−N %» sale del pedido sembrado de Restaurante El Faro (12 paradas: 260,8 m → 149,6 m, −43 %), que el guion ya usa para «Comparar heurísticas». Valores fijos, con comentario de origen.
- Las escenas se pintan enteras (hacia atrás sale igual que hacia delante: comprobado en las 10). Sin cambios en `static/panel/*`.
- **`make test` falla 1 prueba que no es de esta rama:** `tests/orders/test_orders_api.py::test_dashboard` (`orders_today == 5` da 6). Parece depender de la fecha (hoy, 9 dic, es el día de `SEED_NOW`); antes pasaba. Es de Pedidos o del núcleo.
- Sin comprobar: `prefers-reduced-motion` (Firefox headless no aplicó la preferencia; el código lo trata sin autoavance y con el botón de pausa desactivado), Chrome y un móvil real.
- **Senior: 11 Telegram (web) preparado con `git add`, sin commit.** Landing con «WhatsApp y Telegram» y botón al bot; menú «Altas»; `make test` y `make lint` en verde.
- DECISIÓN: el `import` de `views/registrations.js` queda comentado en `main.js`; **actívalo al integrar el 10** (hasta entonces «Altas» dice «Esta página no existe»).
- La landing solo tiene tema oscuro (synthwave): no hay captura «en claro».
- Para Pedidos (`views/orders.js`): el estado vacío del tablero aún dice «Escribe al WhatsApp de la demo» y el aviso de pedido nuevo solo salta con `source === "WHATSAPP"`.
- **Senior: 08 login (parte web) preparado con `git add`, sin commit.** `static/login/` (usa `/static/panel/styles.css` y `theme.js`, que son públicos), «Salir» y redirección ante `401 NO_AUTENTICADO`. Fusionado `main` (155645b) y probado en Firefox con el backend real (equipo, visita, clave mala, `429`, «Salir», sesión borrada, `#hash`); 110 pruebas en verde.
- **Senior: 05 menú por rol y modo visita listo para revisar** (sin push). Probado en Firefox como Antonio, Luis, usuario 7 y cuenta de visita (cabecera `X-Panel-Account` simulada); `make test` en verde.
- DECISIÓN: `#/m/:id` y `#/routes/:id` piden `warehouse.view` (no `routes.confirm_stop`), para que «Abrir en el móvil» siga sirviendo a quien no confirma paradas; la API sigue mandando. El aviso de visita se muestra hasta pulsar «Entendido» (una vez por navegador).
- Sin comprobar: Chrome, móvil real, modo oscuro del aviso y la cuenta de visita detrás de Caddy.
- **Senior: pulido visual listo para revisar** (sin push). Revisado a 360, 768 y 1440 px en claro y oscuro. Cambios en `styles.css` (tablero entero a 1440; a 360, `summary` de 48 px, tablas más compactas con sombra si quedan columnas por deslizar) y en `app.js` (rol «Mozo», para que quepa en el selector).
- Para Almacén: a 360 px, `#/stock` no cabe entero («Mínimo», «Motivo» y «Usuario» quedan deslizando); si molesta, hay que quitar o apilar columnas en `views/stock.js`.
- Para Pedidos: el historial repite el autor («Recibido por Hermes · hermes»).
- **02 web listo para revisar** (fases A y B). Landing (~93 kB) y panel revisados en Firefox; `make test` en verde.
- Para Pedidos y Almacén: `render` recibe un `div` nuevo en cada visita (una respuesta tardía no pinta sobre otra vista); `render` debe devolver el *cleanup* de forma síncrona (no `async`), o el *polling* no se parará. Catálogo en `#/design`. Las tablas anchas, dentro de `.card`. `toast` no apila mensajes idénticos.
- Para Almacén: `index.html` no importa `map.js` (aún no existe); impórtalo desde tus vistas.
- DECISIÓN: sin `confirmDialog` (nadie lo usa; `confirm()` nativo es accesible). Si hace falta, pedidlo aquí.
- DECISIÓN: para cumplir AA, `--muted`, el botón primario y los fondos de pills van algo más oscuros que en la guía §2.2, y `.chat-bubble` usa texto oscuro también en modo oscuro.
- DECISIÓN: la foto de Hermes no se copia (la landing no la usa y pesa 835 kB).
- DECISIÓN: `og:image` es una ruta relativa porque aún no hay dominio; algunos previsualizadores exigen URL absoluta.
- Sin comprobar: Chrome, animaciones en movimiento (capturas con `prefers-reduced-motion`) y el vídeo (no hay `anuncio.mp4`; tampoco subtítulos).



## Pedidos

**03 pedidos listo para revisar** (7 dic). 59 pruebas en verde (núcleo incluido) y `ruff` limpio. Pasos 2, 3 y 6 del guion comprobados en Firefox con `simular_hermes.sh` y `check_availability` simulado.

Cambios fuera de lo evidente:
- **Columna nueva** `customers.verified` (bloque Pedidos de `models.py`): `False` en los clientes que da de alta Hermes, hasta que se les confirma un pedido. Así su segundo mensaje no se confirma solo. Una BD local anterior necesita `make reset-demo`.
- Endpoint extra `GET /api/products` (selector de producto). `auth.py` no ha cambiado.

Decisiones:
- El pedido manual entra en «En revisión» y se confirma con el botón.
- El % de confirmados solos es sobre todos los pedidos creados hoy, también los manuales.
- `external_id` repetido con otro teléfono → `422`, sin revelar el pedido.

Sin comprobar (para la integración):
- «Comparar heurísticas», «Generar ruta» y «Ver ruta» contra Almacén real (solo he leído su código: las formas coinciden).
- Aspecto con los estilos de Web (no se ha probado a 360 px ni en Chrome).
- El seed de las pruebas usa el 9 dic fijo; las pruebas de `since` y del resumen no dependen del reloj.

Riesgos:
- La confirmación automática no reserva stock: si `check_availability` no descuenta los pedidos confirmados sin ruta, dos pedidos pueden confirmarse sobre las mismas unidades.
- La referencia es «último id + 1»; ante un choque, la integración reintenta una vez.

**03 pedidos · pulido visual listo para revisar** (7 dic): revisadas `#/`, `#/orders` y el detalle a 360, 768 y 1440 px, claro y oscuro (Firefox). Arreglados el título del detalle, «Entregado»/«Cancelado» fuera de pantalla (ahora van bajo el tablero), el selector de producto estrecho y los toques < 48 px en móvil. Queda: a 360 px un nombre de producto muy largo no cabe entero en el campo. Para Web (no urge): `summary` no tiene clase de 48 px; le he puesto `padding` en línea.

**06 pedidos · permisos listo para revisar** (8 dic): las vistas usan `can(...)`; como Visitante (usuario 7) no hay botones ni formularios de acción, y el *polling* y el resalte siguen funcionando. **Decide el senior:** el Visitante no tiene `routes.view_all` (`warehouse/service.get_route` le da 403), así que le oculto «Ver ruta»; el encargo 04 espera que vea `#/routes/:id`. Si se le permite verla (almacén/`auth.py`), la condición de mi botón en `orders.js` debe aceptar ese permiso.

**10 pedidos · Telegram listo para revisar** (8 dic): API §7.1–§7.5, heurística, vista `#/registrations`, origen Telegram en tablero y detalle, seed, simulador y guion. 132 pruebas y `make lint` en verde; recorrido simulador → aprobar en el panel → pedido comprobado en el 8023.
- **Falta para integrar (web):** `import("./views/registrations.js")` en `main.js`, entrada de menú y título (sin él la cabecera dice «No encontrada»).
- **Fuera de mis archivos:** `tests/test_platform.py`, el recuento de pedidos del seed pasa de 8 a 11 (historial de Bar La Esquina, PED-0009…0011, con ruta y stock repuesto). El primer pedido nuevo es ahora PED-0012.
- **Decide el senior (privacidad):** `registrations.view` incluye al Visitante, que verá nombre de Telegram, ID, teléfono y dirección de quien pida el alta. Si en clase se da de alta gente real, son datos reales a la vista de la cuenta pública.
- En una BD ya sembrada (VPS) no aparecen el historial ni el alta de ejemplo hasta `reset-demo`, que además borra las altas aprobadas.
- §7.3: `external_id` admite 128 caracteres y con el prefijo `tg:<id>:` puede superar el `String(128)` del modelo; SQLite no lo limita, así que no lo he recortado.
