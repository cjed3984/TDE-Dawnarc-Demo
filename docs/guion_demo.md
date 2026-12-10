# Guion de la demo (prueba de aceptación final)

Dura unos 4–5 minutos. Es la misma historia del anuncio («Este es Antonio…»), pero de verdad. El sistema está terminado cuando este guion sale entero, primero con `scripts/simular_hermes.sh` y después con Hermes y un móvil reales. El canal de la demo es **Telegram** (`@dawnarc_orders_bot`); el producto admite WhatsApp y Telegram.

**Preparación (antes de clase)**

- `make reset-demo` (o `docker compose exec dawnarc python -m dawnarc.seed --reset`): datos limpios con la semilla de la demo.
- Proyector: panel abierto en `#/orders` con el usuario «Antonio (Gerente)».
- Un móvil con la vista del operario lista para abrir.
- Otro móvil con Telegram. **Después** del reinicio de datos (borra las altas), escribe a `@dawnarc_orders_bot`, rellena el alta con datos ficticios del Bar La Esquina (teléfono `34600000001`) y apruébala en el panel (**Altas** → **Asociar a este cliente** → Bar La Esquina). No toques la de ejemplo («Cafetería La Brisa»).

## Paso 1 · La web (20 s)

Abrir la landing: logo, «Ilumina tu negocio», el día de Antonio y los tres módulos. Pulsar **Demo interactiva** → pide usuario y contraseña → panel. (El botón principal, **Ver la demo guiada**, lleva a la demo guionizada `/demo`: es el plan B.)

## Paso 2 · Llega un pedido claro (40 s)

Antes, 20 s en **Altas**: la de «Cafetería La Brisa» está esperando. Nadie puede pedir hasta que el gerente o el encargado comprueba quién es (no hace falta aprobarla).

Desde el móvil del cliente, al bot de Telegram:

> Hola, soy del Bar La Esquina. Mándame 3 packs de agua grande y 2 cajas de cerveza rubia.

**Esperado:**
- Hermes responde con la confirmación y la referencia (texto de `message_for_customer`).
- En el proyector, sin recargar, aparece el pedido en la columna **Confirmado** con el resalte rosa y el *toast* «Nuevo pedido por Telegram».
- En el detalle se ve la burbuja con el mensaje original al lado de las líneas interpretadas, y el historial: «Recibido por Hermes» → «Confirmado automáticamente».

## Paso 3 · Llega un pedido dudoso (40 s)

> Y apúntame también 4 de birra de la buena.

**Esperado:**
- Hermes contesta que una persona lo revisa.
- El pedido aparece en **En revisión** con el motivo («No reconozco "birra de la buena"»).
- Antonio corrige en el detalle: elige el producto correcto (p. ej. «Cerveza especial 33 cl (caja de 24)») y pulsa **Confirmar pedido** → pasa a **Confirmado**.

## Paso 4 · Ruta de picking (60 s)

Primero, para lucir el algoritmo, abrir el pedido sembrado de **Restaurante El Faro** (12 líneas, ya confirmado) y pulsar **Comparar heurísticas**: tabla de las cinco con su distancia y la mejora frente al orden sin optimizar. Después, en el pedido del Bar La Esquina del paso 2, **Generar ruta** (heurística por defecto, asignada al mozo «Luis»): son pocas paradas y el paso 5 va rápido.

**Esperado:**
- La vista de la ruta muestra el plano con los pasillos, las paradas numeradas y el recorrido dibujado.
- Métricas: distancia, distancia sin optimizar y mejora en %.
- El pedido pasa a **En preparación**.

## Paso 5 · El operario en el móvil (60 s)

En el móvil del operario, entrar con la cuenta del equipo, elegir «Luis (Mozo)» (abre directamente «Mis rutas») y abrir la ruta. Pulsar **Empezar ruta**: el plano marca el tramo hasta la primera parada. Para cada parada: escribir o pegar el código de la ubicación que se ve en pantalla (escaneo simulado) y **Confirmar**. Probar una vez un código erróneo para que se vea el aviso.

**Esperado:** al confirmar la última parada, la ruta queda **Completada**, el pedido pasa solo a **Preparado** y en **Inventario** el stock de agua y cerveza ha bajado, con sus movimientos «Salida por pedido PED-xxxx».

## Paso 6 · El cliente pregunta (30 s)

> ¿Cómo va mi pedido?

**Esperado:** Hermes responde «Tu pedido PED-xxxx está preparado, pendiente de salir». Antonio pulsa **Salir a reparto** en el panel; si el cliente vuelve a preguntar, Hermes dice «En reparto».

## Paso 7 · Cierre (20 s)

Volver a **Resumen**: pedidos de hoy por estado, cuántos se confirmaron solos, metros de picking ahorrados frente al orden sin optimizar (con la etiqueta «simulación») y productos bajo mínimo.

## Plan B (si falla Telegram o Hermes)

`scripts/simular_hermes.sh telegram` pide el alta de una cuenta de prueba (hay que aprobarla en **Altas**) y, al repetirlo, hace el pedido claro. Después, `... telegram dudoso` y `... telegram estado` envían exactamente las mismas peticiones que el bot. El panel se comporta igual.
