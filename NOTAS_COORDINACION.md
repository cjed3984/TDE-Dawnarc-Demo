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

## Estado

| Trabajo | Agente | Rama | Estado |
|---|---|---|---|
| 00 núcleo | senior | `main` | en curso |
| 01 almacén | `almacen` (Sonnet) | `trabajo/almacen` | en curso |
| 02 web | `web` (Sonnet) | `trabajo/web` | en curso |
| 03 pedidos | `pedidos` (Sonnet) | `trabajo/pedidos` | espera a `nucleo` |

## Almacén

(notas del agente de almacén)



## Web

- Fase A lista, espero al núcleo (`nucleo` aún no existe). Landing revisada en Firefox a 360, 768 y 1440 px (~93 kB).
- DECISIÓN: la foto de Hermes no se copia (la landing no la usa y pesa 835 kB).
- DECISIÓN: `og:image` es una ruta relativa porque aún no hay dominio; algunos previsualizadores exigen URL absoluta.
- Sin comprobar: Chrome, animaciones en movimiento (capturas con `prefers-reduced-motion`) y el vídeo (no hay `anuncio.mp4`; tampoco subtítulos).



## Pedidos

(notas del agente de pedidos)



