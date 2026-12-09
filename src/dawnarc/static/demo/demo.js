// Demo interactiva: decorado guionizado. No hace login ni llama a la API; el único fetch es el de
// /api/public/config, en el cierre. Todo lo que se ve son datos fijos y ficticios de este archivo.
import { drawMap } from "/static/panel/map.js";
import { el, statusBadge } from "/static/panel/ui.js";

// ---------- Datos fijos (coherentes con seed.py; todos ficticios) ----------

const LAYOUT = { aisle_length: 24, aisle_x: [0, 5, 10, 15, 20, 25], depot_x: 0, location_length: 1.2 };
const BAR = { ref: "PED-0012", customer: "Bar La Esquina" };
const BAR_TEXT = "Hola, soy del Bar La Esquina, mándame 3 cajas de agua y 2 de cerveza rubia";
const REVIEW_REF = "PED-0013";
const REVIEW_TEXT = "Hola, soy de la Taberna El Puerto, apúntame 2 de birra de la buena";
const REVIEW_REASON = "No reconozco «birra de la buena»";

const ES = new Intl.NumberFormat("es-ES", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const meters = (n) => `${ES.format(n)} m`;

// Ruta del pedido del Bar La Esquina (agua en P01-003-R y cerveza rubia en P02-018-R).
// Sale de dawnarc.routing.compute_route(layout 6×20, «best») + warehouse.service._split_at_stops;
// con solo dos paradas el recorrido ingenuo es el mismo (68,0 m), así que no hay mejora que enseñar.
const BAR_ROUTE = {
  distance: 68,
  waypoints: [[0, 0], [5, 0], [5, 3], [5, 24], [10, 24], [10, 21], [10, 0], [0, 0]],
  stops: [[1, "P01-003-R", 1, 3, "R", 2], [2, "P02-018-R", 2, 18, "R", 5]],
};
// Pedido sembrado de Restaurante El Faro (PED-0007, 12 líneas): ruta «best» frente al orden de las líneas.
// Salen de warehouse.service.preview() sobre el seed; el −42,6 % (se redondea a −43 %) es
// (260,8 − 149,6) / 260,8 y se deja fijo.
const FARO = {
  ref: "PED-0007", customer: "Restaurante El Faro", distance: 149.6, baseline: 260.8, pct: 42.6,
  waypoints: [[0, 0], [5, 0], [5, 1.8], [5, 0], [15, 0], [15, 1.8], [15, 4.2], [15, 7.8], [15, 0], [25, 0], [25, 17.4], [25, 19.8], [25, 24], [20, 24], [20, 22.2], [20, 24], [15, 24], [15, 21], [15, 24], [10, 24], [10, 19.8], [10, 12.6], [10, 24], [0, 24], [0, 16.2], [0, 7.8], [0, 0]],
  stops: [[1, "P01-002-L", 1, 2, "L", 2], [2, "P03-002-R", 3, 2, "R", 5], [3, "P03-004-L", 3, 4, "L", 6], [4, "P03-007-L", 3, 7, "L", 7], [5, "P05-015-L", 5, 15, "L", 10], [6, "P05-017-R", 5, 17, "R", 11], [7, "P04-019-R", 4, 19, "R", 14], [8, "P03-018-R", 3, 18, "R", 17], [9, "P02-017-R", 2, 17, "R", 20], [10, "P02-011-L", 2, 11, "L", 21], [11, "P00-014-R", 0, 14, "R", 24], [12, "P00-007-L", 0, 7, "L", 25]],
  heuristics: [["Punto medio", 149.6], ["Mayor espacio", 149.6], ["Combinada", 177.2], ["Forma de S", 194], ["Retorno", 251.6]],
};

const route = (data, done = 0) => ({
  waypoints: data.waypoints.map(([x, y]) => ({ x, y })),
  stops: data.stops.map(([seq, location_code, aisle, position, side, waypoint_index]) => ({
    seq, location_code, aisle, position, side, waypoint_index, status: seq <= done ? "RECOGIDA" : "PENDIENTE",
  })),
});

// ---------- Piezas del teléfono ----------

const tick = () => el("span", { class: "ticks", "aria-label": "leído" }, "✓✓");
const msg = (from, text, time) =>
  el("div", { class: `msg msg--${from}` }, text, el("small", {}, time, " ", from === "me" && tick()));
const typing = () => el("div", { class: "typing" }, "escribiendo ", el("i"), el("i"), el("i"));
const tag = () => el("div", { class: "agent-tag" }, "consultando catálogo · registrando pedido");

function chat(...items) {
  return el("div", { class: "phone-frame" },
    el("div", { class: "phone-bar" },
      el("img", { src: "/static/img/dawnarc-simbolo.svg", width: 36, height: 17, alt: "" }),
      el("div", {}, "DawnArc Pedidos", el("small", {}, "en línea"))),
    el("div", { class: "phone-body" }, ...items));
}

const lock = () => el("div", { class: "phone-frame", },
  el("div", { class: "phone-body phone-lock" }, el("strong", {}, "8:00"), el("span", {}, "Lunes"), el("span", {}, "Sin notificaciones")));

// App del mozo (mismas clases que views/mobile.js)
const scan = (code) => el("div", { class: "field" }, el("span", { class: "field-label" }, "Escanea la ubicación"), el("span", { class: "input" }, code));
function mozo(state) { // state: 0 sin empezar · 1 parada 1 · 2 parada 2 · 3 completada
  const picked = Math.max(0, state - 1);
  const stops = [["P01-003-R", "Pasillo 1, posición 3, lado derecho", "3 × Agua mineral 1,5 L (pack de 6) (PRD-0001)"],
    ["P02-018-R", "Pasillo 2, posición 18, lado derecho", "2 × Cerveza rubia 33 cl (caja de 24) (PRD-0014)"]];
  const current = state === 1 || state === 2 ? stops[state - 1] : null;
  return el("div", { class: "phone-frame" },
    el("div", { class: "phone-bar" }, "Luis · Mozo"),
    el("div", { class: "phone-body is-app" },
      el("div", {}, el("div", { class: "kicker" }, "Almacén · Operario"), el("h1", { class: "page-title" }, BAR.ref)),
      el("div", { class: "row" }, el("strong", {}, `${picked} / 2`),
        el("progress", { class: "pick-progress", max: 2, value: picked, "aria-label": "Paradas recogidas" }),
        statusBadge(state === 0 ? "GENERADA" : state === 3 ? "COMPLETADA" : "EN_CURSO")),
      current && el("div", { class: "card card--accent-pink stack" },
        el("div", { class: "kicker" }, `Parada ${state} de 2`), el("div", { class: "kpi-value" }, current[0]),
        el("div", {}, current[1]), el("div", {}, current[2])),
      current && scan(current[0]),
      current && el("span", { class: "btn btn--primary btn--lg" }, "Confirmar"),
      state === 0 && el("span", { class: "btn btn--primary btn--lg" }, "Empezar ruta"),
      state === 0 && el("div", { class: "card" }, el("strong", {}, "Paradas (2)"),
        el("ul", {}, el("li", {}, "1. P01-003-R · 3 × Agua mineral 1,5 L"), el("li", {}, "2. P02-018-R · 2 × Cerveza rubia 33 cl"))),
      state === 3 && el("p", { class: "note" }, "Ruta completada. El pedido está preparado y el stock, actualizado."),
      state === 3 && el("span", { class: "btn btn--ghost btn--lg" }, "Mis rutas")));
}

// ---------- Piezas del panel (mismas clases que las vistas reales) ----------

const NAV = ["Resumen", "Pedidos", "Altas", "Inventario", "Picking guiado"];
const th = (...names) => el("thead", {}, el("tr", {}, names.map((n) => el("th", { scope: "col" }, n))));
const toast = (text) => el("div", { class: "toast toast--success", role: "status" }, text);
const kpi = (value, label, ...extra) =>
  el("div", { class: "card kpi" }, el("div", { class: "kpi-value" }, value), el("div", { class: "kpi-label" }, label), ...extra);

function panel(active, title, ...body) {
  return el("div", { class: "shell demo-shell" },
    el("aside", { class: "sidebar" },
      el("span", { class: "brand" }, el("img", { src: "/static/img/dawnarc-simbolo.svg", width: 46, height: 22, alt: "" }), " DawnArc"),
      el("nav", { "aria-label": "Menú del panel simulado" },
        NAV.map((n) => el("a", { "aria-current": n === active ? "page" : null }, n)))),
    el("div", { class: "shell-main" },
      el("header", { class: "topbar" }, el("p", { class: "topbar-title" }, title), el("span", { class: "demo-user" }, "Antonio (Gerente)")),
      el("div", { class: "demo-main" }, ...body)));
}

const summary = () => panel("Resumen", "Resumen",
  el("div", { class: "grid-4" },
    kpi(5, "Pedidos de hoy"), kpi("60 %", "Confirmados solos hoy"), kpi(0, "En revisión ahora"),
    kpi("38,4 m", "Picking ahorrado", el("span", { class: "pill pill--grey" }, "simulación"))),
  el("div", { class: "grid-2" },
    el("div", { class: "card stack" }, el("h2", { class: "card-title" }, "Pedidos de hoy por estado"),
      [["CONFIRMADO", 2], ["PREPARADO", 2], ["EN_REPARTO", 1]].map(([s, n]) => el("div", { class: "row" }, statusBadge(s), el("strong", {}, n)))),
    el("div", { class: "card stack" }, el("h2", { class: "card-title" }, "Productos bajo mínimo (3)"),
      el("table", { class: "table table--compact" }, th("Producto", "Stock", "Mínimo"),
        el("tbody", {}, [["Sangría 1,5 L (pack de 6)", 0, 4], ["Pajitas de papel (caja de 500)", 1, 3], ["Tónica 20 cl (caja de 24)", 3, 6]]
          .map((r) => el("tr", {}, r.map((c) => el("td", {}, c)))))))));

const card = (ref, customer, lines, fresh) =>
  el("a", { class: `board-card${fresh ? " highlight-new" : ""}` },
    el("strong", {}, ref), el("div", {}, customer),
    el("div", { class: "row" }, el("span", { class: "pill pill--blue" }, "✈️ Telegram")), el("div", {}, `${lines} líneas`));

// cols: orders per column; `fresh` es la referencia resaltada
function board({ review = [], confirmed = [], prepared = [], fresh, withToast }) {
  const col = (title, cards) => el("section", { class: "board-col" }, el("h2", { class: "card-title" }, `${title} (${cards.length})`), cards);
  const c = (o) => card(o[0], o[1], o[2], o[0] === fresh);
  return [panel("Pedidos", "Pedidos",
    el("div", { class: "page-header" }, el("h1", { class: "page-title" }, "Pedidos")),
    el("div", { class: "board" },
      col("En revisión", review.map(c)), col("Confirmado", [...confirmed, ["PED-0007", "Restaurante El Faro", 12], ["PED-0008", "Hotel Mirador", 5]].map(c)),
      col("En preparación", []), col("Preparado", [...prepared, ["PED-0006", "Kiosko Paseo", 4], ["PED-0005", "Bodega San Juan", 6]].map(c)),
      col("En reparto", [["PED-0004", "Cafetería Sol y Sombra", 3], ["PED-0003", "Chiringuito La Ola", 7]].map(c)))),
  withToast ? [toast(withToast)] : []];
}

function detail(ref, customer, status, text, { reasons, press } = {}) {
  const lines = ref === BAR.ref
    ? [["Agua mineral 1,5 L (pack de 6)", 3], ["Cerveza rubia 33 cl (caja de 24)", 2]]
    : [["«birra de la buena»", 2]];
  return panel("Pedidos", "Detalle del pedido",
    el("div", { class: "row" }, el("span", { class: "btn btn--ghost" }, "← Pedidos")),
    el("div", { class: "row" }, el("h1", { class: "page-title" }, `${ref} · ${customer}`), statusBadge(status)),
    reasons && el("div", { class: "note" }, el("strong", {}, "Hay que revisarlo:"), el("ul", {}, el("li", {}, reasons))),
    el("div", { class: "grid-2" },
      el("div", { class: "card stack" }, el("h2", { class: "card-title" }, "Mensaje original"), el("div", { class: "chat-bubble" }, text)),
      el("div", { class: "card stack" }, el("h2", { class: "card-title" }, "Líneas del pedido"),
        el("table", { class: "table table--compact" }, th("Producto", "Cantidad"),
          el("tbody", {}, lines.map(([p, q]) => el("tr", {}, el("td", {}, p), el("td", {}, q))))),
        reasons
          ? el("div", { class: "row" }, el("span", { class: "btn btn--primary" }, "Confirmar pedido"), el("span", { class: "btn btn--danger" }, "Cancelar"))
          : el("div", { class: "row" }, el("span", { class: `btn btn--primary${press ? " press" : ""}` }, "Generar ruta"), el("span", { class: "btn btn--danger" }, "Cancelar")))));
}

function routeView(title, data, { done = 0, current = null, status, kpis }) {
  const r = route(data, done);
  const stop = current && r.stops[current - 1];
  const leg = stop && [r.stops[current - 2]?.waypoint_index ?? 0, stop.waypoint_index];
  const svg = drawMap(document.createElementNS("http://www.w3.org/2000/svg", "svg"), LAYOUT, r,
    stop ? { leg, currentSeq: current, animate: true } : {});
  return panel("Picking guiado", title,
    el("div", { class: "row" }, el("h1", { class: "page-title" }, title), statusBadge(status)),
    el("div", { class: "grid-3" }, ...kpis),
    el("div", { class: "demo-cols" },
      el("div", { class: "card" }, svg),
      el("div", { class: "card" }, el("h2", { class: "card-title" }, "Paradas"),
        el("table", { class: "table table--compact" }, th("Nº", "Ubicación", "Estado"),
          el("tbody", {}, r.stops.slice(0, 6).map((s) => el("tr", {}, el("td", {}, el("span", { class: "dot" }, s.seq)), el("td", {}, s.location_code),
            el("td", {}, el("span", { class: `pill pill--${s.status === "RECOGIDA" ? "teal" : "grey"}` }, s.status === "RECOGIDA" ? "Recogida" : "Pendiente")))))))));
}

const barRoute = (opts) => routeView(`Ruta ${BAR.ref}`, BAR_ROUTE, { ...opts,
  kpis: [kpi(meters(BAR_ROUTE.distance), "Distancia"), kpi(`${opts.done ?? 0} / 2`, "Paradas recogidas"), kpi("Forma de S", "Heurística")] });

const faroRoute = () => panel("Picking guiado", `Ruta ${FARO.ref} · ${FARO.customer}`,
  el("div", { class: "grid-3" },
    kpi(meters(FARO.distance), "Distancia optimizada"), kpi(meters(FARO.baseline), "Recorrido ingenuo"),
    kpi(`−${Math.round(FARO.pct)} %`, "Distancia (simulación)")),
  el("div", { class: "demo-cols" },
    el("div", { class: "card" }, drawMap(document.createElementNS("http://www.w3.org/2000/svg", "svg"), LAYOUT, route(FARO), {})),
    el("div", { class: "card" }, el("h2", { class: "card-title" }, "Comparar heurísticas"),
      el("table", { class: "table table--compact" }, th("Heurística", "Distancia"),
        el("tbody", {}, FARO.heuristics.map(([n, d], i) => el("tr", { "aria-current": i === 0 ? "true" : null }, el("td", {}, n), el("td", {}, meters(d)))))))));

function inventory() {
  const rows = [["Agua mineral 1,5 L (pack de 6)", "P01-003-R", "77", true], ["Cerveza rubia 33 cl (caja de 24)", "P02-018-R", "70", true],
    ["Refresco de cola 33 cl (caja de 24)", "P02-003-R", "69"], ["Zumo de naranja 1 L (caja de 12)", "P03-004-L", "44"], ["Tónica 20 cl (caja de 24)", "P05-016-R", "3", false, true]];
  return panel("Inventario", "Inventario",
    el("div", { class: "row" }, el("h1", { class: "page-title" }, "Inventario"), statusBadge("PREPARADO"), el("span", {}, `${BAR.ref} · ${BAR.customer}`)),
    el("div", { class: "card" }, el("table", { class: "table table--compact" }, th("Producto", "Ubicación", "Stock"),
      el("tbody", {}, rows.map(([p, l, s, changed, low]) => el("tr", { class: changed ? "highlight-new" : null },
        el("td", {}, p), el("td", {}, l), el("td", {}, s, " ", low && el("span", { class: "pill pill--red" }, "Bajo"))))))),
    el("div", { class: "card" }, el("h2", { class: "card-title" }, "Últimos movimientos"),
      el("table", { class: "table table--compact" }, th("Movimiento", "Cantidad", "Motivo"),
        el("tbody", {}, [["Agua mineral 1,5 L (pack de 6)", "−3"], ["Cerveza rubia 33 cl (caja de 24)", "−2"]].map(([p, q]) =>
          el("tr", {}, el("td", {}, p), el("td", {}, q), el("td", {}, `Salida por pedido ${BAR.ref}`)))))));
}

// ---------- Guion ----------
// Cada paso pinta su estado completo y lo construye al mostrarse (phone() y panel() son funciones:
// un nodo del DOM solo puede estar en un sitio). El último paso de cada escena es su estado final.

const BOT = [["cliente", "Cliente"], ["agente", "Agente IA (Hermes)"], ["api", "API DawnArc"], ["pedidos", "Pedidos"], ["almacen", "Almacén"], ["mozo", "App del mozo"]];
const barChat = () => [
  msg("me", BAR_TEXT, "8:02"),
  msg("bot", `¡Hecho, Bar La Esquina! Tu pedido ${BAR.ref} está «Confirmado»: 3 × agua mineral 1,5 L (pack de 6) y 2 × cerveza rubia 33 cl (caja de 24).`, "8:02")];
const reviewChat = () => chat(msg("me", REVIEW_TEXT, "8:10"),
  msg("bot", "Gracias. No tengo claro qué producto es «birra de la buena»: lo revisa una persona del equipo y te confirmo enseguida.", "8:10"));
const BAR_LABEL = "Cliente: Bar La Esquina";
const beat = (ms, caption, label, phone, panel) => ({ ms, caption, label, phone, panel });

const SCENES = [
  { title: "Amanece", active: [], steps: [
    beat(9000, "Son las 8:00 de un lunes. Antonio, gerente de una distribuidora de Málaga, abre su panel: el día de un vistazo.",
      "Móvil del cliente", lock, summary)] },
  { title: "El cliente escribe", active: ["cliente"], steps: [
    beat(8000, "El Bar La Esquina pide como siempre, con sus palabras y por chat. No instala nada ni rellena formularios.",
      BAR_LABEL, () => chat(barChat()[0]), summary)] },
  { title: "El agente entiende", active: ["agente", "api"], steps: [
    beat(3000, "El agente de IA (Hermes) lee el mensaje…", BAR_LABEL, () => chat(barChat()[0], typing()), summary),
    beat(6000, "…entiende qué productos son, consulta el catálogo y registra el pedido llamando a la API de DawnArc.",
      BAR_LABEL, () => chat(barChat()[0], typing(), tag()), summary)] },
  { title: "Pedido confirmado", active: ["api", "pedidos"], steps: [
    beat(9000, "El pedido es claro y hay stock: se confirma solo y aparece en el panel al instante. El cliente recibe su referencia.",
      BAR_LABEL, () => chat(...barChat()),
      () => board({ confirmed: [[BAR.ref, BAR.customer, 2]], fresh: BAR.ref, withToast: `Nuevo pedido por Telegram · ${BAR.ref}` }))] },
  { title: "Pedido dudoso", active: ["pedidos"], steps: [
    beat(4500, "Otro cliente pide «birra de la buena», algo que el catálogo no reconoce. Un pedido dudoso nunca se confirma solo.",
      "Cliente: Taberna El Puerto", reviewChat,
      () => board({ review: [[REVIEW_REF, "Taberna El Puerto", 1]], confirmed: [[BAR.ref, BAR.customer, 2]], fresh: REVIEW_REF })),
    beat(5500, "Queda «En revisión» con el motivo, para que lo resuelva una persona del equipo.",
      "Cliente: Taberna El Puerto", reviewChat,
      () => detail(REVIEW_REF, "Taberna El Puerto", "PENDIENTE_REVISION", REVIEW_TEXT, { reasons: REVIEW_REASON }))] },
  { title: "Ruta de picking", active: ["pedidos", "almacen"], steps: [
    beat(3500, "Antonio abre el pedido confirmado del Bar La Esquina…", BAR_LABEL, () => chat(...barChat()),
      () => detail(BAR.ref, BAR.customer, "CONFIRMADO", BAR_TEXT)),
    beat(2000, "…y pulsa «Generar ruta».", BAR_LABEL, () => chat(...barChat()),
      () => detail(BAR.ref, BAR.customer, "CONFIRMADO", BAR_TEXT, { press: true })),
    beat(4500, "El sistema calcula el mejor recorrido por el almacén y lo dibuja sobre el plano. El pedido pasa a «En preparación».",
      BAR_LABEL, () => chat(...barChat()), () => barRoute({ status: "GENERADA" })),
    beat(7000, `Con pedidos grandes se nota: en el de Restaurante El Faro, de 12 paradas, la ruta optimizada es de ${meters(FARO.distance)} frente a ${meters(FARO.baseline)} del recorrido ingenuo: −${Math.round(FARO.pct)} % de distancia.`,
      BAR_LABEL, () => chat(...barChat()), faroRoute)] },
  { title: "El mozo en el móvil", active: ["mozo"], steps: [
    beat(3500, "El teléfono pasa a ser el del mozo, Luis: recibe la ruta y pulsa «Empezar ruta».", "Mozo: Luis", () => mozo(0), () => barRoute({ status: "GENERADA" })),
    beat(4000, "Va a la primera parada y escanea la ubicación. En el panel, el punto avanza por el plano.", "Mozo: Luis", () => mozo(1),
      () => barRoute({ status: "EN_CURSO", current: 1 })),
    beat(4000, "Confirmada la primera, sigue con la segunda parada.", "Mozo: Luis", () => mozo(2),
      () => barRoute({ status: "EN_CURSO", done: 1, current: 2 }))] },
  { title: "Stock al día", active: ["almacen"], steps: [
    beat(9000, "Al confirmar la última parada, la ruta se completa: el stock baja solo (−3 agua, −2 cerveza) y el pedido queda «Preparado, pendiente de salir».",
      "Mozo: Luis", () => mozo(3), inventory)] },
  { title: "El cliente pregunta", active: ["cliente", "agente"], steps: [
    beat(3000, "El cliente pregunta cómo va su pedido…", BAR_LABEL, () => chat(...barChat(), msg("me", "¿Cómo va mi pedido?", "8:41"), typing()),
      () => board({ prepared: [[BAR.ref, BAR.customer, 2]], fresh: BAR.ref })),
    beat(6000, "…y el agente le responde con el estado real, sin que nadie del equipo tenga que llamar ni escribir.",
      BAR_LABEL, () => chat(...barChat(), msg("me", "¿Cómo va mi pedido?", "8:41"), msg("bot", `Tu pedido ${BAR.ref} está: Preparado, pendiente de salir.`, "8:41")),
      () => board({ prepared: [[BAR.ref, BAR.customer, 2]], fresh: BAR.ref }))] },
];
const END = SCENES.length; // la «escena» final es el cierre
const END_CAPTION = "Fin de la simulación: todo lo que has visto eran datos ficticios.";

// ---------- Reproductor ----------

const $ = (id) => document.getElementById(id);
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
let scene = 0, step = 0, playing = false, timer = null, bot, botAsked = false;

const last = (i) => SCENES[i].steps.length - 1;

function render() {
  const closing = scene === END;
  $("stage").hidden = closing;
  $("end").hidden = !closing;
  $("caption").textContent = closing ? END_CAPTION : SCENES[scene].steps[step].caption;
  const active = closing ? [] : SCENES[scene].active;
  $("schema").replaceChildren(...BOT.map(([id, name]) =>
    el("li", {}, el("span", { "aria-current": active.includes(id) ? "step" : null }, name, active.includes(id) && el("span", { class: "sr-only" }, " (activo)")))));
  if (!closing) {
    const s = SCENES[scene].steps[step];
    $("phone-label").textContent = s.label;
    $("phone").replaceChildren(s.phone());
    const built = s.panel();
    const [shell, toasts = []] = Array.isArray(built) ? built : [built];
    $("panel").replaceChildren(shell);
    $("demo-toasts").replaceChildren(...toasts);
  }
  [...$("dots").children].forEach((li, i) => {
    if (i === scene) li.firstChild.setAttribute("aria-current", "step");
    else li.firstChild.removeAttribute("aria-current");
  });
  $("counter").textContent = closing ? "Final" : `Escena ${scene + 1} de ${SCENES.length}`;
  $("play").textContent = playing ? "Pausa" : "Reproducir";
  $("play").disabled = reduced;
  $("prev").disabled = scene === 0;
  $("next").disabled = closing;
  if (closing) loadBot();
}

function schedule() {
  clearTimeout(timer);
  if (!playing || scene === END) return;
  timer = setTimeout(() => {
    if (step < last(scene)) { step += 1; render(); schedule(); } else go(scene + 1);
  }, SCENES[scene].steps[step].ms);
}

// Al llegar por la barra, los pasos se reproducen; si no, la escena sale ya en su estado final.
function go(i) {
  scene = Math.min(Math.max(i, 0), END);
  step = scene === END ? 0 : playing ? 0 : last(scene);
  if (scene === END) playing = false;
  render();
  schedule();
}

function setPlaying(on) {
  playing = on && !reduced;
  if (playing && scene === END) { go(0); return; }
  if (playing) step = Math.min(step, last(scene));
  render();
  schedule();
}

// Único fetch de la página: solo al llegar al cierre.
async function loadBot() {
  if (botAsked) return;
  botAsked = true;
  try {
    const res = await fetch("/api/public/config");
    const name = res.ok ? (await res.json()).telegram_bot : null;
    if (/^\w{5,32}$/.test(name ?? "")) bot = name;
  } catch { /* sin bot: el botón se queda oculto */ }
  const link = $("telegram");
  if (!bot) return;
  link.href = `https://t.me/${bot}`;
  link.querySelector("small").textContent = `@${bot}`;
  link.hidden = false;
}

function setup() {
  $("dots").replaceChildren(...[...SCENES.map((s) => s.title), "Final"].map((title, i) =>
    el("li", {}, el("button", { type: "button", "aria-label": `Ir a la escena ${i + 1}: ${title}`, title, onclick: () => go(i) }))));
  $("prev").addEventListener("click", () => go(scene - 1));
  $("next").addEventListener("click", () => go(scene + 1));
  $("play").addEventListener("click", () => setPlaying(!playing));
  $("again").addEventListener("click", () => { playing = !reduced; go(0); $("play").focus(); });
  document.addEventListener("keydown", (e) => {
    if ($("app").hidden || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === "ArrowRight") go(scene + 1);
    else if (e.key === "ArrowLeft") go(scene - 1);
    else if (e.key === " " && !e.target.closest("button, a, input, select")) setPlaying(!playing);
    else return;
    e.preventDefault();
  });
  const toggle = $("theme-toggle"), root = document.documentElement;
  const sync = () => toggle.setAttribute("aria-pressed", String(root.dataset.theme === "dark"));
  sync();
  toggle.addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    try { localStorage.setItem("dawnarc.theme", root.dataset.theme); } catch { /* sin localStorage */ }
    sync();
  });
}

// Pantalla de carga: unos 2 s para leer el aviso; la demo no empieza sola.
function loading() {
  const bar = $("loading-bar");
  let value = 0;
  const tickId = setInterval(() => {
    value += 5;
    bar.value = value;
    if (value < 100) return;
    clearInterval(tickId);
    $("loading-title").textContent = "Simulación lista";
    $("start").hidden = false;
    $("start").focus();
  }, 100);
  $("start").addEventListener("click", () => {
    $("loading").hidden = true;
    $("app").hidden = false;
    document.body.classList.remove("is-loading");
    playing = !reduced;
    go(0);
    $("play").focus();
  });
}

setup();
loading();
