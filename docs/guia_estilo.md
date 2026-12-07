# Guía de estilo de DawnArc

Sale de la marca definitiva (logo de Ángel, `marca/dawnarc-logo-original-angel.png`) y de la última presentación del grupo (plan de validación del PMV). Dos ambientes, una sola marca:

- **Landing y momentos de marca** → *synthwave*: fondo morado nocturno, sol degradado, rosa neón y rejilla en perspectiva.
- **Panel de trabajo** → *corporativo limpio*: fondo claro, tarjetas blancas con barra de color a la izquierda, el mismo rosa como acento. Con modo oscuro.

`marca/tokens.css` contiene todas las variables listas para copiar a `static/panel/styles.css` y `static/landing/landing.css`.

## 1. Logo

| Archivo | Uso |
|---|---|
| `dawnarc-logo.svg` / `.png` | Logo completo sobre fondo claro (versión de Ángel redibujada en vector) |
| `dawnarc-logo-fondo-oscuro.svg` / `.png` | Logo completo sobre fondo oscuro (eslogan en rosa claro) |
| `dawnarc-simbolo.svg` / `.png` | Solo sol + arco: cabecera del panel, iconos, cargas |
| `dawnarc-favicon.svg`, `favicon-32/180/512.png` | Favicon, icono de la PWA y del móvil |
| `dawnarc-logo-original-angel.png` | Original de referencia. No se usa en la web (tiene el recorte con halo) |
| `hermes/dawnarc-hermes-pfp.*` | Foto de perfil del bot de WhatsApp (Hermes con el sol de DawnArc) |

Reglas: no deformar, no recolorear, no añadir sombras. Margen libre alrededor ≥ la altura de la «D». Tamaño mínimo del logo completo: 160 px de ancho; por debajo, usar el símbolo. El nombre se escribe siempre **DawnArc** (en texto corrido) y **DAWNARC** solo dentro del logo.

## 2. Colores

### 2.1 Marca (logo y landing)

| Token | Hex | Uso |
|---|---|---|
| `--da-night` | `#0B0620` | Fondo más oscuro, cielo alto |
| `--da-indigo` | `#1E0A45` | Fondo medio |
| `--da-violet` | `#3A0F5E` | Horizonte, brillo |
| `--da-pink` | `#F625A1` | Acento principal (botones, enlaces destacados) |
| `--da-neon` | `#FF2E93` | Brillos, líneas de la rejilla |
| `--da-pink-soft` | `#FF7DBA` | Textos rosas sobre oscuro, horizonte |
| `--da-name` | `#FDC1EF` | Color del nombre DAWNARC |
| `--da-sun` | degradado `#FFE600 → #FFA30F → #FF6A1F → #FB0D69` | Sol, elementos «amanecer» |
| `--da-magenta` | `#920158` | Eslogan sobre claro |

### 2.2 Panel (como la presentación del PMV)

| Token | Claro | Oscuro | Uso |
|---|---|---|---|
| `--bg` | `#F7F9FD` | `#0B0620` | Fondo de la página |
| `--surface` | `#FFFFFF` | `#1A1236` | Tarjetas, tablas |
| `--surface-2` | `#EAF2F9` | `#251B43` | Bandas, cabeceras de tabla, recuadros de nota |
| `--sidebar` | `#120D2C` | `#120D2C` | Barra lateral (siempre oscura) |
| `--text` | `#162237` | `#F1E7FF` | Texto principal |
| `--muted` | `#7A879B` | `#A6A1B8` | Texto secundario |
| `--border` | `#DCE4F0` | `#40315C` | Bordes |
| `--accent` | `#F625A1` | `#FF4FB0` | Acento (botón primario, foco) |
| `--accent-text` | `#C2187A` | `#FF7DBA` | Enlaces y texto en rosa (cumple contraste AA) |
| `--teal` | `#28C7BA` | `#3FD8CB` | Correcto, completado |
| `--blue` | `#5BA5F7` | `#7DB8FA` | Información, en curso |
| `--orange` | `#FF973A` | `#FFAD62` | Aviso, revisión |
| `--red` | `#E5484D` | `#FF6B70` | Error, cancelado, faltante |

El rosa `#F625A1` sobre blanco **no** llega a contraste AA para texto pequeño: úsalo en fondos de botón (texto blanco en negrita ≥ 14 px) o en elementos grandes; para texto rosa, `--accent-text`.

## 3. Tipografía

| Uso | Fuente | Peso | Tamaño |
|---|---|---|---|
| Todo el texto (títulos y cuerpo) | **Noto Sans** (la de la presentación) | 400 / 600 / 700 / 800 | base 15 px en panel, 17 px en landing |
| Etiquetas de marca, *kickers* («CAPÍTULO 1», «LOGISTICS SOLUTIONS») | **Montserrat** | 800, MAYÚSCULAS, `letter-spacing: .28em` | 11–13 px |
| Números de KPIs | Noto Sans | 800, `font-variant-numeric: tabular-nums` | 32–40 px |

Fuentes en `marca/fuentes` (licencia OFL); se sirven desde `/static/fonts`. Sin Google Fonts ni CDN.

Escala: 12 · 13 · 15 · 17 · 20 · 24 · 32 · 40 · 56. Interlineado 1,5 en cuerpo, 1,15 en títulos.

## 4. Espaciado, formas y sombras

- Rejilla de 4 px: 4 · 8 · 12 · 16 · 24 · 32 · 48 · 64.
- Radios: 6 px (inputs, pills pequeñas), 10 px (tarjetas), 16 px (paneles grandes), 999 px (pills).
- Sombras mínimas: `0 1px 2px rgb(22 34 55 / .06), 0 4px 12px rgb(22 34 55 / .05)`. En oscuro, sin sombra: borde.
- Ancho máximo del contenido del panel: 1280 px. Landing: 1120 px.

## 5. El sello de la presentación (reutilizar en el panel)

- **Tarjeta con barra de acento**: tarjeta blanca, borde `--border`, radio 10 px y una barra vertical de 4 px a la izquierda del color de su categoría.
- **Kicker + título**: encima de cada título de sección, un kicker en Montserrat rosa (`--accent-text`), p. ej. «PEDIDOS · EN DIRECTO».
- **Pills**: etiquetas redondeadas con fondo de color y texto blanco en negrita para claves (`APP-01`, `H-03`).
- **Puntos numerados**: círculo de color con un número blanco dentro (pasos, paradas de la ruta).
- **Recuadro de nota**: fondo `--surface-2`, radio 10 px, para avisos («Datos de prueba», «Simulación»).

## 6. Landing (synthwave)

- Fondo: degradado vertical `--da-night → --da-indigo → --da-violet` hasta el horizonte; debajo, suelo `#140834` con **rejilla de cuadrados en perspectiva** en `--da-neon` y horizonte recto con una ligera curvatura solo en los extremos (guiño al efecto CRT del logo). Se puede hacer con SVG o con `linear-gradient` + `perspective` en CSS; sin imágenes pesadas.
- Hero: logo para fondo oscuro, lema «Ilumina tu negocio» y dos botones: **Ver la demo** (primario, `--da-pink`) y **Pide por WhatsApp** (secundario, contorno `--da-pink-soft`).
- Secciones (en este orden): el problema (el día de Antonio) · la solución (tres módulos) · cómo funciona (4 pasos: pide por WhatsApp → se registra solo → ruta óptima → stock al día) · una cifra (71,5 % con la nota «pedido simulado del prototipo») · modelo (suscripción mensual por módulo, sin inversión inicial) · vídeo del anuncio (si existe `static/img/anuncio.mp4`) · pie con el aviso de proyecto ficticio.
- Animación permitida: el sol sube unos píxeles al cargar y la rejilla se desplaza lentamente. Respeta `prefers-reduced-motion`.

## 7. Panel

- Estructura: barra lateral oscura (`--sidebar`) con el símbolo, el nombre y la navegación (Resumen, Pedidos, Inventario); cabecera con el título de la vista, el selector de usuario y el interruptor claro/oscuro; contenido.
- Móvil (`#/m/:id`): sin barra lateral; una sola columna; botones de 48 px de alto mínimo; legible a 360 px.
- Estados vacíos con una frase útil («Aún no hay pedidos. Escribe al WhatsApp de la demo para crear uno.»).
- Un pedido nuevo que llega por *polling* entra con una animación breve (resalte rosa que se desvanece en 2 s) y un *toast* «Nuevo pedido por WhatsApp · PED-0042».

## 8. Componentes y clases CSS (contrato con las vistas)

Las vistas de Pedidos y Almacén usan **solo** estas clases; Web las implementa.

| Clase | Qué es |
|---|---|
| `.page`, `.page-header`, `.kicker`, `.page-title` | Estructura de una vista |
| `.grid-2`, `.grid-3`, `.grid-4`, `.stack`, `.row` | Disposición (gap 16 px) |
| `.card`, `.card--accent-{pink,teal,blue,orange,red}`, `.card-title` | Tarjeta con barra de color |
| `.kpi`, `.kpi-value`, `.kpi-label` | Tarjeta de indicador |
| `.btn`, `.btn--primary`, `.btn--ghost`, `.btn--danger`, `.btn--lg` | Botones |
| `.input`, `.select`, `.field`, `.field-label` | Formularios |
| `.table`, `.table--compact` | Tablas (cabecera `--surface-2`, filas con borde inferior) |
| `.pill`, `.pill--{pink,teal,blue,orange,red,grey}` | Etiquetas |
| `.badge-status` (lo genera `statusBadge()`) | Estado de pedido o ruta |
| `.board`, `.board-col`, `.board-card` | Tablero kanban de pedidos |
| `.note` | Recuadro de nota |
| `.timeline`, `.timeline-item` | Historial de eventos |
| `.chat-bubble` | Mensaje original de WhatsApp (burbuja verde suave `#DCF8C6`, texto `--text`) |
| `.empty` | Estado vacío |
| `.dot` | Punto numerado |
| `.highlight-new` | Animación de entrada de un elemento nuevo |

## 9. Colores de estado

| Estado | Color | Pill |
|---|---|---|
| `PENDIENTE_REVISION` | naranja | «En revisión» |
| `CONFIRMADO` | azul | «Confirmado» |
| `EN_PREPARACION` | rosa | «En preparación» |
| `PREPARADO` | turquesa | «Preparado» |
| `EN_REPARTO` | azul | «En reparto» |
| `ENTREGADO` | gris | «Entregado» |
| `CANCELADO` | rojo | «Cancelado» |
| Ruta `GENERADA` / `EN_CURSO` / `COMPLETADA` / `ANULADA` / `RECALCULADA` | azul / rosa / turquesa / rojo / gris | |
| Línea faltante | rojo | «Faltante» |

## 10. Tono de los textos

Español de España, tuteando, frases cortas, sin tecnicismos: «Confirmar pedido», «Generar ruta», «Escanea la ubicación». Los números con coma decimal y punto de miles (1.405,2 m). Fechas como «9 dic, 10:31». Nunca prometer resultados no medidos: el 71,5 % siempre con «en una simulación».
