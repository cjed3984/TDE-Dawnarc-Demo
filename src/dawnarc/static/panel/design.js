// #/design · catálogo de componentes (guía de estilo §8) con datos de ejemplo.
import { el, statusBadge, toast } from "./ui.js";

const COLORS = ["pink", "teal", "blue", "orange", "red"];
const STATUSES = ["PENDIENTE_REVISION", "CONFIRMADO", "EN_PREPARACION", "PREPARADO", "EN_REPARTO", "ENTREGADO", "CANCELADO",
  "GENERADA", "EN_CURSO", "COMPLETADA", "ANULADA", "RECALCULADA", "FALTANTE"];

const card = (title, ...children) => el("section", { class: "card stack" }, el("h2", { class: "card-title" }, title), ...children);
const field = (label, control) => el("label", { class: "field" }, el("span", { class: "field-label" }, label), control);
const kpi = (color, value, label) =>
  el("div", { class: `card kpi card--accent-${color}` }, el("span", { class: "kpi-value" }, value), el("span", { class: "kpi-label" }, label));

function table(extra) {
  const row = (tag, cells) => el("tr", {}, cells.map((c) => el(tag, {}, c)));
  return el("table", { class: `table ${extra}` },
    el("thead", {}, row("th", ["Producto", "Ubicación", "Stock"])),
    el("tbody", {}, row("td", ["Agua mineral 1,5 L", "P01-004-L", "72"]), row("td", ["Cerveza rubia 33 cl", "P03-014-R", "64"])));
}

export function renderDesign(container) {
  const boardCard = (extra, ref, status) =>
    el("a", { class: `board-card ${extra}`, href: "#/design", onclick: (e) => e.preventDefault() },
      el("strong", {}, ref), el("span", {}, "Bar La Esquina"), statusBadge(status));

  container.append(el("div", { class: "page" },
    el("div", { class: "page-header" },
      el("div", {}, el("p", { class: "kicker" }, "Sistema de diseño"), el("h1", { class: "page-title" }, "Componentes")),
      el("button", { class: "btn btn--primary", onclick: () => toast("Nuevo pedido por Telegram · PED-0042", "success") }, "Probar aviso")),
    el("div", { class: "grid-4" }, kpi("pink", "12", "Pedidos de hoy"), kpi("teal", "9", "Confirmados solos"),
      kpi("blue", "1.405,2 m", "Sin optimizar"), kpi("orange", "4", "Bajo mínimo")),
    el("div", { class: "grid-3" }, COLORS.map((c) => el("div", { class: `card card--accent-${c}` }, el("h3", { class: "card-title" }, `card--accent-${c}`), el("p", {}, "Tarjeta con barra de color.")))),
    el("div", { class: "grid-2" },
      card("Botones",
        el("div", { class: "row" }, ["btn--primary", "", "btn--ghost", "btn--danger"].map((m) => el("button", { class: `btn ${m}` }, m || "btn"))),
        el("button", { class: "btn btn--primary btn--lg" }, "btn--lg · Confirmar parada"),
        el("button", { class: "btn btn--primary", disabled: true }, "Desactivado")),
      card("Formulario",
        field("Código de ubicación", el("input", { class: "input", placeholder: "P03-014-L" })),
        field("Heurística", el("select", { class: "select" }, el("option", {}, "Forma de S"), el("option", {}, "Hueco mayor"))))),
    card("Pills y estados",
      el("div", { class: "row" }, [...COLORS, "grey"].map((c) => el("span", { class: `pill pill--${c}` }, c)), el("span", { class: "pill" }, "APP-01")),
      el("div", { class: "row" }, STATUSES.map(statusBadge))),
    el("div", { class: "grid-2" }, card("Tabla", table("")), card("Tabla compacta", table("table--compact"))),
    el("div", { class: "board" },
      [["En revisión", "PENDIENTE_REVISION"], ["Confirmado", "CONFIRMADO"], ["En preparación", "EN_PREPARACION"]].map(([name, status], i) =>
        el("section", { class: "board-col" }, el("h2", { class: "card-title" }, name), boardCard(i === 1 ? "highlight-new" : "", `PED-004${i}`, status)))),
    el("div", { class: "grid-2" },
      card("Mensaje y nota",
        el("p", { class: "chat-bubble" }, "Hola, soy del Bar La Esquina. Mándame 3 packs de agua grande."),
        el("p", { class: "note" }, "Datos de prueba: simulación."),
        el("div", { class: "empty" }, "Aún no hay pedidos. Escribe al bot de Telegram de la demo para crear uno.")),
      card("Historial y paradas",
        el("ul", { class: "timeline" },
          el("li", { class: "timeline-item" }, "9 dic, 10:31 · Recibido por Hermes"),
          el("li", { class: "timeline-item" }, "9 dic, 10:31 · Confirmado automáticamente")),
        el("div", { class: "row" }, [1, 2, 3].map((n) => el("span", { class: "dot" }, n))))),
  ));
}
