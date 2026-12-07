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

(notas del agente web)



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



