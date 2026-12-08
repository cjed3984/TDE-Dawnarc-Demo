# 08 · Página de inicio de sesión (sustituye la ventana del navegador)
- **Objetivo:** que al entrar en `/panel/` sin sesión se vea una página de login con la marca de DawnArc (no la ventana de *basic auth* del navegador), y que el panel tenga «Salir».
- **Lee antes:** CLAUDE.md §7.3 y §9, `docs/guia_estilo.md`, NOTAS D-22.
- **Archivos que son tuyos:** `static/login/` (nuevo: `index.html`, `login.js`, CSS si lo necesitas; para reutilizar estilos usa `/static/panel/styles.css`: lo que está bajo `/panel/` pide sesión), `static/panel/api.js`, `app.js`, `index.html`, `styles.css`, `ui.js`, la landing (cambia «Ver la demo» si hace falta).
- **Contrato del backend** (lo hace el senior en `main`/núcleo; programa contra él):
  - `GET /login` sirve `static/login/index.html` (público). `/static/*` es público.
  - `POST /api/login` `{"username", "password"}` → `204` con la *cookie* de sesión; `401` `{"code": "CREDENCIALES_INCORRECTAS", "detail"}`; `429` `{"code": "DEMASIADOS_INTENTOS", "detail"}`; `422` si faltan campos.
  - `POST /api/logout` → `204` (borra la *cookie*).
  - `GET /api/session` → `{"account", "visitor": bool}` o `401` `{"code": "NO_AUTENTICADO"}`.
  - Sin sesión: `/panel/...` redirige `303` a `/login?next=/panel/` (el navegador conserva el `#hash`; `login.js` debe sumarlo al `next` al volver). Cualquier `/api/*` del panel responde `401` `{"code": "NO_AUTENTICADO"}`.
  - `next` solo puede ser una ruta que empiece por `/panel/` (evita redirecciones abiertas): compruébalo en `login.js`.
- **Qué hacer:**
  1. Página de login accesible (etiquetas, `autocomplete="username"`/`"current-password"`, errores en `aria-live`, foco al cargar, funciona sin ratón), con logo, «Usuario», «Contraseña», «Entrar», el pie obligatorio y una línea: «¿No tienes cuenta? Pídesela al equipo de DawnArc.». **No muestres ninguna credencial.** Coherente con la landing (synthwave) o con el panel, lo que quede mejor; claro y oscuro.
  2. `api.js`: ante `401` con `NO_AUTENTICADO`, ir a `/login?next=` + la ruta actual (sin bucles).
  3. Cabecera del panel: botón «Salir» → `POST /api/logout` → `/login`. En modo visita sigue el distintivo «Modo visita · solo lectura» (ahora lo dice `/api/session`, o `/api/users` como hasta ahora).
- **Fuera de este encargo:** backend, Caddy, permisos.
- **Criterios de aceptación:** `make test` en verde; capturas del login (claro, oscuro, 360 px), de un error de contraseña y del panel con «Salir». Para probarlo en local arranca con `DAWNARC_PANEL_USER=equipo DAWNARC_PANEL_HASH=$(printf 'prueba123\n' | python3 scripts/hash_password.py)` (el senior deja ese script en `main`; si aún no está, espera a que aparezca en NOTAS).
- **Rama y worktree:** `trabajo/web` en `../wt-web` (`git merge main` primero, y otra vez cuando el senior avise de que el backend está en `main`).
- **Al terminar:** `git add` y una línea en NOTAS (el commit firmado lo hace el senior).
