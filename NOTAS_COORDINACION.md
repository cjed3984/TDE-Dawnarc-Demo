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
- D-15 · Docker: el contenedor corre con `DAWNARC_UID` (por defecto 1000) para poder escribir en `./data` del host.

## Estado

| Trabajo | Agente | Rama | Estado |
|---|---|---|---|
| 00 núcleo | senior | `main` | hecho (etiqueta `nucleo`) |
| 01 almacén | `almacen` (Sonnet) | `trabajo/almacen` | en curso |
| 02 web | `web` (Sonnet) | `trabajo/web` | en curso |
| 03 pedidos | `pedidos` (Sonnet) | `trabajo/pedidos` | en curso |

## Almacén

(notas del agente de almacén)



## Web

- **02 web listo para revisar** (fases A y B). Landing (~93 kB) y panel revisados en Firefox; `make test` en verde.
- Para Pedidos y Almacén: `render` recibe un `div` nuevo en cada visita (una respuesta tardía no pinta sobre otra vista); `render` debe devolver el *cleanup* de forma síncrona (no `async`), o el *polling* no se parará. Catálogo en `#/design`. Las tablas anchas, dentro de `.card`. `toast` no apila mensajes idénticos.
- Para Almacén: `index.html` no importa `map.js` (aún no existe); impórtalo desde tus vistas.
- DECISIÓN: sin `confirmDialog` (nadie lo usa; `confirm()` nativo es accesible). Si hace falta, pedidlo aquí.
- DECISIÓN: para cumplir AA, `--muted`, el botón primario y los fondos de pills van algo más oscuros que en la guía §2.2, y `.chat-bubble` usa texto oscuro también en modo oscuro.
- DECISIÓN: la foto de Hermes no se copia (la landing no la usa y pesa 835 kB).
- DECISIÓN: `og:image` es una ruta relativa porque aún no hay dominio; algunos previsualizadores exigen URL absoluta.
- Sin comprobar: Chrome, animaciones en movimiento (capturas con `prefers-reduced-motion`) y el vídeo (no hay `anuncio.mp4`; tampoco subtítulos).



## Pedidos

(notas del agente de pedidos)



