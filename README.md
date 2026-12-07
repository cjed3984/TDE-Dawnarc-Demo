# DawnArc · demo funcional

Demo académica (empresa **ficticia**, asignatura TDE, UMA 2026): un pedido llega por WhatsApp a Hermes, aparece solo en el panel, se genera la ruta de picking óptima, un operario la sigue desde el móvil y el stock se descuenta. Incluye la landing pública de DawnArc.

Todos los datos son de demostración. Instrucciones del proyecto: `CLAUDE.md`; despliegue: `docs/instalacion_y_despliegue.md`.

## Arranque local

Requisitos: Python ≥ 3.11, `make`, `curl`.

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
| `DAWNARC_WHATSAPP_NUMBER` | Número de la demo para el botón de la landing (solo dígitos) |
| `DAWNARC_SEED` | Semilla de los datos de demostración (`42`) |
| `DAWNARC_DOMAIN` | Dominio para Caddy (`localhost`, `demo.ejemplo.com` o `IP.sslip.io`) |
| `DAWNARC_PANEL_USER` / `DAWNARC_PANEL_HASH` | Usuario y hash bcrypt de Caddy para el panel (cada `$` como `$$`) |
| `DAWNARC_UID` | UID del contenedor, dueño de `./data` en el host (`id -u`) |

## Docker y despliegue en el VPS

Resumen (los pasos completos y las comprobaciones están en `docs/instalacion_y_despliegue.md`):

1. En el VPS, comprueba que 80 y 443 están libres (`sudo ss -ltnp | grep -E ':(80|443) '`). Si hay otro servicio, lee la sección 4 de la guía antes de seguir.
2. Clona el repositorio con una *deploy key* de solo lectura.
3. `cp .env.example .env && chmod 600 .env && mkdir -p data` y rellena dominio, usuario y hash del panel, clave de integración, número de WhatsApp y `DAWNARC_UID`.
4. `docker compose up -d --build`. Caddy sirve HTTPS en `DAWNARC_DOMAIN`, pide usuario y contraseña para `/panel` y `/api`, y responde 404 a `/api/integration/*`. La app solo escucha en `127.0.0.1:8000`, para Hermes.
5. Conecta Hermes con `integracion_hermes/SKILL.md` (`DAWNARC_API_URL` y `DAWNARC_API_KEY`).
6. Antes de clase: `make reset-demo` y ensayo de `docs/guion_demo.md`.

## Pruebas y calidad

```bash
make test     # pytest (incluye propiedades con hypothesis y el rendimiento de 80 líneas)
make lint     # ruff + mypy --strict en routing y geometría
```

## Al acabar

`docker compose down -v`, borra `data/` y `.env`, quita la habilidad y las variables de Hermes y la *deploy key* de GitHub.
