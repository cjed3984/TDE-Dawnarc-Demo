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

## 2. Subir el código al VPS

El código está en GitHub (`git@github.com:cjed3984/TDE---Dawnarc-Demo.git`, privado). En ambas opciones, **`.env` y `data/` nunca viajan desde el portátil**: se crean en el VPS.

### Opción A · Clonar desde GitHub con una *deploy key* (recomendada)

Una sola vez, **en el VPS**, con el usuario de la demo (no root):

```bash
ssh-keygen -t ed25519 -f ~/.ssh/dawnarc_deploy -N "" -C "dawnarc-vps"
cat ~/.ssh/dawnarc_deploy.pub
```

En GitHub: repositorio → *Settings* → *Deploy keys* → *Add deploy key*, pega la clave y **deja sin marcar** «Allow write access» (solo lectura: si alguien entra en el VPS, no puede tocar el repositorio). Después, en el VPS:

```bash
cat >> ~/.ssh/config <<'EOF'
Host github-dawnarc
  HostName github.com
  User git
  IdentityFile ~/.ssh/dawnarc_deploy
  IdentitiesOnly yes
EOF
git clone github-dawnarc:cjed3984/TDE---Dawnarc-Demo.git ~/dawnarc-demo
```

Cada actualización: `git push` en el portátil y, en el VPS, `cd ~/dawnarc-demo && git pull && docker compose up -d --build`.

### Opción B · Copia directa con rsync

```bash
rsync -avz --delete \
  --exclude .git --exclude .venv --exclude data --exclude .env --exclude '__pycache__' \
  ./ vps-uma:~/dawnarc-demo/
ssh vps-uma 'cd ~/dawnarc-demo && docker compose up -d --build'
```

Cuidado con `--delete`: borra en el VPS lo que no exista en el portátil (por eso se excluyen `data` y `.env`).

---

## 3. VPS

### 3.0 Antes de nada: ¿quién tiene los puertos 80 y 443?

Caddy necesita los puertos 80 y 443 para servir HTTPS. Compruébalo:

```bash
sudo ss -ltnp | grep -E ':(80|443|8000) '
```

- **Libres** → sigue con 3.1.
- **Ocupados por otro servicio (p. ej. un WordPress)** → no arranques Caddy todavía: dos servicios no pueden escuchar en el mismo puerto. La salida segura es que Caddy sea la única puerta de entrada y el otro servicio pase detrás de él, aislado (sección 4, pendiente de cerrar con el senior).
- **8000 ocupado** → cambia el puerto local de la demo en `docker-compose.yml` (`127.0.0.1:8000:8000`) y en `DAWNARC_API_URL` de Hermes.

### 3.1 Requisitos (una sola vez)

1. **Docker Engine y el plugin compose**, instalados según la documentación oficial de Docker para la distribución del VPS. Comprueba con `docker compose version`.
2. **Usuario:** usa un usuario normal (no root) en el grupo `docker` para la demo. Ojo: estar en el grupo `docker` equivale en la práctica a tener permisos de administrador, así que no le des ese grupo al usuario de Hermes ni a ningún servicio expuesto.
3. **Cortafuegos:** solo 22, 80 y 443 hacia fuera. Con `ufw`:
   ```bash
   sudo ufw allow 22/tcp && sudo ufw allow 80/tcp && sudo ufw allow 443/tcp && sudo ufw enable
   ```
   El puerto 8000 de la aplicación queda publicado solo en `127.0.0.1` (para Hermes), no hacia fuera. Docker se salta `ufw` en los puertos que publica en `0.0.0.0`; por eso el `docker-compose.yml` publica 8000 **solo** en `127.0.0.1`.
4. **Dominio:** un subdominio apuntando a la IP del VPS o, si no hay dominio, `IP.sslip.io` (p. ej. `203.0.113.7.sslip.io`). Caddy saca el certificado HTTPS solo.

### 3.2 Configuración (`.env` en el VPS)

```bash
cd ~/dawnarc-demo
cp .env.example .env
chmod 600 .env
mkdir -p data                                                   # la base de datos vive aquí, con tu usuario
id -u                                                           # → DAWNARC_UID
openssl rand -hex 32                                            # → DAWNARC_INTEGRATION_KEY
docker run --rm caddy:2 caddy hash-password --plaintext 'CONTRASEÑA_DEL_PANEL'   # → DAWNARC_PANEL_HASH
nano .env
```

Rellena `DAWNARC_DOMAIN`, `DAWNARC_PANEL_USER`, `DAWNARC_PANEL_HASH`, `DAWNARC_INTEGRATION_KEY`, `DAWNARC_WHATSAPP_NUMBER` (solo dígitos) y `DAWNARC_UID`. En el hash de Caddy, **escribe cada `$` como `$$`** para que docker compose no lo interprete. La contraseña del panel: larga y distinta de cualquier otra (la verá el grupo y quizá la clase).

### 3.3 Arrancar y comprobar

```bash
docker compose up -d --build                 # la primera vez la BD se crea y se siembra sola
docker compose ps                            # dawnarc y caddy «running»
docker compose logs caddy | grep -i certificate   # certificado obtenido
```

Comprobaciones desde el **VPS** (lo que ve Hermes):

```bash
KEY=$(grep '^DAWNARC_INTEGRATION_KEY=' .env | cut -d= -f2)
curl -s http://127.0.0.1:8000/api/health                                   # {"status":"ok"}
curl -s -H "X-API-Key: $KEY" http://127.0.0.1:8000/api/integration/catalog | head -c 200
DAWNARC_API_URL=http://127.0.0.1:8000/api/integration scripts/simular_hermes.sh catalogo | tail -1   # HTTP 200
```

Comprobaciones desde **tu portátil** (lo que ve internet), con `DOMINIO` el de `.env`:

| Comando | Esperado |
|---|---|
| `curl -s -o /dev/null -w '%{http_code}\n' https://DOMINIO/` | `200` (landing) |
| `curl -s -o /dev/null -w '%{http_code}\n' https://DOMINIO/panel/` | `401` (pide contraseña) |
| `curl -s -o /dev/null -w '%{http_code}\n' -u demo:CONTRASEÑA https://DOMINIO/panel/` | `200` |
| `curl -s -o /dev/null -w '%{http_code}\n' https://DOMINIO/api/users` | `401` |
| `curl -s -o /dev/null -w '%{http_code}\n' https://DOMINIO/api/integration/catalog` | `404` (Hermes no se expone) |
| `curl -s -o /dev/null -w '%{http_code}\n' http://DOMINIO/` | `308` (redirige a HTTPS) |
| `nc -zv -w3 IP_DEL_VPS 8000` | conexión rechazada o *timeout* |

### 3.4 Conectar Hermes

1. Copia `integracion_hermes/SKILL.md` donde tu Hermes cargue sus habilidades (revisa el formato que espera tu versión).
2. En el entorno de Hermes: `DAWNARC_API_URL=http://127.0.0.1:8000/api/integration` y `DAWNARC_API_KEY=` el mismo valor que `DAWNARC_INTEGRATION_KEY`. Si Hermes corre **dentro de un contenedor**, `127.0.0.1` es el propio contenedor: usa la IP de la pasarela de Docker del host (o pon Hermes en la red de la demo y `http://dawnarc:8000/...`).
3. Foto de perfil del número de WhatsApp: `marca/hermes/dawnarc-hermes-pfp.png`.
4. Reinicia Hermes.

### 3.5 Ensayo del guion en el VPS

1. `make reset-demo` (o `docker compose exec dawnarc python -m dawnarc.seed --reset` si no hay `make`).
2. Proyector: `https://DOMINIO/panel/#/orders` con «Antonio (Gerente)».
3. Móvil del operario: `https://DOMINIO/panel/#/m` con «Luis (Mozo)» (pide la misma contraseña).
4. Móvil del cliente: añade el número de la demo como contacto y sigue `docs/guion_demo.md` desde el paso 2. Prueba de fuego del paso 3: «4 de birra de la buena» **debe** quedar en «En revisión». Si Hermes la traduce él solo a una cerveza y se confirma, refuerza la regla de `product_code` en su habilidad.
5. Plan B sin WhatsApp: `scripts/simular_hermes.sh claro`, `dudoso`, `pedidos` en el VPS.
6. Al acabar el ensayo, `make reset-demo` otra vez para llegar a clase con datos limpios.

### 3.6 Día a día

| Qué | Comando (en `~/dawnarc-demo`) |
|---|---|
| Ver registros | `docker compose logs -f dawnarc` |
| Reiniciar los datos antes de la demo | `make reset-demo` |
| Reiniciar el servicio | `docker compose restart dawnarc` |
| Actualizar | ver sección 2 |
| Copia de la base de datos | `cp data/dawnarc.db data/dawnarc-$(date +%F).db` |

### 3.7 Al acabar el alquiler

```bash
docker compose down -v
rm -rf ~/dawnarc-demo/data ~/dawnarc-demo/.env
```

Quita la habilidad y las variables de DawnArc de Hermes y borra la *deploy key* en GitHub.

---

## 4. Convivencia segura con otros servicios del VPS (pendiente)

Si el VPS ya expone otro servicio (p. ej. un WordPress), se trata como **comprometido desde el primer día**: aunque alguien consiga una *shell* desde él, no debe poder llegar a la demo, a Hermes, a Docker ni a los secretos. El diseño concreto (Caddy como única entrada, el otro servicio en su propia red de Docker sin acceso a `dawnarc`, a `127.0.0.1:8000` ni al *socket* de Docker, usuarios separados, sistema de ficheros de solo lectura, sin capacidades) se cierra con el senior cuando la demo esté terminada.
