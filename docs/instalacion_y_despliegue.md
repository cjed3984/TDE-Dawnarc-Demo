# Instalación en el portátil y despliegue en el VPS

El proyecto se desarrolla en el **portátil** (con Claude Code dentro de Herdr) y, cuando la demo funciona entera, se sube al **VPS de Eduardo**, donde ya corre Hermes. Los agentes no se conectan al VPS: esta parte la haces tú.

En los ejemplos, `vps-uma` es el alias SSH del VPS en tu `~/.ssh/config`. Sustitúyelo si usas otro.

---

## 1. Portátil

### 1.1 Requisitos

- `git`, Python **3.11 o superior** con `venv` (en Devuan/Debian: `sudo apt install git python3 python3-venv python3-pip make curl`).
- Claude Code con la sesión iniciada, y Herdr.
- `node` en el PATH solo si instalas Ponytail como plugin con sus *hooks* (las habilidades de `.claude/skills/` no lo necesitan).
- Docker es **opcional** en el portátil: sirve para probar la imagen antes de subirla.

### 1.2 Preparar el repositorio

```bash
mkdir -p ~/Projects && cd ~/Projects
unzip dawnarc-demo-kit.zip && mv dawnarc-demo-kit dawnarc-demo && cd dawnarc-demo
git init -b main
git add -A && git commit -m "Kit inicial de la demo de DawnArc"
```

### 1.3 Hablar con el senior

Abre una sesión de Claude Code en la carpeta del repositorio dentro de Herdr. Primer mensaje sugerido:

> Eres el senior de este proyecto. Lee `CLAUDE.md` y toda la carpeta `docs/` y, antes de tocar nada, dame tu opinión: qué recortarías, qué riesgos ves, qué dudas tienes y cómo repartirías el trabajo entre agentes en Herdr. No escribas código hasta que aprobemos el plan.

Cuando aprobéis el plan, el senior escribe los encargos en `trabajo/`, crea las ramas y *worktrees* y lanza a los agentes en Herdr (si no sabe cómo lanzarlos con Herdr, te lo preguntará).

### 1.4 Ejecutar la demo en local

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env            # en local basta con poner una DAWNARC_INTEGRATION_KEY cualquiera
make seed                       # datos de prueba
make run                        # http://localhost:8000  (landing) y http://localhost:8000/panel/
make test
scripts/simular_hermes.sh claro # crea un pedido como si llegara por WhatsApp
```

En local no hay Caddy ni contraseña: el panel abre directamente. Para probar el conjunto como en el VPS: `docker compose up --build` (con `DAWNARC_DOMAIN=localhost` Caddy sirve en `https://localhost` con un certificado local).

---

## 2. Cómo llega el código al VPS

El repositorio es público (`https://github.com/cjed3984/TDE-Dawnarc-Demo.git`): el VPS lo clona por HTTPS **sin ninguna credencial**. `.env`, `data/` y `caddy/` nunca viajan desde el portátil: se crean en el VPS.

Actualizar: `git push` en el portátil y, en el VPS,

```bash
cd /srv/dawnarc && sudo git pull && sudo docker compose up -d --build
```

---

## 3. VPS

Todo con tu usuario administrador y `sudo` (nadie está en el grupo `docker`: equivale a ser root).

### 3.1 Base del sistema (una sola vez; ya hecho en el VPS de la demo)

1. **SSH solo con clave y sin root** (`/etc/ssh/sshd_config.d/01-hardening.conf`):
   ```
   PermitRootLogin no
   PasswordAuthentication no
   KbdInteractiveAuthentication no
   X11Forwarding no
   MaxAuthTries 3
   LoginGraceTime 30
   ```
   `sudo sshd -t && sudo systemctl reload ssh`, y comprueba que entras desde **otra** terminal antes de cerrar la tuya.
2. **Actualizaciones de seguridad automáticas:** `sudo apt install unattended-upgrades` y `sudo dpkg-reconfigure unattended-upgrades`.
3. **Cortafuegos:**
   ```bash
   sudo apt install ufw
   sudo ufw default deny incoming && sudo ufw default allow outgoing
   sudo ufw limit 22/tcp && sudo ufw allow 80/tcp && sudo ufw allow 443/tcp
   sudo ufw --force enable
   ```
4. **Docker Engine** desde el repositorio oficial de Docker para Debian, y `/etc/docker/daemon.json`:
   ```json
   {
     "no-new-privileges": true,
     "live-restore": true,
     "log-driver": "local",
     "log-opts": { "max-size": "10m", "max-file": "3" }
   }
   ```

### 3.2 Usuarios, carpetas y secretos

Cada contenedor corre con su propio usuario de sistema (sin *shell* ni contraseña). Ninguno es el tuyo, que tiene `sudo`.

```bash
sudo groupadd --system -g 901 dawnarc       && sudo useradd --system -u 901 -g 901 -M -s /usr/sbin/nologin dawnarc
sudo groupadd --system -g 902 dawnarc-caddy && sudo useradd --system -u 902 -g 902 -M -s /usr/sbin/nologin dawnarc-caddy
sudo git clone https://github.com/cjed3984/TDE-Dawnarc-Demo.git /srv/dawnarc     # el código es de root: nadie más lo cambia
cd /srv/dawnarc
sudo install -d -o dawnarc -g dawnarc -m 700 data
sudo install -d -o dawnarc-caddy -g dawnarc-caddy -m 700 caddy caddy/data caddy/config
sudo install -m 600 .env.example .env
openssl rand -hex 32                                         # → DAWNARC_INTEGRATION_KEY
openssl rand -hex 32                                         # → DAWNARC_SESSION_SECRET
printf '%s\n' 'CONTRASEÑA_EQUIPO' | python3 scripts/hash_password.py   # → DAWNARC_PANEL_HASH
printf '%s\n' 'CONTRASEÑA_VISITA' | python3 scripts/hash_password.py   # → DAWNARC_VISITOR_HASH
sudo nano .env
```

En `.env`: `DAWNARC_DOMAIN` (sin dominio: `IP.sslip.io`, p. ej. `62.83.175.55.sslip.io`), las dos cuentas del panel (`DAWNARC_PANEL_USER`/`_HASH` para el equipo y `DAWNARC_VISITOR_USER`/`_HASH` para la visita, que entra en solo lectura), `DAWNARC_SESSION_SECRET`, `DAWNARC_INTEGRATION_KEY`, `DAWNARC_UID=901` y `CADDY_UID=902`. Después, para cambiar usuario o contraseña: `sudo scripts/cambiar_acceso.sh equipo|visita`.

### 3.3 Arrancar y comprobar

```bash
sudo docker compose up -d --build     # la primera vez la BD se crea y se siembra sola
sudo docker compose ps
sudo docker compose logs caddy | grep -i certificate
```

Desde el **VPS** (lo que ve Hermes):

```bash
KEY=$(sudo grep '^DAWNARC_INTEGRATION_KEY=' .env | cut -d= -f2)
curl -s http://127.0.0.1:8000/api/health                                               # {"status":"ok"}
curl -s -o /dev/null -w '%{http_code}\n' -H "X-API-Key: $KEY" http://127.0.0.1:8000/api/integration/catalog   # 200
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/api/orders              # 404: Hermes no llega al panel
```

Desde **tu portátil** (lo que ve internet), con `DOMINIO` el de `.env`:

| Comando | Esperado |
|---|---|
| `curl -s -o /dev/null -w '%{http_code}\n' https://DOMINIO/` | `200` (landing) |
| `curl -s -o /dev/null -w '%{http_code}\n' https://DOMINIO/panel/` | `303` (a la página `/login`) |
| `curl -s -o /dev/null -w '%{http_code}\n' https://DOMINIO/api/users` | `401` |
| `curl -s -o /dev/null -w '%{http_code}\n' https://DOMINIO/api/integration/catalog` | `404` (Hermes no se expone) |
| `curl -s -o /dev/null -w '%{http_code}\n' http://DOMINIO/` | `308` (redirige a HTTPS) |
| `nc -zv -w3 IP_DEL_VPS 8000` | rechazada o *timeout* |

### 3.4 Conectar Hermes

El bot de Telegram (`@dawnarc_orders_bot`) es el perfil `comercial` de Hermes y usa el *plugin* `integracion_hermes/plugin/dawnarc`: la identidad del cliente sale de su cuenta de Telegram y el modelo no puede cambiarla. Pasos exactos (copiar el *plugin* y `SOUL.md`, la clave en el `.env` del perfil, `config.yaml` con solo las herramientas de DawnArc en Telegram y reiniciar la pasarela) en `integracion_hermes/README.md`. Foto de perfil del bot: `marca/hermes/dawnarc-hermes-pfp.png`.

### 3.5 Ensayo del guion en el VPS

1. `sudo make reset-demo` (o `sudo docker compose exec dawnarc python -m dawnarc.seed --reset`).
2. Proyector: `https://DOMINIO/panel/#/orders` con «Antonio (Gerente)».
3. Móvil del operario: `https://DOMINIO/panel/#/m` con «Luis (Mozo)» (misma contraseña).
4. Móvil del cliente: sigue `docs/guion_demo.md` desde el paso 2. Prueba de fuego del paso 3: «4 de birra de la buena» **debe** quedar en «En revisión»; si Hermes la traduce él solo y se confirma, refuerza la regla de `product_code` en su habilidad.
5. Plan B sin WhatsApp, en el VPS: `DAWNARC_INTEGRATION_KEY=$KEY scripts/simular_hermes.sh claro` (y `dudoso`, `pedidos`).
6. Al acabar, `sudo make reset-demo` para llegar a clase con datos limpios.

### 3.6 Día a día

| Qué | Comando (en `/srv/dawnarc`) |
|---|---|
| Ver registros | `sudo docker compose logs -f dawnarc` |
| Reiniciar los datos | `sudo make reset-demo` |
| Reiniciar el servicio | `sudo docker compose restart dawnarc` |
| Cambiar usuario y contraseña del panel | `sudo scripts/cambiar_acceso.sh` |
| Actualizar | sección 2 |
| Copia de la base de datos | `sudo cp data/dawnarc.db data/dawnarc-$(date +%F).db` |

### 3.7 Al acabar el alquiler

```bash
cd /srv/dawnarc && sudo docker compose down -v && cd / && sudo rm -rf /srv/dawnarc
sudo userdel dawnarc && sudo userdel dawnarc-caddy
```

Quita la habilidad y las variables de DawnArc de Hermes.

---

## 4. Modelo de seguridad

Lo que queda expuesto a internet (Caddy y la app) se trata como **comprometido desde el primer día**. Aunque alguien consiga ejecutar código dentro de un contenedor:

| Quiere… | Lo impide |
|---|---|
| Salir a internet desde la app (descargar herramientas, sacar datos) | La app solo está en la red `interna` (`internal: true`): sin salida ni puertos publicados |
| Llegar a la API del panel a través de Hermes (un mensaje de WhatsApp que lo manipule) | Hermes entra por Caddy en `127.0.0.1:8000`, que **solo** deja pasar `/api/integration/*` y `/api/health` |
| Robar la clave de Hermes desde Caddy, o la contraseña del panel desde la app | Cada contenedor recibe solo sus variables (no hay `env_file`) |
| Ser root, cargar módulos, cambiar el disco | Usuarios sin privilegios (901 y 902), `cap_drop: ALL`, `no-new-privileges`, disco de solo lectura (salvo `data/` y `caddy/`), límites de memoria y procesos |
| Controlar Docker | Ningún contenedor monta el *socket* de Docker; nadie está en el grupo `docker` |
| Llegar al host (Hermes, SSH con contraseña…) | `ufw` solo admite 22 (con clave), 80 y 443; Hermes escucha solo en `127.0.0.1`; SSH sin contraseñas ni root |
| Inyectar *scripts* en el navegador | `Content-Security-Policy` sin *scripts* en línea, sin `innerHTML` en el código, `X-Frame-Options`, HSTS |
