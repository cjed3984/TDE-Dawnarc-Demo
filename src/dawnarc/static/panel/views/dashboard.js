// Resumen (#/).
import { api } from "../api.js";
import { registerView } from "../app.js";
import { el, statusBadge } from "../ui.js";

const number = (n) => n.toLocaleString("es-ES", { maximumFractionDigits: 1 });
const kpi = (value, label, ...extra) =>
  el("div", { class: "card kpi" },
    el("div", { class: "kpi-value" }, value), el("div", { class: "kpi-label" }, label), ...extra);

registerView("#/", (container) => {
  const content = el("div", { class: "stack" });
  let alive = true;
  let timer = null;
  let last = "";
  container.append(el("div", { class: "page stack" },
    el("div", { class: "page-header" }, el("h1", { class: "page-title" }, "Resumen")), content));

  function render(data) {
    content.replaceChildren(
      el("div", { class: "grid-4" },
        kpi(data.orders_today, "Pedidos de hoy"),
        kpi(data.auto_confirmed_pct === null ? "—" : `${data.auto_confirmed_pct} %`, "Confirmados solos hoy"),
        kpi(data.in_review, "En revisión ahora"),
        kpi(`${number(data.saved_meters)} m`, "Picking ahorrado",
          el("span", { class: "pill pill--grey" }, "simulación"))),
      el("div", { class: "grid-2" },
        el("div", { class: "card stack" },
          el("h2", { class: "card-title" }, "Pedidos de hoy por estado"),
          data.orders_today === 0
            ? el("p", { class: "empty" }, "Hoy aún no hay pedidos.")
            : Object.entries(data.orders_today_by_status).filter(([, n]) => n > 0).map(([status, n]) =>
              el("div", { class: "row" }, statusBadge(status), el("strong", {}, n)))),
        el("div", { class: "card stack" },
          el("h2", { class: "card-title" }, `Productos bajo mínimo (${data.below_min_count})`),
          data.below_min.length === 0
            ? el("p", { class: "empty" }, "Todo el stock está por encima del mínimo.")
            : el("table", { class: "table table--compact" },
              el("thead", {}, el("tr", {}, ["Producto", "Stock", "Mínimo"].map((h) => el("th", { scope: "col" }, h)))),
              el("tbody", {}, data.below_min.map((p) => el("tr", {},
                el("td", {}, p.name), el("td", {}, p.stock), el("td", {}, p.min_stock))))),
          el("div", { class: "row" },
            el("a", { class: "btn btn--ghost", href: "#/stock" }, "Ver inventario")))),
    );
  }

  async function poll() {
    try {
      const data = await api("/api/dashboard");
      const text = JSON.stringify(data);
      if (alive && text !== last) { last = text; render(data); }
    } catch { /* api() ya ha avisado; se reintenta */ }
    if (alive) timer = setTimeout(poll, 3000);
  }
  poll();
  return () => { alive = false; clearTimeout(timer); };
});
