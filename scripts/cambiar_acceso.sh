#!/usr/bin/env bash
# Cambia el usuario y la contraseña del panel. En el VPS: cd /srv/dawnarc && sudo scripts/cambiar_acceso.sh
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $EUID -eq 0 ]] || { echo "Ejecútalo con sudo." >&2; exit 1; }
read -rp "Usuario nuevo: " user
[[ $user =~ ^[A-Za-z0-9._-]{1,32}$ ]] || { echo "Usuario no válido: letras, números, . _ - (máx. 32)." >&2; exit 1; }
IFS= read -rsp "Contraseña nueva (mínimo 12 caracteres): " pass; echo
IFS= read -rsp "Repítela: " again; echo
[[ $pass == "$again" ]] || { echo "No coinciden; no he cambiado nada." >&2; exit 1; }
(( ${#pass} >= 12 )) || { echo "Demasiado corta; no he cambiado nada." >&2; exit 1; }
# Por la entrada estándar: la contraseña no aparece en la lista de procesos.
hash=$(printf '%s\n' "$pass" | docker run --rm -i caddy:2 caddy hash-password)
[[ $hash == \$2a\$* ]] || { echo "No he podido calcular el hash; no he cambiado nada." >&2; exit 1; }
hash=${hash//\$/\$\$}  # docker compose interpreta $ en .env
sed -i -e "s|^DAWNARC_PANEL_USER=.*|DAWNARC_PANEL_USER=$user|" -e "s|^DAWNARC_PANEL_HASH=.*|DAWNARC_PANEL_HASH=$hash|" .env
rm -f /root/dawnarc-panel.txt  # la contraseña generada al desplegar ya no vale
docker compose up -d caddy
echo "Hecho: el panel pide ahora «$user» y tu contraseña nueva."
