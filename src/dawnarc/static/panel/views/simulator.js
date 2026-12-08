// #/simulator[/:orderId]: calcula la ruta de un pedido y la recorre tramo a tramo. No guarda nada.
import { api } from "../api.js";
import { registerView } from "../app.js";
import { createMap } from "../map.js";
import { el } from "../ui.js";

const num = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 1, useGrouping: "always" });
const meters = (v) => `${num.format(v)} m`;
const field = (label, control) =>
  el("label", { class: "field", for: control.id }, el("span", { class: "field-label" }, label), control);
const kpi = (value, label) =>
  el("div", { class: "card kpi" }, el("div", { class: "kpi-value" }, value), el("div", { class: "kpi-label" }, label));

function view(container, { orderId }) {
  let alive = true;
  let layout, heuristics, data;
  let step = 0; // 0 = ruta completa; 1…n = tramo hacia la parada n; n+1 = vuelta al depósito
  let request = 0;

  const order = el("select", { class: "select", id: "sim-order", onchange: () => {
    history.replaceState(null, "", `#/simulator/${order.value}`); // sin repintar la vista ni perder el foco
    calculate();
  } });
  const heuristic = el("select", { class: "select", id: "sim-heuristic", onchange: () => calculate() });
  const description = el("p", {});
  const button = (label, to, cls = "btn--ghost") =>
    el("button", { class: `btn btn--lg ${cls}`, type: "button", disabled: true, onclick: () => go(to()) }, label);
  const start = button("Empezar ruta", () => 1, "btn--primary");
  const previous = button("Anterior", () => step - 1);
  const next = button("Siguiente", () => step + 1);
  const reset = button("Reiniciar", () => 0);
  const status = el("p", { class: "note", "aria-live": "polite" }, "Cargando…");
  const result = el("div", {});

  container.append(el("div", { class: "page" },
    el("div", { class: "page-header" },
      el("div", {}, el("div", { class: "kicker" }, "Almacén · No guarda nada"), el("h1", { class: "page-title" }, "Simulador de picking"))),
    el("div", { class: "card stack" },
      el("div", { class: "grid-2" }, field("Pedido", order), field("Heurística", heuristic)),
      description,
      el("div", { class: "row" }, start, previous, next, reset),
      status),
    result));

  function go(to) {
    const focused = document.activeElement;
    step = to;
    draw();
    // un botón que se desactiva pierde el foco del teclado: pasa al siguiente que tenga sentido
    if (focused?.disabled) [next, reset, start].find((b) => !b.disabled)?.focus();
  }

  function draw() {
    const { stops, waypoints } = data;
    const legs = stops.length + 1;
    const stop = stops[step - 1];
    const from = step > 1 ? stops[step - 2].waypoint_index : 0;
    const to = stop ? stop.waypoint_index : waypoints.length - 1;
    start.disabled = step !== 0;
    previous.disabled = step <= 1;
    next.disabled = step === 0 || step === legs;
    reset.disabled = step === 0;

    if (step === 0) {
      status.textContent = `Ruta completa: ${stops.length} paradas, ${meters(data.distance)}.`
        + (data.heuristic === "best" ? ` Ha ganado «${data.winner_name}».` : "");
    } else {
      const slice = waypoints.slice(from, to + 1);
      const length = slice.reduce((sum, w, i) => (i ? sum + Math.abs(w.x - slice[i - 1].x) + Math.abs(w.y - slice[i - 1].y) : 0), 0);
      status.textContent = `Tramo ${step} de ${legs}: ${step > 1 ? stops[step - 2].location_code : "Depósito"} → ${stop?.location_code ?? "Depósito"} · ${meters(length)}`;
    }

    const painted = { waypoints, stops: stops.map((s) => ({ ...s, status: step && s.seq < step ? "RECOGIDA" : "PENDIENTE" })) };
    const map = createMap(layout, painted, step ? { leg: [from, to], currentSeq: stop?.seq, animate: true } : {});

    result.replaceChildren(el("div", { class: "stack" },
      el("div", { class: "grid-3" },
        kpi(meters(data.distance), "Distancia"),
        kpi(meters(data.baseline_distance), "Sin optimizar"),
        kpi(`${num.format(data.improvement_pct)} %`, "Mejora (simulación)")),
      data.shortages.length
        ? el("div", { class: "note" }, el("strong", {}, "Faltantes (no van en la ruta): "),
          data.shortages.map((s) => `${s.product_name}: pide ${s.requested}, hay ${s.available}`).join(" · "))
        : "",
      el("div", { class: "grid-2" },
        el("div", { class: "card" }, map),
        el("div", { class: "card" }, el("h2", { class: "card-title" }, "Paradas"),
          el("table", { class: "table table--compact" },
            el("thead", {}, el("tr", {}, ["Nº", "Ubicación", "Productos"].map((t) => el("th", { scope: "col" }, t)))),
            el("tbody", {}, stops.map((s) =>
              el("tr", { "aria-current": s.seq === step ? "step" : null },
                el("td", {}, el("span", { class: "dot" }, s.seq)),
                el("td", {}, s.location_code),
                el("td", {}, s.items.map((i) => el("div", {}, `${i.quantity} × ${i.product_name}`))))))))))); 
  }

  async function calculate() {
    const mine = ++request;
    description.textContent = heuristics.find((h) => h.key === heuristic.value)?.description ?? "";
    for (const b of [start, previous, next, reset]) b.disabled = true;
    status.textContent = "Calculando…";
    result.replaceChildren();
    try {
      const response = await api(`/api/warehouse/orders/${order.value}/preview`, { method: "POST", body: { heuristic: heuristic.value } });
      if (!alive || mine !== request) return;
      data = response;
      step = 0;
      draw();
    } catch (err) {
      if (alive && mine === request) status.textContent = err.detail ?? "No se pudo calcular la ruta.";
    }
  }

  (async () => {
    try {
      let orders;
      [layout, heuristics, orders] = await Promise.all([
        api("/api/warehouse/layout"), api("/api/heuristics"), api("/api/warehouse/simulator/orders"),
      ]);
      if (!alive) return;
      if (!orders.length) { status.textContent = "No hay pedidos que simular."; return; }
      order.replaceChildren(...orders.map((o) => el("option", { value: o.id },
        [o.reference, o.customer_name, `${o.n_lines} líneas`].filter(Boolean).join(" · "))));
      // por defecto, el pedido con más líneas (el de El Faro)
      const longest = orders.reduce((a, b) => (b.n_lines > a.n_lines ? b : a));
      order.value = orders.some((o) => String(o.id) === orderId) ? orderId : longest.id;
      heuristic.replaceChildren(...heuristics.map((h) => el("option", { value: h.key }, h.name)));
      heuristic.value = "best";
      calculate();
    } catch {
      if (alive) status.textContent = "No se pudo cargar el simulador.";
    }
  })();
  return () => { alive = false; };
}

registerView("#/simulator", view);
registerView("#/simulator/:orderId", view);
