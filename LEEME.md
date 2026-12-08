# Kit para la demo de DawnArc

Todo lo necesario para que un **senior** de Claude Code con Ponytail construya, con los agentes que él decida lanzar en Herdr, la web de DawnArc y la demo del sistema de pedidos y de almacén que se conecta con Hermes. Se desarrolla en el portátil y después se sube al VPS.

## Qué hay

| Ruta | Qué es |
|---|---|
| `CLAUDE.md` | **Instrucciones maestras**: cómo trabaja el senior (opinar, planificar contigo, repartir, revisar e integrar), cómo trabaja un agente delegado, alcance, arquitectura, contratos, datos, seguridad y definición de terminado |
| `docs/modulos.md` | Qué tiene que hacer cada módulo (núcleo, pedidos, almacén, web, integración). Es referencia para el senior, no un reparto fijo |
| `docs/instalacion_y_despliegue.md` | Instalación en el portátil, subida al VPS por Git o rsync, configuración, conexión con Hermes y apagado |
| `docs/contrato_hermes.md` | API que usará Hermes (catálogo, crear pedido, estado) |
| `docs/spec_almacen_picking.md` | Especificación del prototipo de picking de la segunda entrega, adaptada a la demo |
| `docs/guia_estilo.md` | Guía de estilo (marca synthwave + panel como la presentación del PMV) |
| `docs/guion_demo.md` | Guion de la demo en clase; también es la prueba de aceptación |
| `docs/contexto/` | Canvas, imagen del Canvas y mapa de empatía |
| `marca/` | Logo definitivo de Ángel (original y redibujado en vector, claro y oscuro), símbolo, favicons, foto de perfil de Hermes, fuentes y `tokens.css` |
| `integracion_hermes/` | *Plugin* de Hermes para el bot de Telegram e instrucciones del bot (ver su README) |
| `.claude/skills/` | Ponytail (`ponytail` y `ponytail-review`, licencia MIT) ya incluido: Claude Code lo carga al abrir el repositorio |

No hay subagentes definidos: el senior decide cuántos lanzar y qué hace cada uno, y escribe sus encargos en `trabajo/`.

El código del prototipo de picking no estaba en el Drive, así que se rehace desde su especificación (está pensada para eso).

## Arranque rápido

1. Prepara el repositorio en el portátil (`docs/instalacion_y_despliegue.md` §1.2).
2. Abre Claude Code en esa carpeta dentro de Herdr y habla con el senior:

   > Eres el senior de este proyecto. Lee `CLAUDE.md` y toda la carpeta `docs/` y, antes de tocar nada, dame tu opinión: qué recortarías, qué riesgos ves, qué dudas tienes y cómo repartirías el trabajo entre agentes en Herdr. No escribas código hasta que aprobemos el plan.

3. Discute el plan con él. Cuando lo apruebes, él escribe los encargos, crea las ramas y lanza a los agentes. Si no sabe cómo lanzarlos con Herdr, te preguntará: dile el comando o la herramienta.
4. Te irá informando en cada punto de control. Antes de desplegar o de cambiar el alcance te preguntará.
5. Con la demo funcionando en local, súbela al VPS y conecta Hermes (`docs/instalacion_y_despliegue.md` §2 y §3).

## Ponytail como plugin (opcional)

Ya va como habilidades en `.claude/skills/`. Si además lo quieres como plugin con sus *hooks* (barra de coste, cambio de nivel), en Claude Code y en dos mensajes separados:

```
/plugin marketplace add DietrichGebert/ponytail
```
```
/plugin install ponytail@ponytail
```

Los *hooks* necesitan `node` en el PATH. Instálalo solo desde `DietrichGebert/ponytail`.

## Qué vigilar

- Que el plan del senior no amplía el alcance (`CLAUDE.md` §10).
- Que nada de `.env` acaba en git.
- Que el guion completo funciona en el móvil y en el proyector **antes** del día de la demo.
- Al acabar el mes, apagarlo todo (`docs/instalacion_y_despliegue.md` §3.6).

Ilustración de Hermes en la foto de perfil: basada en «Nous Girl» de Hermes Agent © Nous Research (licencia MIT). Fuentes Noto Sans y Montserrat: licencia OFL.
