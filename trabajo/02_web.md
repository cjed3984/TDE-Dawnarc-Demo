# 02 · Web (landing y sistema de diseño del panel)

- **Objetivo:** la landing pública de DawnArc (synthwave) y el panel definitivo: shell, estilos con todas las clases de la guía, modo claro/oscuro y la página `#/design`, **sin cambiar las firmas** de `CLAUDE.md` §7.3.
- **Lee antes:** `CLAUDE.md` entero (sobre todo §7.3 y §9); **`docs/guia_estilo.md` completa**; `docs/modulos.md` §4; `docs/contexto/canvas.md`; mira `docs/contexto/mapa_empatia.png` y los archivos de `marca/`; `docs/guion_demo.md` paso 1.

## Trabajas en dos fases

**Fase A (empieza ya, sin núcleo):**
1. Copia `marca/fuentes/*.woff2` a `src/dawnarc/static/fonts/` y los logos, símbolo, favicons y foto de Hermes que uses a `src/dawnarc/static/img/`.
2. `src/dawnarc/static/landing/index.html`, `landing.css`, `landing.js`: todo lo de `docs/modulos.md` §4.1 y la guía §6. Rutas absolutas (`/static/landing/landing.css`, `/static/fonts/...`, `/static/img/...`): FastAPI servirá la landing en `/` y la carpeta `static/` en `/static`. Botón «Ver la demo» → `/panel/`. Botón «Pide por WhatsApp» → `https://wa.me/<número>` con el número de `GET /api/public/config` (`{"whatsapp_number": "34600000000" | null}`); si no hay número o falla la petición, el botón no se muestra. Sección de vídeo solo si existe `/static/img/anuncio.mp4` (compruébalo con una petición `HEAD`). Pie con el aviso de `CLAUDE.md` §9.
3. Vista previa sin servidor: `cd src/dawnarc && ../../.venv/bin/python -m http.server 8765` y abre `http://localhost:8765/static/landing/index.html`. Capturas a 360, 768 y 1440 px: `firefox --headless --no-remote --profile "$(mktemp -d)" --window-size=1440,900 --screenshot /tmp/landing-1440.png URL`. **Mira las capturas** y corrige lo que no se vea bien.
4. Commit en tu rama.

**Fase B (cuando exista la etiqueta `nucleo`):** compruébalo con `git tag -l nucleo`. Si aún no existe, escribe en tu sección de `NOTAS_COORDINACION.md` «Fase A lista, espero al núcleo», haz commit y espera: el senior te avisará. Cuando exista: `git merge nucleo` (el núcleo deja un panel *stub* funcional en `static/panel/`) y entonces:
5. `styles.css`: tokens de `marca/tokens.css` y **todas** las clases de la guía §8, en claro y oscuro (`data-theme` en `<html>`, recordado en `localStorage` con `try/catch`). Respeta `prefers-reduced-motion`.
6. `index.html` y `app.js`: estructura de la guía §7 (barra lateral oscura con símbolo, nombre y navegación Resumen/Pedidos/Inventario; cabecera con título de la vista, selector de usuario e interruptor de tema; contenido). Router por *hash* con parámetros y limpieza de la vista anterior (si `render` devuelve una función, se llama al salir), vista 404. En `#/m` y `#/m/:id` sin barra lateral (una columna). Pie con el aviso de §9. `index.html` sigue importando **todas** las vistas `views/*.js` y `map.js` que haya.
7. `ui.js`: `toast`, `statusBadge` (colores de la guía §9, para estados de pedido y de ruta), `el` y un `confirmDialog` accesible si hace falta. `api.js`: `X-User-Id`, JSON, `ApiError {status, code, detail}` y un `toast` de error por defecto.
8. `#/design`: registra la vista en `app.js` (no la enlaces en el menú) y muestra todos los componentes de la guía §8 con datos de ejemplo.
9. Comprueba con `make run` que las vistas de los otros módulos («Pendiente» o ya reales) siguen cargando con el nuevo shell, y haz capturas del panel en claro, oscuro y a 360 px.

- **Archivos que son tuyos:** `src/dawnarc/static/landing/`, `src/dawnarc/static/fonts/`, `src/dawnarc/static/img/`, y tras la fase B `src/dawnarc/static/panel/index.html`, `app.js`, `api.js`, `ui.js`, `styles.css` (y archivos nuevos que necesites en `static/panel/`, salvo `views/` y `map.js`). Tu sección de `NOTAS_COORDINACION.md`. Todo lo demás es de solo lectura.
- **Contratos que cumples:** contrato del panel `CLAUDE.md` §7.3 (firmas exactas) y clases de la guía §8. **Que usas:** `GET /api/public/config`, `GET /api/users` (`[{id, name, role}]`).
- **Fuera de este encargo:** las vistas de pedidos, resumen, inventario, rutas y móvil (son de otros módulos), cualquier código Python, dependencias externas, CDN o Google Fonts.
- **Criterios de aceptación:**
  - La landing se ve bien a 360, 768 y 1440 px (capturas revisadas), en Firefox; no carga nada de fuera; pesa < 500 kB sin vídeo; contraste AA, `alt`, foco visible, `prefers-reduced-motion`.
  - `#/design` muestra todos los componentes de la guía §8 en claro y oscuro.
  - Las vistas de los otros módulos siguen cargando con el nuevo shell (contrato sin romper); selector de usuario y tema recordados.
- **Entorno:** en tu *worktree*, `ln -s ../dawnarc-demo-kit/.venv .venv` (no instales el proyecto con `pip install -e`).
- **Rama y worktree:** `trabajo/web` en `../wt-web`.
- **Al terminar:** commit en tu rama (mensaje en inglés) y en tu sección de `NOTAS_COORDINACION.md`: «02 web listo para revisar», lo que has dejado fuera y los riesgos.
