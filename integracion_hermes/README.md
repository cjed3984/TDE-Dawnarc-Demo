# Integración con Hermes (bot de Telegram)

El bot `@dawnarc_orders_bot` es el perfil `comercial` de Hermes. Habla con la demo **solo** a través de este *plugin*: el modelo nunca ve la clave ni puede elegir de qué cliente es un pedido. Diseño y razones: `NOTAS_COORDINACION.md` D-20 y D-24; contrato de la API: `docs/contrato_hermes.md` §7.

| Archivo | Qué es |
|---|---|
| `plugin/dawnarc/` | *Plugin* con 5 herramientas (`dawnarc_my_account`, `_register_business`, `_catalog`, `_place_order`, `_order_status`). La identidad sale de la sesión de Telegram (`HERMES_SESSION_ACTOR_ID`) y va en `X-Telegram-User-Id`; fuera de un chat privado de Telegram falla cerrado con un código que le explica al modelo qué hacer. Solo biblioteca estándar. Pruebas: `tests/test_hermes_plugin.py`. |
| `SOUL.md` | Instrucciones del bot (sustituye al `SOUL.md` del perfil). |

## Instalación en el VPS (como usuario `hermes`)

```bash
P=~/.hermes/profiles/comercial
cp -r plugin/dawnarc "$P/plugins/dawnarc"
cp "$P/SOUL.md" "$P/SOUL.md.antes-dawnarc" && cp SOUL.md "$P/SOUL.md"
# Clave: la misma DAWNARC_INTEGRATION_KEY del .env de la demo (fichero 600)
echo "DAWNARC_INTEGRATION_KEY=…" >> "$P/.env" && chmod 600 "$P/.env"
```

En `$P/config.yaml`:

```yaml
plugins:
  enabled: [dawnarc]          # el conector móvil fuera: el bot no necesita el móvil de nadie
platform_toolsets:
  telegram: [dawnarc]         # en Telegram, solo estas herramientas
agent:
  disabled_toolsets: [terminal, code_execution, file, web, browser, computer_use, memory, session_search, delegation, cronjob, kanban, skills]
```

Después, `hermes plugins doctor dawnarc` y reiniciar la pasarela: `systemctl --user restart hermes-gateway.service` (es una sola para todos los perfiles: el Hermes base también se corta unos segundos).

## Comprobar

1. Escribe al bot desde una cuenta nueva: te pide los datos del negocio.
2. Apruébala en el panel (`#/registrations`, como Antonio o Rafa).
3. Pide algo: el pedido aparece en el panel con origen Telegram.
4. Desde un grupo o por la consola de Hermes, las herramientas responden `SIN_USUARIO`, `CHAT_NO_PRIVADO` o `SOLO_TELEGRAM`.
