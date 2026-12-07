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

### 1.4 Ejecutar la demo en local (cuando exista el código)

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

Elige **una** de las dos opciones. En ambas, **`.env` y `data/` nunca viajan desde el portátil**: se crean en el VPS.

### Opción A · Git por SSH (recomendada: actualizar es un `push` y un `pull`)

Una sola vez:

```bash
ssh vps-uma 'git init --bare ~/dawnarc-demo.git'
git remote add vps vps-uma:dawnarc-demo.git
git push vps main
ssh vps-uma 'git clone ~/dawnarc-demo.git ~/dawnarc-demo'
```

Cada actualización:

```bash
git push vps main
ssh vps-uma 'cd ~/dawnarc-demo && git pull && docker compose up -d --build'
```

(Si preferís un repositorio privado en GitHub para que el grupo lo vea, el flujo es el mismo con `origin` en lugar de `vps`, y en el VPS `git clone` desde GitHub con una *deploy key* de solo lectura.)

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

### 3.1 Requisitos (una sola vez)

1. **Docker Engine y el plugin compose**, instalados según la documentación oficial de Docker para la distribución del VPS. Comprueba con `docker compose version`.
2. **Usuario:** usa un usuario normal (no root) en el grupo `docker` para la demo. Ojo: estar en el grupo `docker` equivale en la práctica a tener permisos de administrador, así que no le des ese grupo al usuario de Hermes.
3. **Cortafuegos:** solo 22, 80 y 443 hacia fuera. Con `ufw`:
   ```bash
   sudo ufw allow 22/tcp && sudo ufw allow 80/tcp && sudo ufw allow 443/tcp && sudo ufw enable
   ```
   El puerto 8000 de la aplicación queda publicado solo en `127.0.0.1` (para Hermes), no hacia fuera.
4. **Dominio:** un subdominio apuntando a la IP del VPS o, si no hay dominio, `IP.sslip.io` (p. ej. `203.0.113.7.sslip.io`). Caddy saca el certificado HTTPS solo.

### 3.2 Configuración (`.env` en el VPS)

```bash
cd ~/dawnarc-demo
cp .env.example .env
chmod 600 .env
openssl rand -hex 32                                            # → DAWNARC_INTEGRATION_KEY
docker run --rm caddy caddy hash-password --plaintext 'CONTRASEÑA_DEL_PANEL'   # → DAWNARC_PANEL_HASH
nano .env    # DAWNARC_DOMAIN, DAWNARC_PANEL_USER, DAWNARC_PANEL_HASH, DAWNARC_INTEGRATION_KEY, DAWNARC_WHATSAPP_NUMBER
```

Si el hash de Caddy contiene `$`, en `.env` hay que escribir cada `$` como `$$` para que docker compose no lo interprete.

### 3.3 Arrancar y comprobar

```bash
docker compose up -d --build
make reset-demo        # o: docker compose exec dawnarc python -m dawnarc.seed --reset
docker compose ps
curl -s http://127.0.0.1:8000/api/health
curl -s -H "X-API-Key: $(grep DAWNARC_INTEGRATION_KEY .env | cut -d= -f2)" http://127.0.0.1:8000/api/integration/catalog | head -c 300
```

Desde el navegador: `https://TU_DOMINIO/` (landing) y `https://TU_DOMINIO/panel/` (pide usuario y contraseña). Comprueba también que `https://TU_DOMINIO/api/integration/catalog` responde **404** (no debe verse desde internet).

### 3.4 Conectar Hermes

1. Copia `integracion_hermes/SKILL.md` donde tu Hermes cargue sus habilidades (revisa el formato que espera tu versión).
2. En el entorno de Hermes: `DAWNARC_API_URL=http://127.0.0.1:8000/api/integration` y `DAWNARC_API_KEY=` el mismo valor que `DAWNARC_INTEGRATION_KEY`.
3. Foto de perfil del número de WhatsApp: `marca/hermes/dawnarc-hermes-pfp.png`.
4. Reinicia Hermes y prueba desde un móvil los pasos 2, 3 y 6 de `docs/guion_demo.md`.

### 3.5 Día a día

| Qué | Comando (en `~/dawnarc-demo`) |
|---|---|
| Ver registros | `docker compose logs -f dawnarc` |
| Reiniciar los datos antes de la demo | `make reset-demo` |
| Reiniciar el servicio | `docker compose restart dawnarc` |
| Actualizar | ver sección 2 |
| Copia de la base de datos | `cp data/dawnarc.db data/dawnarc-$(date +%F).db` |

### 3.6 Al acabar el alquiler

```bash
docker compose down -v
rm -rf ~/dawnarc-demo/data ~/dawnarc-demo/.env
```

Y quita la habilidad y las variables de DawnArc de Hermes.
