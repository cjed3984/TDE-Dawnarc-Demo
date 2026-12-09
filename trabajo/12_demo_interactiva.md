# 12 · Web: demo interactiva guionizada
- **Objetivo:** una página pública `/demo`, a la que se llega con el botón «Demo interactiva» de la landing, que reproduce en unos 2 minutos el flujo completo del producto. A la izquierda va un móvil (chat del cliente y, después, la app del mozo); a la derecha, el panel. Arriba, un esquema de componentes que ilumina la pieza que actúa. Es un **decorado guionizado**: no hace login, no llama a la API y no toca datos.
- **Lee antes:** CLAUDE.md §2, §7.3 y §9; `docs/guion_demo.md`; `docs/guia_estilo.md`; `marca/`. Haz `git merge main` antes de empezar.
- **Archivos que son tuyos:** `static/demo/` (nuevo: `index.html`, `demo.js`, `demo.css`), `static/landing/`, `static/img/`. En `main.py`, **solo** la ruta `GET /demo` (copia la de `/login`), y su prueba en `tests/test_platform.py`. `static/panel/*` es de solo lectura: impórtalo (`styles.css`, `ui.js`, `map.js`, `theme.js`), no lo cambies; si te falta algo, pídelo en NOTAS.

## Qué hacer

1. **Pantalla de carga falsa (obligatoria).** Al abrir `/demo`, una pantalla con el logo, una barra de progreso de unos 2 s («Preparando la simulación…») y el aviso bien visible: «Esto es una **simulación** con **datos ficticios**: ningún pedido, cliente ni producto es real y no se conecta al sistema en vivo». Al acabar la barra aparece el botón «Ver la demo». La demo no empieza sola, para dar tiempo a leer el aviso.
2. **Escenario:**
   - **Izquierda:** un marco de teléfono con un chat de aspecto tipo WhatsApp (burbujas, hora, doble *check*, «escribiendo…»). **Sin** el logo ni el nombre de WhatsApp: la cabecera es «DawnArc Pedidos».
   - **Derecha:** el panel recreado con las clases reales de `styles.css` y el plano dibujado con `map.js`, con datos fijos dentro de `demo.js`.
   - **Arriba:** el esquema Cliente → Agente IA (Hermes) → API DawnArc → Pedidos → Almacén → App del mozo, con la pieza activa resaltada.
   - **Abajo:** el subtítulo de la escena (qué pasa y por qué), en una región `aria-live="polite"`.
3. **Guion.** Es una lista de escenas en `demo.js`; cada una dice qué hace el teléfono, qué hace el panel, qué se ilumina y qué dice el subtítulo.

   | # | Teléfono | Panel | Se ilumina |
   |---|---|---|---|
   | 1 | Pantalla de bloqueo, 8:00 | Resumen con los KPIs de Antonio | — |
   | 2 | El Bar La Esquina escribe «Hola, soy del Bar La Esquina, mándame 3 cajas de agua y 2 de cerveza rubia» | — | Cliente |
   | 3 | «escribiendo…» y una etiqueta discreta «consultando catálogo · registrando pedido» | — | Agente IA → API |
   | 4 | El bot contesta con la referencia y «Confirmado» | Aviso de pedido nuevo; la tarjeta aparece resaltada en la columna «Confirmado» | API → Pedidos |
   | 5 | Otro bar pide «2 de birra de la buena» | Esa tarjeta cae en «En revisión» con el motivo «No reconozco "birra de la buena"» | Pedidos (persona) |
   | 6 | — | Se abre el detalle del primer pedido, se pulsa «Generar ruta», el plano dibuja la ruta y se compara con el recorrido ingenuo («−N % de distancia») | Pedidos → Almacén |
   | 7 | **El teléfono pasa a ser el del mozo**: «Empezar ruta» y las paradas se van marcando | El punto avanza por el plano parada a parada | App del mozo |
   | 8 | «Ruta completada» | Inventario: el stock de esos productos baja; el pedido pasa a «Preparado, pendiente de salir» | Almacén |
   | 9 | **Vuelve el chat**: «¿cómo va mi pedido?» → «Preparado, pendiente de salir» | — | Cliente ↔ Agente IA |

   - Usa nombres, referencias, productos y ubicaciones coherentes con `seed.py`; todos son ficticios.
   - Calcula el **−N %** una vez con `dawnarc.routing` sobre esos datos y déjalo fijo, con un comentario que diga de dónde sale.
   - Al hacer clic en el panel, los menús y el detalle se abren y se cierran de forma visible.
4. **Final.** Un cierre que recuerda otra vez que era una simulación con datos ficticios, con tres botones: «Entra al panel» (`/login`), «Escribe al bot de Telegram» (`https://t.me/<telegram_bot>` de `/api/public/config`; si no llega, no se muestra) y «Volver a verla». Este `fetch` es el **único** permitido, y solo en el cierre.
5. **Controles:** reproducir/pausa, anterior y siguiente, puntos de progreso (que se pueden pulsar) y flechas ←/→ y espacio. Ir hacia atrás debe dejar cada escena igual que si se hubiera llegado avanzando: cada escena **pinta su estado completo**, sin depender de la anterior.
6. **Accesibilidad:**
   - Con `prefers-reduced-motion`, sin animaciones y sin avance automático.
   - Todo se maneja con el teclado y el foco se ve.
   - Contraste AA en el tema claro y en el oscuro (`theme.js`).
   - Por debajo de 900 px, el teléfono va encima y el panel debajo.
7. **Landing:** el botón «Demo interactiva» va junto a las llamadas a la acción que ya hay en la cabecera de la landing.
8. **Pie obligatorio** (§9): «DawnArc es una empresa ficticia · Proyecto académico TDE · UMA 2026 · Datos de demostración».

## Fuera de este encargo
Conectar con la API o el panel reales, sonidos, vídeo, librerías o CDN, traducciones y cambios en el panel.

## Criterios de aceptación
- `make test` y `make lint` en verde.
- Prueba nueva en `test_platform.py`: `/demo` devuelve 200 sin sesión, con las cuentas de acceso configuradas.
- `demo.js` solo hace un `fetch`, el de `/api/public/config`, y solo en el cierre.
- Capturas de: la pantalla de carga, las escenas 4, 6 y 7, y el cierre, en escritorio y a 360 px, en tema claro y oscuro.
- Recorrido completo con el teclado hacia delante y hacia atrás, sin estados rotos.

- **Rama y worktree:** `trabajo/web` en `../wt-web`.
- **Al terminar:** `git add` y una línea en NOTAS (el commit firmado lo hace el senior).
