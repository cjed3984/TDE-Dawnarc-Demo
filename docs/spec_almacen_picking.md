# Especificación del módulo de almacén y rutas de picking

> **Lee primero este bloque.** Debajo va la especificación original del prototipo de picking de la segunda entrega, que sigue siendo válida para la geometría, las heurísticas, la asignación de ubicaciones y las pruebas (§5 a §9 y §16). En la demo el prototipo deja de ser una aplicación aparte y pasa a ser el módulo **Almacén** del sistema DawnArc, así que estas adaptaciones **prevalecen** sobre el texto original cuando choquen.

## A. Adaptaciones para la demo (prevalecen)

| Original | En la demo |
|---|---|
| Paquetes `picking.routing`, `picking.warehouse` | `dawnarc.routing` (heurísticas) y `dawnarc.warehouse.geometry` (layout y distancias). Siguen siendo **solo biblioteca estándar** y sin acceso a BD ni API |
| `picking.allocation` | `dawnarc.warehouse.allocation` |
| Tablas `orders` y `order_lines` propias | Son del módulo **Pedidos** (ver `CLAUDE.md` §8). Almacén solo las **lee**. Los pedidos se crean por la integración con Hermes o desde el panel de Pedidos, no por la API de almacén |
| `POST /api/orders` y vistas `#/orders` | No los hace Almacén. El botón «Generar ruta» del detalle de pedido (Pedidos) llama a `POST /api/warehouse/orders/{id}/routes` |
| D9 (la ruta no toca el stock) | **Sustituida**: al confirmar la última parada, en una sola transacción, se crean los `stock_movements` `SALIDA_PEDIDO`, se descuenta `inventory` y se llama a `orders.service.mark_prepared()` |
| D10 autenticación simulada | Se mantiene (`X-User-Id`) **detrás** del usuario y contraseña de Caddy |
| D11 sin datos de cliente | Almacén sigue sin manejar datos de cliente (solo `reference` del pedido) |
| Seed propio (§14) | Lo hace el núcleo en `dawnarc/seed.py` con productos con nombre. Layout de la demo: **6 pasillos × 20 posiciones × 2 lados**, `location_length=1.2`, `aisle_spacing=5.0`, `depot_x=0` (se ve mejor en el proyector). El layout de 10 × 30 queda para las pruebas de rendimiento |
| CLI (§15) | Fuera de alcance |
| §21 «no añadir Docker ni despliegue» | Docker y Caddy son del núcleo; el módulo de almacén no los toca |
| Estructura de carpetas (§4) y frontend (§13) | Los de `CLAUDE.md` §5 y §7.3. Vistas: `#/stock`, `#/routes/:id`, `#/m/:id` |
| Tablas (§10) | Las de `CLAUDE.md` §8 prevalecen: `min_stock` está en `products` (no en `inventory`), `products` no tiene `description` y se añade `stock_movements`. `picking_routes` y `picking_route_stops` quedan como en el §10 |
| Prefijo de la API `/api/...` | `/api/warehouse/...` (salvo `GET /api/heuristics`) |
| Anular ruta (no definido) | Al anular la ruta activa de un pedido, en la misma transacción se llama a `orders.service.mark_route_cancelled()` (pedido → `CONFIRMADO`, se puede generar otra). Recalcular no cambia el estado del pedido |
| Cobertura (§16) | Se mide con `coverage` (dependencia de desarrollo): `coverage run -m pytest tests/routing tests/warehouse && coverage report --include='*/routing/*,*/allocation.py' --fail-under=90` |
| Vista móvil | Además de `#/m/:id`, `#/m` lista las rutas `GENERADA`/`EN_CURSO` asignadas al usuario actual (con `GET /api/warehouse/routes?assigned_user_id=`), para que el operario llegue a su ruta sin teclear la URL |

## B. API del módulo de almacén

Errores y códigos HTTP como en el §11 original. Permisos según la tabla del §12 original (implementada en `dawnarc/auth.py` por el núcleo; el módulo de almacén añade sus acciones).

| Método y ruta | Descripción |
|---|---|
| `GET /api/heuristics` | Heurísticas `[{key, name, description}]` |
| `GET /api/warehouse/layout` | Layout actual y puntos de dibujo |
| `GET /api/warehouse/locations` | Ubicaciones con el producto y el stock que contienen |
| `GET /api/warehouse/products?q=&below_min=` | Productos con stock total, por ubicación y marca de bajo mínimo |
| `GET /api/warehouse/movements?product_id=&order_id=&limit=50` | Movimientos, más recientes primero |
| `POST /api/warehouse/movements` | `{product_id, location_id, quantity, reason: ENTRADA\|AJUSTE, note?}` (gestor o gerente) |
| `GET /api/warehouse/orders/{order_id}/pick-list` | Lista de preparación con faltantes (§9) |
| `POST /api/warehouse/orders/{order_id}/compare` | Todas las heurísticas sin guardar (§11) |
| `POST /api/warehouse/orders/{order_id}/routes` | Genera y guarda la ruta (usa `create_picking_route`) |
| `GET /api/warehouse/routes` · `GET /api/warehouse/routes/{id}` | Como en el §11 original |
| `POST /api/warehouse/routes/{id}/recalculate` · `PATCH /api/warehouse/routes/{id}/status` | Como en el §11 original |
| `POST /api/warehouse/routes/{id}/stops/{seq}/confirm` | Escaneo simulado; en la última parada, descuento de stock (tabla A) |

## C. Vistas

- `#/stock`: tabla de productos (código, nombre, ubicaciones, stock, mínimo; resaltado si está por debajo), buscador, formulario de entrada o ajuste y últimos movimientos.
- `#/routes/:id`: como el §13 original (plano SVG, paradas, métricas, comparar, recalcular, anular) más un enlace «Abrir en el móvil» con un QR opcional **solo si sale sin dependencias** (si no, el enlace basta).
- `#/m/:id`: como el §13 original.

---

# Especificación para generar el código del prototipo de rutas de picking

> **Destinatario de este documento: una LLM que escribirá el código.**
> Contiene todo lo necesario para construir el prototipo sin hacer preguntas: decisiones ya tomadas, estructura de carpetas, contratos de interfaz, definición exacta de los algoritmos, modelo de datos, API, pruebas y orden de trabajo.
> Deriva de `requisitos_prototipo_picking.md` (IDs `RF-PIC-xx`, `RNF-xx`). La sección 18 enlaza cada requisito con el módulo que lo cumple.

---

## 0. Instrucciones para la LLM

1. **Lee el documento completo antes de escribir código.** Las secciones 5 a 7 (geometría, contratos y heurísticas) son la parte crítica.
2. **Trabaja por fases** (sección 19). Al terminar cada fase, ejecuta `pytest` y no pases a la siguiente si hay fallos.
3. **Escribe archivos completos y ejecutables**, no pseudocódigo ni `...`.
4. **No añadas dependencias** fuera de las listadas en la sección 3.
5. **No inventes requisitos.** Si algo es ambiguo, aplica la decisión de la sección 2 y deja un comentario `# DECISIÓN:` con la referencia.
6. **Convenciones de idioma:** identificadores, nombres de módulos, campos JSON y mensajes de commit en **inglés**; docstrings, comentarios, textos de interfaz, mensajes de error y README en **español** (RNF-04).
7. **Tipado estático** en todo el código (`from __future__ import annotations`, hints completos). Funciones puras en el módulo de rutas.
8. **El módulo de rutas (`picking.routing`) no puede importar** FastAPI, SQLAlchemy ni nada de `api/` o `persistence/` (RNF-01).
9. **Prohibido** usar aprendizaje automático o métodos exactos (programación lineal, branch and bound, etc.) en el código del producto (RF-PIC-16). Excepción: un resolvedor exacto por fuerza bruta **solo dentro de `tests/`**, como oráculo de verificación.
10. Al terminar, entrega un `README.md` con instalación, ejecución, descripción de las heurísticas y limitaciones.

---

## 1. Qué se construye

Un prototipo que, dado un **pedido** (líneas de producto y cantidad) y un **plano de almacén** de pasillos paralelos:

1. genera la **lista de preparación** (cada línea con su ubicación),
2. **calcula la ruta de picking** con una heurística clásica elegida (forma de S, retorno, punto medio, mayor espacio, combinada),
3. muestra la **ruta ordenada, la distancia total y la mejora frente al orden sin optimizar**, sobre el plano y desde el móvil,
4. **guarda** la ruta, y permite seguirla confirmando cada parada por escaneo simulado.

Fuera de alcance: reparto/Google Maps, agente de IA/WhatsApp, muelles, inventario, ERP real, IoT, pick to light, SaaS, batch picking, asignación de ubicaciones de almacenamiento, stock de reserva/torito.

---

## 2. Decisiones adoptadas

Cierran las dudas abiertas del documento de requisitos. Son modificables, pero el código debe seguirlas tal cual.

| # | Duda de los requisitos | Decisión |
|---|---|---|
| D1 | Plano del almacén (no descrito en el PDF) | Se usa un **almacén de pasillos paralelos con dos pasillos transversales** (uno frontal y uno trasero), el modelo clásico de la literatura. Dimensiones configurables; por defecto 10 pasillos × 30 posiciones × 2 lados. Sin zonas de palés ni frigorífico. |
| D2 | Dónde vive el algoritmo | En un **paquete independiente** `picking.routing`, con interfaz pura (sección 6). El WMS simulado (`persistence` + `service`) le pasa datos y recibe la ruta. |
| D3 | Heurística por defecto | `combined` (configurable por variable de entorno `PICKING_DEFAULT_HEURISTIC`). |
| D4 | Criterio de éxito | **Distancia recorrida en metros** y **% de mejora** frente al orden sin optimizar: `(base − ruta) / base × 100`. Puede ser negativo y se muestra tal cual (no se recorta a 0). |
| D5 | Tipo de almacén | Pasillos paralelos, dos pasillos transversales, depósito en el pasillo frontal. Una sola planta. |
| D6 | Punto de inicio y fin | Mismo punto: el **depósito** (zona de preparación/expedición), en el pasillo transversal frontal, coordenada `depot_x` (por defecto 0). |
| D7 | Stock insuficiente | Si el stock total del producto es menor que la cantidad pedida, la línea se marca **FALTANTE** y se excluye de la ruta. No hay picking parcial. |
| D8 | Producto en varias ubicaciones | Se elige la ubicación con stock suficiente **más cercana al depósito**; si ninguna sola basta, se reparte con criterio voraz por cercanía. |
| D9 | Descuento de stock | El módulo de rutas es **solo lectura** sobre inventario (matriz CRUD). La confirmación de recogida **no** descuenta stock. |
| D10 | Autenticación | **Simulada**: cabecera `X-User-Id`. Sin contraseñas ni JWT. La interfaz tiene un selector de usuario. |
| D11 | Datos personales | Pedido solo tiene `reference` (texto opaco). **Ningún dato de cliente** (RNF-05). |
| D12 | Borrado | No existe ningún endpoint `DELETE` ni borrado físico de rutas (RF-PIC-22). |

---

## 3. Stack y convenciones

| Aspecto | Elección |
|---|---|
| Lenguaje | Python ≥ 3.11 |
| Backend | FastAPI + Uvicorn |
| Validación | Pydantic v2 |
| Persistencia | SQLAlchemy 2.0 (estilo declarativo tipado) + SQLite (`data/picking.db`) |
| Frontend | HTML + CSS + JavaScript vanilla, **sin paso de build**, servido como estáticos por FastAPI. Plano dibujado con SVG. Responsive (móvil primero). |
| Pruebas | pytest, hypothesis, httpx (TestClient) |
| Calidad | ruff (lint + format), mypy (modo `--strict` en `picking.routing`) |
| Empaquetado | `pyproject.toml` (PEP 621), layout `src/` |

**Dependencias de ejecución:** `fastapi`, `uvicorn[standard]`, `sqlalchemy>=2.0`, `pydantic>=2`.
**Dependencias de desarrollo:** `pytest`, `hypothesis`, `httpx`, `ruff`, `mypy`.
`picking.routing` y `picking.warehouse` usan **solo la biblioteca estándar**.

**Variables de entorno:**

| Variable | Defecto | Uso |
|---|---|---|
| `PICKING_DB_URL` | `sqlite:///data/picking.db` | Base de datos |
| `PICKING_DEFAULT_HEURISTIC` | `combined` | Heurística por defecto |
| `PICKING_SEED` | `42` | Semilla de datos de prueba |

---

## 4. Estructura del proyecto

```
picking-prototype/
├── README.md
├── pyproject.toml
├── Makefile                      # install, run, seed, test, lint, demo
├── .gitignore
├── data/                         # picking.db (ignorado por git)
├── docs/
│   └── heuristics.md             # explicación de cada heurística con dibujos ASCII
├── src/
│   └── picking/
│       ├── __init__.py
│       ├── config.py             # lee variables de entorno
│       ├── warehouse/            # SOLO stdlib
│       │   ├── __init__.py
│       │   ├── layout.py         # WarehouseLayout
│       │   └── distance.py       # distancia analítica entre puntos de la red
│       ├── routing/              # SOLO stdlib · núcleo del prototipo (RNF-01)
│       │   ├── __init__.py       # expone compute_route, compare_heuristics, HEURISTICS
│       │   ├── types.py          # PickPoint, Waypoint, Route, Stop
│       │   ├── base.py           # utilidades comunes (agrupar por pasillo, dedupe, visitas)
│       │   ├── baseline.py       # orden sin optimizar
│       │   ├── s_shape.py
│       │   ├── return_.py
│       │   ├── midpoint.py
│       │   ├── largest_gap.py
│       │   ├── combined.py
│       │   ├── two_sided.py      # rutina común de punto medio y mayor espacio
│       │   ├── registry.py       # HEURISTICS: dict[str, Callable]
│       │   └── validation.py     # validate_route()
│       ├── allocation.py         # elegir ubicaciones, detectar faltantes (D7, D8)
│       ├── persistence/
│       │   ├── __init__.py
│       │   ├── db.py             # engine, SessionLocal, create_all
│       │   ├── models.py         # tablas ORM
│       │   └── repositories.py
│       ├── services/
│       │   ├── __init__.py
│       │   ├── pick_list.py      # RF-PIC-06
│       │   ├── route_service.py  # orquesta: lista → allocation → routing → guardar
│       │   └── permissions.py    # matriz de roles
│       ├── seed/
│       │   ├── __init__.py
│       │   └── generator.py      # datos de prueba reproducibles
│       ├── api/
│       │   ├── __init__.py
│       │   ├── main.py           # app FastAPI + montaje de estáticos
│       │   ├── deps.py           # sesión, usuario actual
│       │   ├── schemas.py        # modelos Pydantic de entrada/salida
│       │   ├── errors.py         # errores en español
│       │   └── routers/
│       │       ├── meta.py       # health, heuristics, layout
│       │       ├── catalog.py    # locations, products
│       │       ├── orders.py
│       │       └── routes.py
│       ├── cli.py                # python -m picking.cli ...
│       └── web/                  # frontend estático
│           ├── index.html
│           ├── styles.css
│           ├── app.js            # router por hash, llamadas a la API
│           ├── map.js            # dibujo SVG del plano y la ruta
│           └── mobile.js         # vista móvil de seguimiento
└── tests/
    ├── conftest.py
    ├── helpers/
    │   └── brute_force.py        # oráculo TSP exacto (SOLO tests)
    ├── test_layout_distance.py
    ├── test_heuristics_examples.py
    ├── test_heuristics_properties.py
    ├── test_allocation.py
    ├── test_services.py
    ├── test_api.py
    └── test_seed_reproducibility.py
```

---

## 5. Modelo geométrico y distancias

### 5.1 Plano

Todas las distancias en **metros**. Sistema de coordenadas del plano:

- `x` crece de izquierda a derecha. El pasillo `i` (0-based) está en `x = i * aisle_spacing`.
- `y` crece desde el pasillo transversal **frontal** (`y = 0`) hacia el **trasero** (`y = L`), donde `L = positions_per_aisle * location_length`.
- La posición `p` (1-based) de un pasillo está en `y = (p - 0.5) * location_length`.
- Cada posición tiene dos ubicaciones, lado `L` (izquierdo) y `R` (derecho), con **la misma coordenada** `(x, y)`: el operario recoge desde el centro del pasillo y el lado no cambia la distancia.
- El **depósito** está en `(depot_x, 0)`, sobre el pasillo transversal frontal.

La red por la que se puede caminar es **solo**:
- segmentos verticales `x = aisle_x(i)`, `0 ≤ y ≤ L`,
- segmentos horizontales en `y = 0` y `y = L`, para cualquier `x` entre el primer y el último pasillo.

### 5.2 `WarehouseLayout` (`warehouse/layout.py`)

```python
@dataclass(frozen=True)
class WarehouseLayout:
    n_aisles: int
    positions_per_aisle: int
    location_length: float = 1.2     # m a lo largo del pasillo
    aisle_spacing: float = 5.0       # m entre ejes de pasillos contiguos
    depot_x: float = 0.0

    @property
    def aisle_length(self) -> float: ...           # L
    def aisle_x(self, aisle: int) -> float: ...
    def position_y(self, position: int) -> float: ...   # position 1-based
    def validate(self) -> None: ...                # n_aisles>=1, positions>=1, longitudes>0, depot_x dentro del rango
```

### 5.3 Distancia analítica (`warehouse/distance.py`)

Un punto de la red se representa como `(x, y)`. Para dos puntos **sobre pasillos** `A=(xa, ya)` y `B=(xb, yb)`:

```
si xa == xb:      d = |ya - yb|
si no:            d = |xa - xb| + min(ya + yb, 2L - ya - yb)
```

Para el depósito `D=(depot_x, 0)` y un punto de pasillo `P=(x, y)`: `d = |depot_x - x| + y` (siempre por el frontal; nunca es más corto ir por el trasero).

Implementa `shortest_distance(layout, p, q) -> float` aceptando ambos casos (el depósito es un punto con `y == 0`; si `y == 0` y `x` no coincide con un pasillo, se trata como punto del transversal frontal).

> Prueba obligatoria: construir un grafo explícito (nodos en cruces pasillo/transversal y en cada punto) y verificar con Dijkstra que coincide con la fórmula analítica en layouts pequeños.

### 5.4 Longitud de una ruta

La distancia de una ruta es **la suma de las longitudes de sus segmentos entre waypoints consecutivos** (todos son horizontales o verticales, así que `|dx| + |dy|`). Redondear a 3 decimales solo en la salida.

---

## 6. Interfaz del módulo de rutas (`picking.routing`)

### 6.1 Tipos (`routing/types.py`)

```python
@dataclass(frozen=True)
class PickPoint:
    """Una ubicación a visitar (una por ubicación, no por línea)."""
    location_id: int
    aisle: int          # 0-based
    position: int       # 1-based
    side: str           # "L" | "R"
    y: float            # layout.position_y(position)

@dataclass(frozen=True)
class Waypoint:
    x: float
    y: float

@dataclass(frozen=True)
class Route:
    heuristic: str
    waypoints: tuple[Waypoint, ...]        # empieza y termina en el depósito
    visit_order: tuple[int, ...]           # location_id en orden de primera visita
    distance: float                        # metros
```

### 6.2 Funciones públicas (`routing/__init__.py`)

```python
HEURISTICS: dict[str, Callable[[WarehouseLayout, Sequence[PickPoint]], Route]]
# claves exactas: "s_shape", "return", "midpoint", "largest_gap", "combined"

def compute_route(layout, picks, heuristic: str) -> Route: ...
def compute_baseline(layout, picks_in_order: Sequence[PickPoint]) -> Route: ...   # orden sin optimizar
def compare_heuristics(layout, picks, heuristics: Sequence[str] | None = None) -> dict[str, Route]: ...
```

Reglas comunes:

- **Entrada duplicada:** `picks` no tiene `location_id` repetidos (si los hubiera, lanzar `ValueError`).
- **Sin picks:** devolver ruta con un único waypoint (el depósito), `distance = 0`, `visit_order = ()`.
- **Determinismo (RNF-06):** ordenar internamente por `(aisle, y, side, location_id)`. Mismos datos → misma ruta bit a bit. Sin `random`, sin `set` iterado sin ordenar.
- **Waypoints:** eliminar duplicados consecutivos idénticos. Todos los waypoints deben ser vértices de la ruta (cambios de dirección) o extremos de segmento; no hace falta un waypoint por cada pick.
- **`visit_order`:** se obtiene recorriendo los segmentos de la ruta y registrando cada pick la **primera vez** que su punto `(x, y)` queda cubierto. Picks en el mismo punto (lados L y R) se ordenan por `location_id`. Implementar como utilidad en `base.py`: `assign_visit_order(layout, waypoints, picks)`.
- Todos los picks deben quedar visitados; si no, lanzar `RuntimeError` (es un bug del algoritmo).

### 6.3 Validación (`routing/validation.py`)

```python
def validate_route(layout, picks, route) -> list[str]:
    """Devuelve lista de errores (vacía si es válida)."""
```

Comprueba: empieza y termina en el depósito; cada segmento entre waypoints es vertical sobre un pasillo existente (dentro de `[0, L]`) u horizontal en `y == 0` o `y == L`; cada pick queda cubierto por algún segmento; `distance` coincide con la suma de segmentos (tolerancia 1e-6).

---

## 7. Heurísticas: definición exacta

Notación: `k` = número de pasillos con picks; `a_1 < … < a_k` esos pasillos; `L` = longitud del pasillo; `ymax(a)` = mayor `y` de picks del pasillo `a`; `ymin(a)` = menor. Todas las rutas **empiezan y terminan en el depósito `(depot_x, 0)`**, y los desplazamientos entre pasillos se hacen por el transversal en el que se esté (frontal `y=0` o trasero `y=L`). Si `k = 0`, ruta vacía.

### 7.1 Orden sin optimizar (`baseline.py`)

Recibe los picks **en el orden de las líneas del pedido**. Ruta: depósito → pick 1 → pick 2 → … → pick n → depósito. Entre dos picks consecutivos:
- mismo pasillo: tramo directo por el pasillo;
- distinto pasillo: por el transversal que dé `min(ya + yb, 2L − ya − yb)` (empate → frontal).
Del depósito al primer pick y del último al depósito: por el frontal.

### 7.2 Retorno (`return_.py`)

Para `i = 1..k` de izquierda a derecha: desplazarse por el frontal hasta `(x_ai, 0)`, entrar hasta `ymax(a_i)` y volver a `(x_ai, 0)`. Al final, ir por el frontal al depósito.
Distancia de referencia: `Σ 2·ymax(a_i) + (x_ak − depot_x) + (x_a1 − depot_x)` con `x_ak ≥ x_a1 ≥ depot_x`; en general usar el cálculo por segmentos.

### 7.3 Forma de S (`s_shape.py`)

Desde el depósito ir por el frontal a `(x_a1, 0)`. Para `i = 1..k−1`: **recorrer el pasillo completo** (si se está en el frontal, subir de `y=0` a `y=L`; si se está en el trasero, bajar) y pasar al siguiente pasillo por el transversal en el que se haya quedado. **Último pasillo `a_k`:**
- si se llega a él por el frontal (k impar): entrar hasta `ymax(a_k)` y volver al frontal;
- si se llega por el trasero (k par): recorrerlo completo hasta el frontal.
Después, por el frontal hasta el depósito.

### 7.4 Rutina de dos lados (`two_sided.py`) — base de punto medio y mayor espacio

Cada pasillo con picks tiene un **corte** `split_a`: los picks con `y ≤ split_a` son *delanteros* (se recogen desde el frontal) y el resto *traseros* (desde el trasero).

```
def two_sided_route(layout, picks, splits: dict[int, float]) -> Route:
    si k == 1 o no existe ningún pick trasero en todo el almacén:
        devolver la ruta de retorno (return_), conservando el nombre de la heurística llamadora
    # Fase 1 — pasada frontal, de izquierda a derecha
    depósito → frontal
    para i = 2 .. k-1:
        si a_i tiene picks delanteros:
            ir a (x_ai, 0); entrar hasta el mayor y delantero; volver a (x_ai, 0)
    ir a (x_ak, 0); recorrer a_k completo hasta (x_ak, L)         # recoge TODOS los picks de a_k
    # Fase 2 — pasada trasera, de derecha a izquierda
    para i = k-1 .. 2:
        si a_i tiene picks traseros:
            ir por el trasero a (x_ai, L); entrar hasta el menor y trasero; volver a (x_ai, L)
    ir por el trasero a (x_a1, L); recorrer a_1 completo hasta (x_a1, 0)  # recoge TODOS los picks de a_1
    # Fase 3
    ir por el frontal al depósito
```

Las fases tratan `a_1` y `a_k` siempre con recorrido completo (es lo que cierra el circuito).

> Variante adoptada, documentarla en `docs/heuristics.md`. Las descripciones de la literatura difieren en detalles de los pasillos extremos; esta es la que debe implementarse.

### 7.5 Punto medio (`midpoint.py`)

`split_a = L / 2` para todos los pasillos. Llamar a `two_sided_route`.

### 7.6 Mayor espacio (`largest_gap.py`)

Para cada pasillo con picks ordenados `y_1 < … < y_m` (con `y_0 := 0`): calcular los huecos `g_0 = y_1 − 0`, `g_j = y_{j+1} − y_j` (`1 ≤ j < m`) y `g_m = L − y_m`. Sea `j*` el índice del **mayor** hueco (empate → menor `j`). Entonces `split_a = y_{j*}`:
- `j* = 0` → `split = 0`: todos los picks son traseros;
- `j* = m` → `split = y_m`: todos delanteros.
Llamar a `two_sided_route`. Dos picks en el mismo `y` no generan hueco (hueco 0).

### 7.7 Combinada (`combined.py`)

Programación dinámica sobre los pasillos con picks, de izquierda a derecha. Para cada pasillo se decide entre **recorrerlo completo** o **entrar y salir por el mismo extremo**. Estado = extremo en el que queda el operario: `F` (frontal) o `B` (trasero). Inicio: estado `F` en `(depot_x, 0)`.

Coste de procesar un pasillo `a` según el estado de entrada:

| Estado entrada | Opción | Coste vertical | Estado salida |
|---|---|---|---|
| F | retorno | `2·ymax(a)` | F |
| F | recorrer | `L` | B |
| B | retorno | `2·(L − ymin(a))` | B |
| B | recorrer | `L` | F |

Entre pasillos consecutivos con picks se suma `|x_{a_{i+1}} − x_{a_i}|` (el transversal se elige según el estado, el coste horizontal es el mismo). Coste inicial: `|x_a1 − depot_x|`. **Estado final obligatorio: F**, y coste final `|x_ak − depot_x|`. Elegir el camino de coste mínimo (**empate → preferir retorno/estado F**, para que sea determinista) y reconstruir los waypoints a partir de las decisiones.

> Propiedad garantizada por construcción: `distance(combined) ≤ min(distance(s_shape), distance(return))`. Debe cumplirse en los tests.

---

## 8. Ejemplo resuelto (fixture obligatorio de los tests)

Layout: `n_aisles=3`, `positions_per_aisle=10`, `location_length=1.0`, `aisle_spacing=5.0`, `depot_x=0.0` → `L = 10`, pasillos en `x = 0, 5, 10`.

Picks (lado `L` en todos):

| location_id | pasillo | posición | y |
|---|---|---|---|
| 1 | 0 | 9 | 8.5 |
| 2 | 1 | 8 | 7.5 |
| 3 | 2 | 5 | 4.5 |

Resultados esperados (metros):

| Heurística | Distancia | Nota |
|---|---|---|
| `return` | **61** | 17 + 5 + 15 + 5 + 9 + 10 |
| `s_shape` | **49** | recorre pasillo 0 y 1, retorno en 2 |
| `combined` | **45** | pasillo 0 recorrido, pasillo 1 retorno desde atrás, pasillo 2 recorrido |
| `midpoint` | **45** | frontal hasta x=10, recorre pasillo 2, trasero hasta x=5 (entra 2,5 y vuelve), recorre pasillo 0 |
| `largest_gap` | **45** | mismos cortes efectivos que el punto medio en este caso |
| orden sin optimizar `[3, 1, 2]` | **53** | 14,5 + 17 + 9 + 12,5 |

Con `compute_baseline` en el orden `[1, 2, 3]` la distancia es 45. Estos tests usan `pytest.approx(abs=1e-9)`.

Observación importante: **un retorno puede ser peor que el orden sin optimizar** (61 > 53). La interfaz debe mostrar la mejora negativa, no ocultarla.

---

## 9. Asignación de ubicaciones y faltantes (`allocation.py`)

Función pura que no toca la base de datos:

```python
@dataclass(frozen=True)
class LineRequest:
    line_id: int
    product_id: int
    quantity: int

@dataclass(frozen=True)
class StockEntry:
    location_id: int
    product_id: int
    stock: int

@dataclass(frozen=True)
class Allocation:
    line_id: int
    location_id: int
    quantity: int

@dataclass(frozen=True)
class Shortage:
    line_id: int
    product_id: int
    requested: int
    available: int

def allocate(lines, stock, layout, locations) -> tuple[list[Allocation], list[Shortage]]: ...
```

Algoritmo por línea, en el orden del pedido, **con un stock disponible local** (descontando lo ya asignado a líneas previas del mismo pedido que usen el mismo producto/ubicación):

1. `total = Σ stock del producto`. Si `total < quantity` → `Shortage` (D7) y se sigue con la siguiente línea.
2. Si alguna ubicación tiene `stock ≥ quantity`: elegir la de menor `shortest_distance(depósito, ubicación)`; empate por `location_id`.
3. Si no: ordenar ubicaciones con stock por distancia al depósito (empate por `location_id`) y asignar voraz hasta cubrir la cantidad (varias `Allocation` para la misma línea).

Luego `route_service` **agrupa por ubicación**: varias asignaciones a la misma ubicación forman una sola parada con varios ítems.

---

## 10. Modelo de datos (SQLAlchemy)

Todas las claves primarias son enteros autoincrementales. Fechas en UTC (`DateTime(timezone=True)`).

| Tabla | Campos |
|---|---|
| `users` | `id`, `name`, `role` (`GERENTE`, `GESTOR_ALMACEN`, `ENCARGADO`, `MOZO`) |
| `warehouse_layout` | `id`, `n_aisles`, `positions_per_aisle`, `location_length`, `aisle_spacing`, `depot_x`, `created_at`. (El prototipo usa la última fila; las rutas guardan `layout_id`.) |
| `locations` | `id`, `code` (único, ej. `P03-014-L`), `name`, `aisle`, `position`, `side`, `capacity` |
| `products` | `id`, `code` (único), `name`, `description` |
| `inventory` | `id`, `product_id`, `location_id`, `stock`, `min_stock`. Único `(product_id, location_id)` |
| `orders` | `id`, `reference` (único), `created_at` |
| `order_lines` | `id`, `order_id`, `product_id`, `quantity` (> 0) |
| `picking_routes` | `id`, `order_id`, `layout_id`, `heuristic`, `status`, `distance`, `baseline_distance`, `improvement_pct`, `waypoints` (JSON), `shortages` (JSON), `assigned_user_id` (nullable), `replaces_route_id` (nullable), `created_at`, `updated_at` |
| `picking_route_stops` | `id`, `route_id`, `seq` (desde 1), `location_id`, `items` (JSON: lista de `{line_id, product_id, product_name, quantity}`), `status` (`PENDIENTE`, `RECOGIDA`), `confirmed_at`, `confirmed_by` |

Estados de `picking_routes.status` y transiciones permitidas:

```
GENERADA   → EN_CURSO | ANULADA | RECALCULADA
EN_CURSO   → COMPLETADA | ANULADA | RECALCULADA
COMPLETADA, ANULADA, RECALCULADA → (terminales)
```

`RECALCULADA` solo se asigna al recalcular: la ruta original pasa a `RECALCULADA` y se crea otra con `replaces_route_id` apuntando a ella. Una ruta pasa sola a `EN_CURSO` al confirmar la primera parada y a `COMPLETADA` al confirmar la última.

**El módulo no escribe** en `orders`, `products`, `inventory`, `locations` ni `users` salvo la creación de pedidos por la API (RF-PIC-04) y el seed.

---

## 11. API REST

Prefijo `/api`. JSON. Errores con forma `{"detail": "mensaje en español", "code": "CODIGO_ERROR"}`. Cabecera `X-User-Id` obligatoria salvo en `/api/health`.

| Método y ruta | Descripción | Roles |
|---|---|---|
| `GET /api/health` | Estado | público |
| `GET /api/heuristics` | Lista `[{key, name, description}]` en español | todos |
| `GET /api/layout` | Layout actual + puntos de dibujo (`aisle_x[]`, `aisle_length`) | todos |
| `GET /api/users` | Usuarios (para el selector simulado) | público |
| `GET /api/locations` | Ubicaciones | todos |
| `GET /api/products` | Productos con stock por ubicación | todos |
| `POST /api/orders` | Crea pedido: `{reference, lines:[{product_id, quantity}]}` | gestor, encargado, gerente |
| `GET /api/orders` / `GET /api/orders/{id}` | Lista / detalle | todos |
| `GET /api/orders/{id}/pick-list` | Lista de preparación (RF-PIC-06): líneas con ubicación y marca `faltante` | todos |
| `POST /api/orders/{id}/routes` | Genera y guarda ruta: `{heuristic?, assigned_user_id?}` | gestor, encargado, gerente |
| `POST /api/orders/{id}/compare` | Calcula **sin guardar** todas las heurísticas (RF-PIC-13) | todos menos mozo |
| `GET /api/routes` | Lista (filtros `order_id`, `status`, `assigned_user_id`) | mozo: solo las suyas |
| `GET /api/routes/{id}` | Detalle completo (paradas, waypoints, métricas) | mozo: solo si es suya |
| `POST /api/routes/{id}/recalculate` | `{heuristic?}`; ver sección 10 | gestor, encargado, gerente |
| `PATCH /api/routes/{id}/status` | `{status}` solo `ANULADA` por este endpoint | gestor, encargado, gerente |
| `POST /api/routes/{id}/stops/{seq}/confirm` | Escaneo simulado: `{scanned_code}` | mozo asignado (y encargado) |
| `POST /api/admin/seed` | Regenera datos de prueba (`{seed?}`) | gerente |

**Ejemplo de respuesta de `GET /api/routes/{id}`:**

```json
{
  "id": 12,
  "order_id": 3,
  "heuristic": "combined",
  "status": "GENERADA",
  "distance": 245.4,
  "baseline_distance": 402.8,
  "improvement_pct": 39.07,
  "assigned_user_id": 5,
  "shortages": [{"line_id": 31, "product_id": 77, "requested": 10, "available": 4}],
  "waypoints": [{"x": 0, "y": 0}, {"x": 0, "y": 36}],
  "stops": [
    {"seq": 1, "location_id": 120, "location_code": "P00-014-L", "aisle": 0, "position": 14,
     "items": [{"line_id": 30, "product_id": 5, "product_name": "Producto 005", "quantity": 3}],
     "status": "PENDIENTE"}
  ]
}
```

**Confirmación por escaneo simulado:** `scanned_code` es válido si coincide con `location_code` de la parada **o** con el `code` de alguno de sus productos. Si no coincide: `409` con `code = "ESCANEO_INCORRECTO"`. Solo se puede confirmar la **siguiente parada pendiente** (en orden de `seq`); si no, `409` con `code = "PARADA_FUERA_DE_ORDEN"`.

**Códigos HTTP:** `201` creación, `200` lectura/actualización, `403` rol sin permiso, `404` no encontrado, `409` conflicto o transición no permitida, `422` validación.

---

## 12. Permisos (`services/permissions.py`)

| Acción | Gerente | Gestor almacén | Encargado | Mozo |
|---|---|---|---|---|
| Ver pedidos, catálogo, layout | ✔ | ✔ | ✔ | ✔ |
| Crear pedido | ✔ | ✔ | ✔ | ✘ |
| Generar / recalcular / anular ruta | ✔ | ✔ | ✔ | ✘ |
| Comparar heurísticas | ✔ | ✔ | ✔ | ✘ |
| Ver rutas | todas | todas | todas | solo las suyas |
| Confirmar paradas | ✘ | ✘ | ✔ | solo en rutas asignadas a él |
| Regenerar seed | ✔ | ✘ | ✘ | ✘ |

Implementar como una tabla `ACTION → set[Role]` y una dependencia FastAPI `require(action)`. No usar `if role == ...` disperso.

---

## 13. Interfaz web (`web/`)

Selector de usuario arriba a la derecha (rellena `X-User-Id`, se guarda en `localStorage`). Navegación por hash (`#/orders`, `#/routes/12`, `#/m/12`). Todos los textos en español.

| Vista | Contenido |
|---|---|
| `#/orders` | Tabla de pedidos (referencia, nº de líneas, fecha). Botón «Nuevo pedido» (formulario con líneas producto + cantidad). |
| `#/orders/{id}` | Lista de preparación (marcando faltantes). Selector de heurística + botón «Calcular ruta». Botón «Comparar heurísticas» → tabla ordenada por distancia con la mejora de cada una frente al orden sin optimizar. Selector de operario. |
| `#/routes/{id}` | Plano SVG + lista de paradas + panel de métricas (distancia, distancia base, mejora %, heurística, estado, faltantes). Botones «Recalcular» y «Anular». |
| `#/m/{id}` | Vista móvil de seguimiento: parada actual en grande (ubicación, producto, cantidad), campo «Escanear código», botón «Confirmar», progreso `n / total`. Funciona en 360 px de ancho. |

**Dibujo del plano (`map.js`):** una función `drawMap(svgEl, layout, route)`.
- Pasillos como rectángulos finos grises en `x = aisle_x(i)`; transversales frontal y trasero como bandas horizontales; depósito marcado.
- Paradas como círculos numerados por `seq` (pendientes en color neutro, recogidas en verde).
- Ruta como `<polyline>` de los waypoints con marcador de dirección (flechas o animación opcional con `stroke-dashoffset`).
- Escala automática: `viewBox` calculado a partir del layout; sin dependencias externas.
- Colores y contraste aptos para tema claro/oscuro (variables CSS).

---

## 14. Datos de prueba (`seed/generator.py`)

Reproducibles: usar `random.Random(seed)` y nunca `random` global (RNF-06).

| Dato | Valor por defecto |
|---|---|
| Layout | 10 pasillos × 30 posiciones, `location_length=1.2`, `aisle_spacing=5.0`, `depot_x=0.0` |
| Ubicaciones | 600 (30 posiciones × 2 lados × 10 pasillos). Código `P{aisle:02d}-{position:03d}-{side}` |
| Productos | 300, códigos `PRD-0001…`; nombre genérico |
| Stock | cada producto en 1 ubicación (en el 10 % de los casos en 2 ubicaciones), stock aleatorio en `[0, 200]`; ≈ 5 % de productos con stock total 0 para probar faltantes |
| Usuarios | 1 gerente, 1 gestor de almacén, 1 encargado, 3 mozos |
| Pedidos | 3 pedidos de cada tamaño `5, 10, 20, 40, 80` líneas (15 pedidos). Productos distintos dentro de un pedido; cantidades `1..20`. Referencias `PED-0001…` |

Garantizar que cada ubicación contiene como máximo un producto (simplifica el modelo de prueba).

---

## 15. CLI (`cli.py`)

`python -m picking.cli <comando>`:

| Comando | Acción |
|---|---|
| `seed [--seed N]` | Crea la BD y carga los datos de prueba |
| `compare --order-id N` | Imprime tabla: heurística, distancia, mejora % vs. orden sin optimizar |
| `demo [--seed N]` | Calcula todas las heurísticas para los 15 pedidos del seed e imprime una tabla resumen (tamaño del pedido × heurística, distancia media) |
| `route --order-id N --heuristic H` | Imprime la ruta ordenada como lista de paradas y un mapa ASCII simplificado |

La CLI usa `route_service`, no duplica lógica.

---

## 16. Pruebas

### 16.1 Unitarias (`tests/test_heuristics_examples.py`, `test_layout_distance.py`)
- El ejemplo resuelto de la sección 8, con las seis distancias.
- Distancia analítica contra Dijkstra en layouts pequeños (3×4, 5×6) con todos los pares de puntos.
- Casos límite: pedido vacío, 1 pick, todos los picks en un solo pasillo, picks en el pasillo del depósito, picks en `y` muy cerca del frontal/trasero, dos picks en la misma posición (lados L y R).
- Un `location_id` repetido en la entrada lanza `ValueError`.

### 16.2 Propiedades (`tests/test_heuristics_properties.py`, con hypothesis)
Para layouts y conjuntos de picks aleatorios:
1. `validate_route` devuelve lista vacía para **todas** las heurísticas.
2. La ruta empieza y termina en el depósito.
3. Todos los picks aparecen exactamente una vez en `visit_order`.
4. `distance(combined) ≤ min(distance(s_shape), distance(return))`.
5. Con ≤ 8 picks, `distance(h) ≥ óptimo` del oráculo `helpers/brute_force.py` (TSP exacto por fuerza bruta sobre `shortest_distance`) para toda heurística `h`.
6. **Determinismo:** dos ejecuciones con la misma entrada, y con la entrada barajada, dan la misma ruta.
7. Para `baseline`: `distance ≥ óptimo` también.

### 16.3 Asignación, servicios, API, seed
- `allocate`: faltante cuando el stock total no alcanza, elección de la ubicación más cercana, reparto entre varias ubicaciones, dos líneas del mismo producto en el mismo pedido.
- Servicios: generar ruta persiste paradas en orden y métricas coherentes; recalcular crea ruta nueva y marca la anterior `RECALCULADA`; transiciones prohibidas devuelven `409`.
- API con `TestClient` y BD SQLite en memoria: permisos por rol (mozo no ve rutas ajenas, no puede generar), confirmación fuera de orden, escaneo incorrecto, que **no existe** `DELETE` sobre rutas (`405`).
- Seed: misma semilla → mismos datos (comparar hash del volcado).

Cobertura mínima: 90 % en `picking.routing` y `picking.allocation`.

---

## 17. Requisitos no funcionales: cómo se cumplen

| ID | Cómo |
|---|---|
| RNF-01 | `picking.routing` y `picking.warehouse` sin dependencias externas ni acceso a BD; interfaz `compute_route` + registro `HEURISTICS` para añadir algoritmos |
| RNF-02 | `route_service` lee pedidos, productos, stock y ubicaciones; solo escribe `picking_routes` y `picking_route_stops` |
| RNF-03 | Objetivo: ruta de 80 líneas en < 100 ms en un portátil. Incluir un test de rendimiento marcado `@pytest.mark.slow` que lo mida |
| RNF-04 | Interfaz y errores en español |
| RNF-05 | Sin datos de cliente en ningún modelo, log ni respuesta |
| RNF-06 | Determinismo por diseño (secciones 6.2 y 14) y verificado en tests |

---

## 18. Trazabilidad con los requisitos

| Requisito | Dónde se cumple |
|---|---|
| RF-PIC-01 | `warehouse/layout.py`, tablas `warehouse_layout` y `locations` |
| RF-PIC-02 | `depot_x` del layout (D6) |
| RF-PIC-03 | tabla `inventory`, `GET /api/products` |
| RF-PIC-04 | `POST /api/orders`, formulario en `#/orders` |
| RF-PIC-05 | `seed/generator.py` (15 pedidos, 5 tamaños) |
| RF-PIC-06 | `services/pick_list.py`, `GET /api/orders/{id}/pick-list` |
| RF-PIC-07 | `routing.compute_route`, `route_service` |
| RF-PIC-08 | `s_shape.py`, `return_.py` |
| RF-PIC-09 | `midpoint.py`, `largest_gap.py`, `combined.py` |
| RF-PIC-10 | parámetro `heuristic`, `PICKING_DEFAULT_HEURISTIC`, selector en UI |
| RF-PIC-11 | `Route.distance` |
| RF-PIC-12 | `compute_baseline`, campos `baseline_distance` e `improvement_pct` |
| RF-PIC-13 | `POST /api/orders/{id}/compare`, tabla en UI, `cli compare` |
| RF-PIC-14 | `allocation.py` (D7), campo `shortages` |
| RF-PIC-15 | `allocation.py` (D8) |
| RF-PIC-16 | Regla 9 de la sección 0 |
| RF-PIC-17 | lista de paradas en `#/routes/{id}` |
| RF-PIC-18 | `web/map.js` |
| RF-PIC-19 | vista `#/m/{id}` |
| RF-PIC-20 | `POST /api/routes/{id}/stops/{seq}/confirm` (escaneo simulado) |
| RF-PIC-21 | tablas `picking_routes` y `picking_route_stops` |
| RF-PIC-22 | sin `DELETE`; estados `ANULADA` y `RECALCULADA` |
| RNF-01 a RNF-06 | sección 17 |

---

## 19. Plan de trabajo por fases

Cada fase termina con `pytest` en verde y un breve resumen de lo hecho.

| Fase | Contenido | Criterio de aceptación |
|---|---|---|
| **1. Esqueleto** | `pyproject.toml`, `Makefile`, estructura de carpetas, `config.py`, `README.md` inicial | `pip install -e .[dev]` y `pytest` (sin tests aún) se ejecutan sin error; `ruff` y `mypy` pasan |
| **2. Geometría** | `warehouse/layout.py`, `distance.py`, tests de distancia con Dijkstra | `test_layout_distance.py` verde |
| **3. Heurísticas** | `routing/*` completo, `validation.py`, `registry.py`, tests de ejemplo y de propiedades, `helpers/brute_force.py` | Las seis distancias de la sección 8 se reproducen; propiedades 1–7 verdes; `mypy --strict` en `routing` |
| **4. Asignación** | `allocation.py` y tests | `test_allocation.py` verde |
| **5. Persistencia y servicios** | modelos, repositorios, `pick_list`, `route_service`, `permissions`, seed | Se genera, guarda, recalcula y anula una ruta desde un script; seed reproducible |
| **6. API** | routers, esquemas, errores, permisos | `test_api.py` verde; documentación OpenAPI en `/docs` |
| **7. Interfaz web** | vistas de la sección 13, plano SVG, vista móvil | Se puede ejecutar el flujo completo de la sección 20 solo con el navegador |
| **8. CLI y cierre** | `cli.py`, `docs/heuristics.md`, README final, test de rendimiento | `python -m picking.cli demo` imprime la tabla resumen; cobertura ≥ 90 % en `routing` y `allocation` |

---

## 20. Flujo de aceptación (demo end-to-end)

1. `make seed && make run`; abrir `http://localhost:8000`.
2. Elegir usuario *Gestor de almacén*, abrir un pedido del seed de 40 líneas.
3. Ver la **lista de preparación** (con alguna línea marcada como faltante).
4. Pulsar «Comparar heurísticas» y ver la tabla con distancia y mejora de las cinco, y del orden sin optimizar.
5. Calcular la ruta con la heurística `combined` y asignarla a un mozo.
6. Ver la **ruta ordenada, la distancia y la mejora** y la ruta dibujada sobre el plano.
7. Cambiar a un usuario *Mozo*, abrir `#/m/{id}` en vista móvil y confirmar las paradas una a una con escaneo simulado; probar un código erróneo y una confirmación fuera de orden.
8. Al confirmar la última parada la ruta pasa a `COMPLETADA`.
9. Como gestor, recalcular otra ruta con otra heurística y comprobar que la anterior queda `RECALCULADA`.

---

## 21. Qué NO hacer

- No usar ML, optimización exacta ni bibliotecas de ruteo (OR-Tools, networkx, etc.) en el producto.
- No añadir autenticación real, despliegue ni Docker.
- No añadir batch picking, asignación de ubicaciones de almacenamiento ni gestión del stock de reserva.
- No guardar datos de clientes ni de personas más allá del nombre y rol del usuario del sistema.
- No implementar `DELETE` de rutas ni de pedidos.
- No hacer que `picking.routing` dependa de la base de datos, de la API ni del frontend.
- No recortar a cero las mejoras negativas ni ocultar los casos en que el orden sin optimizar gana.
- No dejar funciones sin implementar (`pass`, `NotImplementedError`) en la entrega final.
