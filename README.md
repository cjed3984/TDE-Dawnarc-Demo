# DawnArc · demo funcional

Demo académica (empresa **ficticia**, asignatura TDE, UMA 2026): un pedido llega por WhatsApp a Hermes, aparece solo en el panel, se genera la ruta de picking óptima, un operario la sigue desde el móvil y el stock se descuenta. Incluye la landing pública de DawnArc.

Todos los datos son de demostración. Instrucciones del proyecto: `CLAUDE.md`; despliegue: `docs/instalacion_y_despliegue.md`.

## Arranque local

**Lo más rápido** (solo hace falta Python ≥ 3.11):

```bash
scripts/demo_local.sh        # crea .venv, carga los datos ficticios y abre http://127.0.0.1:8000
scripts/demo_local.sh --reset   # igual, pero vuelve a cargar los datos desde cero
```

Sin `.env` el panel queda abierto (sin contraseña) y el bot de Telegram no está conectado.

Para desarrollar: Python ≥ 3.11, `make`, `curl`.

```bash
make install                 # crea .venv e instala el proyecto con las dependencias de desarrollo
cp .env.example .env         # en local basta con poner una DAWNARC_INTEGRATION_KEY cualquiera
make seed                    # datos de demostración (make reset-demo para empezar de cero)
make run                     # http://localhost:8000 (landing) y http://localhost:8000/panel/
make test                    # pruebas
scripts/simular_hermes.sh claro   # crea un pedido como si llegara por WhatsApp
```

Si la base de datos está vacía al arrancar, la app carga sola los datos de demostración.

## Variables (`.env`)

| Variable | Uso |
|---|---|
| `DAWNARC_DB_URL` | Base de datos (`sqlite:///data/dawnarc.db`) |
| `DAWNARC_INTEGRATION_KEY` | Clave que Hermes envía en `X-API-Key` (`openssl rand -hex 32`) |
| `DAWNARC_AUTO_CONFIRM` | Confirmar solos los pedidos claros (`true`) |
| `DAWNARC_TELEGRAM_BOT` | Bot de Telegram de la demo para el botón de la landing (sin `@`) |
| `DAWNARC_SEED` | Semilla de los datos de demostración (`42`) |
| `DAWNARC_DOMAIN` | Dominio para Caddy (`localhost`, `demo.ejemplo.com` o `IP.sslip.io`) |
| `DAWNARC_PANEL_USER` / `DAWNARC_PANEL_HASH` | Usuario y hash bcrypt de Caddy para el panel (cada `$` como `$$`) |
| `DAWNARC_UID` / `CADDY_UID` | UID de cada contenedor, dueño de `./data` y `./caddy` en el host (`id -u` en el portátil) |

## Docker y despliegue en el VPS

Pasos completos y comprobaciones en `docs/instalacion_y_despliegue.md`; el modelo de seguridad, en su sección 4. Resumen:

1. Base del VPS: SSH solo con clave, `ufw` (22, 80, 443), actualizaciones automáticas y Docker oficial.
2. Usuarios de sistema `dawnarc` (901) y `dawnarc-caddy` (902), código en `/srv/dawnarc` (de root), `data/` y `caddy/` de cada usuario, `.env` con permisos `600`.
3. `sudo docker compose up -d --build`. Caddy sirve HTTPS en `DAWNARC_DOMAIN` y publica `127.0.0.1:8000` solo con la API de Hermes. El panel pide usuario y contraseña en su propia página `/login` (cuenta del equipo o de visita, solo lectura). La app no tiene salida a internet.
4. Hermes (bot de Telegram): *plugin* `integracion_hermes/plugin/dawnarc` en el perfil `comercial`; pasos en `integracion_hermes/README.md`.
5. Antes de clase: `sudo make reset-demo` y ensayo de `docs/guion_demo.md`.

En el portátil: `mkdir -p data caddy/data caddy/config` antes de `docker compose up`.

## Pruebas y calidad

```bash
make test     # pytest (incluye propiedades con hypothesis y el rendimiento de 80 líneas)
make lint     # ruff + mypy --strict en routing y geometría
```

## Al acabar

`sudo docker compose down -v`, borra `data/` y `.env` y quita la habilidad y las variables de Hermes.
