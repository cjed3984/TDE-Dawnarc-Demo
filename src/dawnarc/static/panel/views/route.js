// Vista #/routes/:id: plano, paradas, métricas, comparar, recalcular y anular.
import { api } from "../api.js";
import { can, navigate, registerView } from "../app.js";
import { createMap } from "../map.js";
import { el, statusBadge, toast } from "../ui.js";

const num = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 1, useGrouping: "always" });
const meters = (v) => `${num.format(v)} m`;
const percent = (v) => `${num.format(v)} %`;

const kpi = (value, label) =>
  el("div", { class: "card kpi" }, el("div", { class: "kpi-value" }, value), el("div", { class: "kpi-label" }, label));

function compareTable(data) {
  const rows = data.results.map((r) =>
    el("tr", {}, el("td", {}, r.name), el("td", {}, meters(r.distance)), el("td", {}, percent(r.improvement_pct))));
  return el("table", { class: "table table--compact" },
    el("thead", {}, el("tr", {}, ...["Heurística", "Distancia", "Mejora"].map((t) => el("th", {}, t)))),
    el("tbody", {}, rows, el("tr", {}, el("td", {}, "Sin optimizar"), el("td", {}, meters(data.baseline_distance)), el("td", {}, "—"))));
}

registerView("#/routes/:id", (container, { id }) => {
  let alive = true;
  let timer = null;
  let last = "";
  let layout, heuristics;
  const page = el("div", { class: "page" }, el("p", { class: "empty" }, "Cargando la ruta…"));
  const compareBox = el("div", {});
  container.append(page);

  async function act(fn) {
    try { await fn(); await refresh(); } catch { /* api() ya avisa */ }
  }

  function actions(route) {
    const active = route.status === "GENERADA" || route.status === "EN_CURSO";
    const fresh = route.status === "GENERADA";
    const generate = can("routes.generate"), compare = can("routes.compare"); // solo ocultan; manda la API
    if (!compare && !(generate && active)) return null;
    const select = el("select", { class: "select", id: "heuristic" },
      heuristics.map((h) => el("option", { value: h.key, selected: h.key === route.heuristic }, h.name)));
    return el("div", { class: "card stack" },
      compare && el("div", { class: "row" },
        el("button", {
          class: "btn", type: "button",
          onclick: () => act(async () => {
            compareBox.replaceChildren(compareTable(await api(`/api/warehouse/orders/${route.order_id}/compare`, { method: "POST" })));
          }),
        }, "Comparar heurísticas")),
      compareBox,
      generate && active && el("div", { class: "row" },
        // Solo antes de empezar: con paradas recogidas, recalcular haría repetirlas.
        fresh && el("label", { class: "field", for: "heuristic" }, el("span", { class: "field-label" }, "Heurística"), select),
        fresh && el("button", {
          class: "btn btn--primary", type: "button",
          onclick: () => act(async () => {
            const next = await api(`/api/warehouse/routes/${route.id}/recalculate`, { method: "POST", body: { heuristic: select.value } });
            toast("Ruta recalculada", "success");
            navigate(`#/routes/${next.id}`);
          }),
        }, "Recalcular"),
        el("button", {
          class: "btn btn--danger", type: "button",
          onclick: () => {
            if (!window.confirm("¿Anular esta ruta? El pedido volverá a «Confirmado».")) return;
            act(async () => {
              await api(`/api/warehouse/routes/${route.id}/status`, { method: "PATCH", body: { status: "ANULADA" } });
              toast("Ruta anulada", "success");
            });
          },
        }, "Anular ruta")));
  }

  function render(route) {
    const stops = route.stops.map((s) =>
      el("tr", {},
        el("td", {}, el("span", { class: "dot" }, s.seq)),
        el("td", {}, s.location_code,
          el("div", {}, el("span", { class: `pill pill--${s.status === "RECOGIDA" ? "teal" : "grey"}` }, s.status === "RECOGIDA" ? "Recogida" : "Pendiente"))),
        el("td", {}, s.items.map((i) => el("div", {}, `${i.quantity} × ${i.product_name}`)))));
    const focused = document.activeElement?.id;
    page.replaceChildren(
      el("div", { class: "page-header" },
        el("div", {}, el("div", { class: "kicker" }, "Almacén · Ruta de picking"),
          el("h1", { class: "page-title" }, `Ruta ${route.id} · ${route.order_reference}`)),
        el("div", { class: "row" }, statusBadge(route.status),
          el("a", { class: "btn btn--ghost", href: `#/m/${route.id}` }, "Abrir en el móvil"),
          can("orders.view") && el("a", { class: "btn btn--ghost", href: `#/orders/${route.order_id}` }, "Ver pedido"))),
      el("div", { class: "grid-4" },
        kpi(meters(route.distance), "Distancia"),
        kpi(meters(route.baseline_distance), "Sin optimizar"),
        kpi(percent(route.improvement_pct), "Mejora (simulación)"),
        kpi(`${route.n_picked} / ${route.n_stops}`, "Paradas recogidas")),
      el("p", {}, `${route.heuristic_name} · Operario: ${route.assigned_user_name ?? "sin asignar"}`),
      route.shortages.length
        ? el("div", { class: "note" }, el("strong", {}, "Faltantes (no van en la ruta): "),
          route.shortages.map((s) => `${s.product_name}: pide ${s.requested}, hay ${s.available}`).join(" · "))
        : "",
      el("div", { class: "grid-2" },
        el("div", { class: "card" }, createMap(layout, route)),
        el("div", { class: "card" }, el("h2", { class: "card-title" }, "Paradas"),
          el("table", { class: "table table--compact" },
            el("thead", {}, el("tr", {}, ...["Nº", "Ubicación", "Productos"].map((t) => el("th", {}, t)))),
            el("tbody", {}, stops)))),
      actions(route) ?? "");
    if (focused) document.getElementById(focused)?.focus();
  }

  async function refresh() {
    clearTimeout(timer);
    try {
      layout ??= await api("/api/warehouse/layout");
      heuristics ??= await api("/api/heuristics");
      const route = await api(`/api/warehouse/routes/${encodeURIComponent(id)}`);
      if (!alive) return;
      const snapshot = JSON.stringify(route);
      if (snapshot !== last) { last = snapshot; render(route); }
      if (route.status === "GENERADA" || route.status === "EN_CURSO") timer = setTimeout(refresh, 3000);
    } catch (err) {
      if (!alive) return;
      if (!last) page.replaceChildren(el("p", { class: "empty" }, err.detail ?? "No se pudo cargar la ruta."));
      else timer = setTimeout(refresh, 3000);
    }
  }

  refresh();
  return () => { alive = false; clearTimeout(timer); };
});
