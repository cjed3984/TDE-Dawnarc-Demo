# Integración con Hermes (bot de Telegram)

El bot `@dawnarc_orders_bot` es el perfil `comercial` de Hermes. Habla con la demo **solo** a través del *plugin* `plugin/dawnarc/`: el modelo nunca ve la clave ni puede elegir de qué cliente es un pedido. Diseño y razones: `NOTAS_COORDINACION.md` D-20, D-24 y D-26; contrato de la API: `docs/contrato_hermes.md` §7.

- **`plugin/dawnarc/README.md`**: documentación para los agentes de Hermes (herramientas, flujo, códigos de error, reglas) e instalación.
- **`SOUL.md` y memoria del perfil `comercial`**: los escribe Hermes en su propio formato a partir de ese README (D-26). En `perfil_comercial/` hay una copia de la versión final del `SOUL.md` y del `config.yaml` del perfil, sin secretos (el ID del administrador va como marcador).
- Pruebas del *plugin*: `tests/test_hermes_plugin.py`.

## Comprobar en el VPS

1. Escribe al bot desde una cuenta nueva: te pide los datos del negocio.
2. Apruébala en el panel (`#/registrations`, como Antonio o Rafa).
3. Pide algo: el pedido aparece en el panel con origen Telegram.
4. Desde un grupo, las herramientas responden `SIN_USUARIO` o `CHAT_NO_PRIVADO`.
