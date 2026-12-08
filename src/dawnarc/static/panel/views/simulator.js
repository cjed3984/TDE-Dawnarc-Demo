// #/picking[/:orderId]: calcula la ruta de un pedido y la recorre tramo a tramo. No guarda nada.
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

const HOW = {
  best: "Una heurística es una regla sencilla para ordenar el recorrido: se calcula al instante, pero no garantiza el camino perfecto. Ninguna gana siempre. «La mejor» prueba las cinco con este pedido y se queda con la que menos hace andar.",
  s_shape: "El mozo recorre enteros los pasillos que tienen algún producto: sube por uno y baja por el siguiente, haciendo eses. Los pasillos sin nada que coger se los salta. En el último, si llega por delante, solo entra hasta el producto más lejano y vuelve. Va bien cuando hay productos repartidos por casi todo cada pasillo.",
  return: "El mozo avanza de izquierda a derecha por la parte de delante. En cada pasillo con productos entra hasta el más lejano, da media vuelta y sale por donde entró. Es la más fácil de seguir, pero hace andar mucho cuando los productos están al fondo.",
  midpoint: "Cada pasillo se parte por la mitad: lo de delante se coge entrando por delante y lo del fondo, entrando por detrás. El mozo cruza entero el último pasillo con productos, vuelve por la parte de atrás y termina bajando entero el primero. En los demás nunca pasa de la mitad. Si no hay nada en la mitad del fondo, o todo está en un pasillo, hace lo mismo que «Retorno».",
  largest_gap: "Se parece a «Punto medio», pero cada pasillo no se corta por la mitad, sino por su tramo más largo sin productos. El mozo entra por delante y por detrás sin cruzar ese tramo, así que no anda por donde no hay nada que coger. El primer y el último pasillo con productos los recorre enteros.",
  combined: "En cada pasillo decide si cruzarlo entero o entrar, coger y volver. No elige a ciegas: tiene en cuenta en qué extremo le deja cada opción para los pasillos siguientes, y se queda con el conjunto más corto. Por eso nunca anda más que con «Forma de S» o con «Retorno».",
};

function view(container, { orderId }) {
  let alive = true;
  let layout, heuristics, data;
  let step = 0; // 0 = ruta completa; 1…n = tramo hacia la parada n; n+1 = vuelta al depósito
  let request = 0;

  const order = el("select", { class: "select", id: "sim-order", onchange: () => {
    history.replaceState(null, "", `#/picking/${order.value}`); // sin repintar la vista ni perder el foco
    calculate();
  } });
  const heuristic = el("select", { class: "select", id: "sim-heuristic", onchange: () => calculate() });
  const description = el("p", {});
  const ranking = el("div", {});
  const button = (label, to, cls = "btn--ghost") =>
    el("button", { class: `btn btn--lg ${cls}`, type: "button", disabled: true, onclick: () => go(to()) }, label);
  const start = button("Empezar ruta", () => 1, "btn--primary");
  // Sin «Anterior»: como el mozo real, solo se avanza (el escaneo confirma cada parada).
  const next = button("Siguiente", () => step + 1);
  const reset = button("Reiniciar", () => 0);
  const status = el("p", { class: "note", "aria-live": "polite" }, "Cargando…");
  const result = el("div", {});

  container.append(el("div", { class: "page" },
    el("div", { class: "page-header" },
      el("div", {}, el("div", { class: "kicker" }, "Almacén · Simulación, no guarda nada"), el("h1", { class: "page-title" }, "Picking guiado"))),
    el("div", { class: "card stack" },
      el("div", { class: "grid-2" }, field("Pedido", order), field("Heurística", heuristic)),
      el("div", { class: "grid-2" },
        el("div", {}, el("h2", { class: "card-title" }, "¿Cómo funciona?"), description),
        ranking),
      el("div", { class: "row" }, start, next, reset),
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
    description.textContent = HOW[heuristic.value] ?? heuristics.find((h) => h.key === heuristic.value)?.description ?? "";
    ranking.replaceChildren();
    for (const b of [start, next, reset]) b.disabled = true;
    status.textContent = "Calculando…";
    result.replaceChildren();
    try {
      const response = await api(`/api/warehouse/orders/${order.value}/preview`, { method: "POST", body: { heuristic: heuristic.value } });
      if (!alive || mine !== request) return;
      data = response;
      step = 0;
      if (data.comparison.length) {
        ranking.replaceChildren(el("table", { class: "table table--compact", "aria-label": "Distancia de cada heurística" },
          el("thead", {}, el("tr", {}, ["Heurística", "Distancia"].map((t) => el("th", { scope: "col" }, t)))),
          el("tbody", {}, data.comparison.map((r) =>
            el("tr", { "aria-current": r.heuristic === data.winner ? "true" : null },
              el("td", {}, r.name, " ", r.heuristic === data.winner && el("span", { class: "pill pill--teal" }, "Ganadora")),
              el("td", {}, meters(r.distance)))))));
      }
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
      if (alive) status.textContent = "No se pudo cargar el picking guiado.";
    }
  })();
  return () => { alive = false; };
}

registerView("#/picking", view);
registerView("#/picking/:orderId", view);
