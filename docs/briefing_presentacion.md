# DawnArc · Lo que necesitas saber para preparar la presentación final

> Para la sesión de Claude que prepara la presentación con Blas. Resume el proyecto, lo que está construido y cómo enseñarlo. Si algo no cuadra con este documento, pregunta a Blas: él ha estado en todo el desarrollo.

## 1. De qué va

- **Asignatura:** *Transformación Digital y Emprendimiento* (UMA, Grupo L, 2026). Es un proyecto académico.
- **La empresa, ficticia:** **DawnArc Logistics Solutions**, o simplemente DawnArc. Los documentos antiguos dicen «DawnArc Technologies»; ese nombre ya no se usa. El lema es «DawnArc. Ilumina tu negocio.».
- **Qué vende:** un servicio en la nube (SaaS, de pago mensual por módulo) que **moderniza la logística de las pymes módulo a módulo**, sin obligarlas a cambiar lo que ya les funciona.
- **Cliente:** pymes distribuidoras con almacén propio y reparto directo, sin departamento de informática. Trabajan con Excel, papel, llamadas y WhatsApp, o con un ERP (SAP, por ejemplo) que no cubre el almacén.
- **Protagonista:** **Antonio**, de 47 años, gerente de una distribuidora de alimentación y bebidas de Málaga con unos 20 empleados. Es inventado: está en el mapa de empatía (`docs/contexto/mapa_empatia.png`).
- **Tono:** la presentación es **comercial**, como si se la vendiéramos a Antonio. Se habla de beneficios (control, eficiencia, simplicidad), no de tecnología.

### Los tres módulos del producto

| Módulo | Qué hace | En la demo |
|---|---|---|
| **APP-01 · WMS** | Inventario en tiempo real, ubicaciones y escaneo desde el móvil | Inventario con movimientos; el operario confirma cada ubicación (escaneo simulado escribiendo el código) |
| **APP-02 · Rutas** | Ruta de picking optimizada dentro del almacén | Cinco heurísticas, el plano con la ruta dibujada y la comparación con el recorrido sin optimizar. El reparto con mapas no está en la demo |
| **APP-03 · Agente autónomo de IA** | Recibe los pedidos por chat, los entiende y los registra solo | Bot de Telegram real que da de alta clientes, toma pedidos y dice cómo van |

Los tres funcionan por separado o juntos. Lo que nos diferencia es tener **el flujo completo, del pedido a la preparación, en una sola plataforma**, barato y por módulos.

El modelo de negocio completo (los 9 bloques del Canvas, socios, costes e ingresos) está en `docs/contexto/canvas.md`. Lo que falta validar es el precio por módulo, los resultados en pilotos reales, si la formación se cobra aparte y la dependencia de APIs de terceros.

## 2. Lenguaje: qué decir y qué no

- **«Agente autónomo de IA», nunca «Hermes».** Por dentro, el agente usa Hermes Agent, un *framework* de agentes de código abierto que corre en nuestro servidor. Blas no quiere nombrarlo en la presentación: «Hermes» no vende, «agente autónomo de IA» sí. Si alguien pregunta, lo explica Blas. No lo pongas en diapositivas ni en notas del orador.
- **Todo es ficticio.** La empresa, los clientes (Bar La Esquina, Restaurante El Faro, Cafetería La Brisa…), los teléfonos y los productos. Ninguna página ni diapositiva debe sugerir que son datos reales. Cada página de la demo lleva el pie «DawnArc es una empresa ficticia · Proyecto académico TDE · UMA 2026 · Datos de demostración».
- **Canal:** el producto admite **WhatsApp y Telegram**. La demo en vivo va por **Telegram**, porque en la demo no hay número de WhatsApp. No digas que la demo en vivo es «por WhatsApp».
- **Cifras de ahorro:** llevan la etiqueta «simulación». Usa las de la demo actual (sección 5), no la del Canvas antiguo (más abajo).

## 3. Lo que hay construido (y funciona)

Todo está desplegado en un servidor propio con HTTPS: **https://62.83.175.55.sslip.io**

| Pieza | Dirección | Para qué sirve en la presentación |
|---|---|---|
| **Landing** (web pública) | `/` | Portada comercial. Arriba, el botón destacado **«Ver la demo guiada»**; debajo, **«Demo interactiva»** y **«Pruébalo en Telegram»** |
| **Demo guiada** | `/demo` | Recorrido guionizado de unos 2 minutos, sin usuario. Ideal para proyectar o como plan B |
| **Demo interactiva** (el panel real) | `/panel/` (pide iniciar sesión) | El producto de verdad: pedidos, altas, inventario, rutas y la app del mozo |
| **Bot de Telegram** | `@dawnarc_orders_bot` | El agente autónomo de IA, de verdad. Cualquiera de la clase puede escribirle |

**Cuentas del panel:** hay dos. La de **visita** es para la clase: entra en solo lectura y ve los datos personales como «oculto». La del **equipo** elige con qué usuario actúa. **Las contraseñas las da Blas; no las escribas en ningún documento ni diapositiva.**

**Usuarios de la demo** (con la cuenta del equipo):
- Antonio, gerente;
- Marta, gestora de almacén;
- Rafa, encargado;
- Luis, Ana y Javi, mozos;
- Visitante.

Cada uno ve un menú distinto según su papel.

### 3.1 El panel (demo interactiva)

- **Resumen:** pedidos de hoy por estado, porcentaje confirmado solo, metros de picking ahorrados (etiqueta «simulación») y productos bajo mínimo.
- **Pedidos:** tablero por columnas que se actualiza solo cada 3 s. Cuando llega un pedido aparece resaltado, con el aviso «Nuevo pedido por Telegram». En el detalle se ven el mensaje original del cliente junto a las líneas interpretadas y el historial de estados.
- **Altas:** solicitudes de clientes nuevos que llegan por Telegram. El gerente o el encargado las aprueba (como cliente nuevo o asociada a uno existente) o las rechaza con un motivo. **Nadie puede pedir en nombre de un negocio hasta que el equipo lo verifica.**
- **Inventario:** stock por producto y ubicación, con alertas de mínimo y movimientos (entradas, ajustes y salidas por pedido).
- **Ruta de picking:** plano del almacén con pasillos, paradas numeradas y recorrido dibujado; distancia frente al orden sin optimizar; comparación de las cinco heurísticas.
- **Picking guiado:** simulador con una ruta de ejemplo que explica paso a paso cómo decide cada heurística.
- **Mis rutas** (móvil del mozo): «Empezar ruta», el plano marca el siguiente tramo y en cada parada escribe el código de la ubicación (escaneo simulado) y pulsa «Confirmar». Si el código es erróneo, avisa. Al terminar, el stock baja solo.

### 3.2 Estados de un pedido

**En revisión** → **Confirmado** → **Preparándose en el almacén** → **Preparado, pendiente de salir** → **En reparto** → **Entregado**. Un pedido puede pasar a **Cancelado** desde «En revisión» o desde «Confirmado».

**Confirmación automática:** un pedido que llega por el agente **se confirma solo** si se cumplen todas estas condiciones:
- el cliente está verificado;
- todos los productos están claros;
- hay stock;
- el agente no ha marcado dudas.

Si falla cualquiera, queda **En revisión** con el motivo en lenguaje normal («No reconozco "birra de la buena"»). **Nunca se confirma solo un pedido dudoso**: es un buen argumento de confianza, porque siempre hay una persona detrás de la IA.

### 3.3 El agente autónomo de IA (bot de Telegram)

1. **Primer mensaje de un desconocido:** el bot le envía una plantilla para rellenar en un solo mensaje (negocio, CIF, dirección, ciudad, contacto y teléfono).
2. **El cliente la envía:** el bot dice que **el alta queda pendiente de aprobación** y que recibirá la confirmación por el mismo chat. En el panel aparece en **Altas**.
3. **El equipo aprueba:** en menos de 15 s **el propio agente le escribe** que su alta se ha completado y que ya puede pedir. Si se rechaza, le explica el motivo y le reenvía la plantilla.
4. **Pedidos en lenguaje natural:** «mándame 3 packs de agua y 2 cajas de cerveza rubia». El agente traduce el mensaje a productos del catálogo, registra el pedido y contesta con la referencia y el estado.
5. **«¿Cómo va mi pedido?»:** responde con el estado real.
6. **Lo de siempre:** a un cliente verificado le saluda por el nombre del negocio y le propone sus productos habituales.

**Seguridad, para cuando pregunten:**
- **Identidad:** el agente no pregunta nunca «¿quién eres?». La identidad la pone Telegram, así que un cliente no puede hacerse pasar por otro.
- **Grupos:** solo atiende en chats privados.
- **Comandos de administración:** solo los ve y los usa el administrador.
- **Alcance del agente:** solo puede usar cinco herramientas de la API de DawnArc. No tiene terminal, archivos, web ni nada más.

## 4. Cómo encajan los componentes

```
 Cliente (Telegram)                         Equipo (navegador / móvil)
        │                                              │
        ▼                                              ▼
 Agente autónomo de IA ──API privada──▶  DawnArc (servidor en la nube)
 (en el mismo servidor)  clave secreta    ├─ Pedidos: interpreta, confirma o manda a revisión
        ▲                                 ├─ Altas: verificación de clientes nuevos
        └──── avisos de alta ─────────────├─ Almacén: stock, ubicaciones, rutas de picking
                                          ├─ Panel web (gerente, encargado, gestor)
                                          └─ App del mozo (móvil)
```

- Un solo servicio web (Python/FastAPI) con base de datos SQLite. El panel se actualiza solo, sin recargar.
- La API del agente **no está expuesta a internet**: solo el agente, desde el mismo servidor y con una clave secreta, puede usarla.
- Por seguridad, la aplicación no tiene salida a internet. Los avisos al cliente los envía el agente.
- **La IA se usa donde aporta: entender el lenguaje del cliente.** Las decisiones de negocio (confirmar, stock, rutas) las toma el sistema con reglas claras, y lo dudoso lo revisa una persona.
- **Versión real frente a demo:**
  - **Nube:** el Canvas habla de Microsoft Azure, Azure OpenAI, la API oficial de WhatsApp (Meta) y Google Maps. La demo corre en un único servidor propio.
  - **Escaneo:** en la demo se simula escribiendo el código de la ubicación.
  - **Reparto:** el reparto con mapas no está en la demo.

## 5. Las rutas de picking (el argumento cuantitativo)

- **Qué es el picking:** recoger en el almacén los productos de un pedido. El plano es de pasillos paralelos, y la distancia se calcula de forma exacta sobre ese plano.
- **Las cinco heurísticas clásicas** de la literatura:
  - **Forma de S:** recorre entero cada pasillo con productos.
  - **Retorno:** entra y sale de cada pasillo por el mismo lado.
  - **Punto medio:** recoge cada mitad del almacén desde su lado.
  - **Mayor espacio:** no recorre el tramo vacío más largo de cada pasillo.
  - **Combinada:** en cada pasillo elige la mejor opción.
- **La cifra de la demo:** en el pedido de **Restaurante El Faro** (12 paradas), la mejor ruta mide **149,6 m frente a 260,8 m** del recorrido sin optimizar: **un 43 % menos**. Son datos simulados.
- **Pedidos pequeños:** con 2 productos (el del Bar La Esquina) no hay mejora que enseñar. Por eso se luce con El Faro.
- **El 71,5 % del Canvas** (400,8 m frente a 1405,2 m) sale del prototipo de una entrega anterior, con otros datos. **En la presentación usa el 43 %**, que es lo que se ve en pantalla. Si quieres citar el otro, confírmalo con Blas.
- **Más detalle:** `docs/spec_almacen_picking.md` (geometría y heurísticas).

## 6. La demo guiada (`/demo`)

1. **Pantalla de carga:** avisa de que es una simulación con datos ficticios y que no se conecta al sistema en vivo.
2. **Pantalla dividida:** a la izquierda, un móvil con un chat de estética de mensajería (sin marcas); a la derecha, el panel. Arriba va el esquema **Cliente → Agente autónomo de IA → API DawnArc → Pedidos → Almacén → App del mozo**, con la pieza activa en rosa. Abajo, un subtítulo explica cada paso.
3. **Las 9 escenas:**
   1. Son las 8:00 y Antonio abre el resumen.
   2. Escribe el Bar La Esquina.
   3. El agente entiende el pedido.
   4. El pedido se confirma solo y aparece en el panel.
   5. Un pedido dudoso («birra de la buena») va a revisión.
   6. Se genera la ruta y se comparan las heurísticas (el −43 %).
   7. **El móvil pasa a ser el del mozo**, que confirma las paradas.
   8. La ruta se completa y el stock baja solo.
   9. **Vuelve el chat:** «¿cómo va mi pedido?» → «Preparado, pendiente de salir».
4. **Cierre:** se repite el aviso de simulación, con botones para probar la demo interactiva y el bot.
5. **Controles:** reproducir y pausar, anterior y siguiente, flechas del teclado y espacio. Tiene modo claro y oscuro.

## 7. Guion de la demo en vivo (4–5 min)

El guion completo, con lo que se espera ver en cada paso, está en `docs/guion_demo.md`. Resumen:

1. **La web (20 s):** landing y botón «Demo interactiva» para entrar al panel.
2. **Altas (20 s):** la de «Cafetería La Brisa» espera verificación. Nadie pide en tu nombre.
3. **Pedido claro (40 s):** desde Telegram, «Hola, soy del Bar La Esquina. Mándame 3 packs de agua grande y 2 cajas de cerveza rubia». Aparece solo en **Confirmado**.
4. **Pedido dudoso (40 s):** «Y apúntame también 4 de birra de la buena». Queda **En revisión**, Antonio elige el producto y lo confirma.
5. **Ruta (60 s):** en El Faro, «Comparar heurísticas» (el −43 %); en el pedido del Bar La Esquina, «Generar ruta» para Luis.
6. **El mozo (60 s):** en el móvil, Luis abre «Mis rutas» → «Empezar ruta» → confirma las paradas (y prueba una vez un código erróneo). El pedido queda **Preparado** y el stock baja.
7. **El cliente pregunta (30 s):** «¿Cómo va mi pedido?». Contesta el estado real. Antonio pulsa «Salir a reparto».
8. **Cierre (20 s):** vuelta al **Resumen**.

**Plan B:** si falla el bot o la red, la **demo guiada** (`/demo`) cuenta la misma historia sin depender de nada. También está `scripts/simular_hermes.sh`, que envía al panel las mismas peticiones que el bot.

**Antes de clase (lo hace Blas):** reiniciar los datos de la demo, darse de alta en el bot como Bar La Esquina y aprobar el alta asociándola a ese cliente. Instrucciones en `docs/guion_demo.md`, «Preparación».

## 8. Preguntas que pueden salir

- **¿La IA puede equivocarse?** Sí. Por eso solo confirma sola lo que está claro; lo dudoso lo revisa una persona, con el motivo escrito.
- **¿Alguien puede pedir en nombre de otro?** No. El equipo verifica cada negocio antes del primer pedido, y la identidad la pone Telegram, no lo que diga el cliente.
- **¿Hay que cambiar el ERP o el Excel?** No. Se contrata módulo a módulo; la integración con el ERP es opcional.
- **¿Cuánto cuesta?** Suscripción mensual por módulo, sin inversión inicial. El precio aún no está fijado: es una de las hipótesis por validar.
- **¿Qué IA usáis?** Un agente autónomo que solo puede hacer cinco cosas concretas en nuestra API. Si preguntan el nombre o el modelo, responde Blas.
- **¿Y el RGPD?**
  - Los datos personales solo los ven los roles que los necesitan; la cuenta de visita los ve como «oculto».
  - El agente no guarda datos de clientes en su memoria.
  - El Canvas recoge el cumplimiento del RGPD y del Reglamento europeo de IA.

## 9. Material útil del repositorio

- **Marca** en `marca/`: logos para fondo claro y oscuro, símbolo, favicons, fuentes (Montserrat para la marca y Noto Sans para el texto) y colores en `marca/tokens.css`. Hay rosa neón, noche, índigo, violeta y el degradado del sol.
- **`docs/guia_estilo.md`:** colores de los estados y componentes.
- **`docs/contexto/canvas.md` y `canvas.png`:** el modelo de negocio.
- **`docs/contexto/mapa_empatia.png`:** Antonio.
- **`docs/guion_demo.md`:** el guion de la demo en vivo.
- **Capturas:** lo más fiable es hacerlas tú sobre la web desplegada. La cuenta de visita es la que se enseña en clase.
