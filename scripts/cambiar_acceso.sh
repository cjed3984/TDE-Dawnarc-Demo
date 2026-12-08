#!/usr/bin/env bash
# Cambia usuario y contraseña de una cuenta del panel. En el VPS, desde /srv/dawnarc:
#   sudo scripts/cambiar_acceso.sh equipo   # la del equipo: elige usuario y puede hacerlo todo
#   sudo scripts/cambiar_acceso.sh visita   # la de la clase: entra como «Visitante», solo lectura
set -euo pipefail
cd "$(dirname "$0")/.."
case "${1:-}" in
  equipo) prefix=DAWNARC_PANEL ;;
  visita) prefix=DAWNARC_VISITOR ;;
  *) echo "Uso: sudo $0 equipo|visita" >&2; exit 1 ;;
esac
[[ $EUID -eq 0 ]] || { echo "Ejecútalo con sudo." >&2; exit 1; }
read -rp "Usuario nuevo: " user
[[ $user =~ ^[A-Za-z0-9._-]{1,32}$ ]] || { echo "Usuario no válido: letras, números, . _ - (máx. 32)." >&2; exit 1; }
other=$([[ $prefix == DAWNARC_PANEL ]] && echo DAWNARC_VISITOR || echo DAWNARC_PANEL)
grep -qx "${other}_USER=$user" .env && { echo "Ese usuario ya es la otra cuenta; elige otro." >&2; exit 1; }
IFS= read -rsp "Contraseña nueva (mínimo 8 caracteres): " pass; echo
IFS= read -rsp "Repítela: " again; echo
[[ $pass == "$again" ]] || { echo "No coinciden; no he cambiado nada." >&2; exit 1; }
(( ${#pass} >= 8 )) || { echo "Demasiado corta; no he cambiado nada." >&2; exit 1; }
# Por la entrada estándar: la contraseña no aparece en la lista de procesos.
hash=$(printf '%s\n' "$pass" | docker run --rm -i caddy:2 caddy hash-password)
[[ $hash == \$2a\$* ]] || { echo "No he podido calcular el hash; no he cambiado nada." >&2; exit 1; }
hash=${hash//\$/\$\$}  # docker compose interpreta $ en .env
for kv in "${prefix}_USER=$user" "${prefix}_HASH=$hash"; do
  key=${kv%%=*}
  if grep -q "^$key=" .env; then sed -i "s|^$key=.*|$kv|" .env; else echo "$kv" >> .env; fi
done
rm -f /root/dawnarc-panel.txt  # la contraseña generada al desplegar ya no vale
docker compose up -d
echo "Hecho: la cuenta «$1» es ahora «$user» con tu contraseña nueva."
