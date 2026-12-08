// Vistas del operario: #/m (sus rutas) y #/m/:id (seguimiento con escaneo simulado).
import { api } from "../api.js";
import { can, currentUser, registerView } from "../app.js";
import { createMap } from "../map.js";
import { el, statusBadge, toast } from "../ui.js";

const head = (title) =>
  el("div", { class: "page-header" },
    el("div", {}, el("div", { class: "kicker" }, "Almacén · Operario"), el("h1", { class: "page-title" }, title)));

const isActive = (r) => r.status === "GENERADA" || r.status === "EN_CURSO";
const itemsText = (stop) => stop.items.map((i) => `${i.quantity} × ${i.product_name}`).join(", ");

registerView("#/m", (container) => {
  let alive = true;
  const everyone = can("routes.view_all"); // el encargado ve las activas de todos; el mozo, las suyas
  const list = el("div", { class: "stack" }, el("p", { class: "empty" }, "Cargando…"));
  container.append(el("div", { class: "page" }, head(everyone ? "Rutas activas" : "Mis rutas"), list));

  const card = (r) =>
    el("div", { class: "card stack" },
      el("div", { class: "row" }, el("h2", { class: "card-title" }, r.order_reference), statusBadge(r.status)),
      el("div", {}, `${r.n_picked} de ${r.n_stops} paradas`,
        everyone && ` · ${r.assigned_user_name ?? "sin asignar"}`),
      el("a", { class: `btn btn--lg ${isActive(r) ? "btn--primary" : "btn--ghost"}`, href: `#/m/${r.id}` },
        isActive(r) ? "Abrir ruta" : "Ver ruta"));

  (async () => {
    try {
      const query = everyone ? "" : `?assigned_user_id=${currentUser()?.id ?? 0}`;
      const routes = await api(`/api/warehouse/routes${query}`);
      if (!alive) return;
      const active = routes.filter(isActive)
        .sort((a, b) => (b.status === "EN_CURSO") - (a.status === "EN_CURSO"));
      const done = everyone ? [] : routes.filter((r) => r.status === "COMPLETADA").slice(0, 5);
      list.replaceChildren(
        ...(active.length
          ? active.map(card)
          : [el("p", { class: "empty" }, "No hay rutas pendientes. Cuando se asigne una, aparecerá aquí.")]),
        ...(done.length ? [el("h2", { class: "card-title" }, "Completadas"), ...done.map(card)] : []));
    } catch {
      if (alive) list.replaceChildren(el("p", { class: "empty" }, "No se pudieron cargar las rutas."));
    }
  })();
  return () => { alive = false; };
});

registerView("#/m/:id", (container, { id }) => {
  let alive = true;
  let layout;
  let upcomingOpen = false;
  const page = el("div", { class: "page" }, el("p", { class: "empty" }, "Cargando la ruta…"));
  container.append(page);
  const url = `/api/warehouse/routes/${encodeURIComponent(id)}`;
  const back = () => el("a", { class: "btn btn--ghost btn--lg", href: "#/m" }, "Mis rutas");

  function scanForm(stop) {
    const input = el("input", {
      class: "input", id: "scan", required: true, maxlength: 32,
      autocomplete: "off", autocapitalize: "characters", spellcheck: "false",
    });
    const button = el("button", { class: "btn btn--primary btn--lg", type: "submit" }, "Confirmar");
    return el("form", {
      class: "stack",
      onsubmit: async (event) => {
        event.preventDefault();
        if (button.disabled) return;
        button.disabled = true; // evita el doble toque
        try {
          const next = await api(`${url}/stops/${stop.seq}/confirm`, { method: "POST", body: { scanned_code: input.value } });
          toast(next.status === "COMPLETADA" ? "Ruta completada" : "Parada confirmada", "success");
          if (!alive) return;
          render(next);
          window.scrollTo(0, 0);
        } catch (err) {
          button.disabled = false;
          input.select();
          if (err.code === "PARADA_FUERA_DE_ORDEN" || err.code === "TRANSICION_NO_PERMITIDA") load();
        }
      },
    },
      el("label", { class: "field", for: "scan" }, el("span", { class: "field-label" }, "Escanea la ubicación"), input),
      button,
      el("button", {
        class: "btn btn--ghost btn--lg", type: "button",
        onclick: () => { input.value = stop.location_code; button.focus(); },
      }, "Simular escaneo correcto"));
  }

  function startButton() {
    const button = el("button", {
      class: "btn btn--primary btn--lg", type: "button",
      onclick: async () => {
        button.disabled = true;
        try {
          const next = await api(`${url}/start`, { method: "POST" });
          if (alive) render(next);
        } catch {
          if (alive) load(); // api() ya avisa; puede que la ruta se haya anulado
        }
      },
    }, "Empezar ruta");
    return button;
  }

  function render(route) {
    const pending = route.stops.filter((s) => s.status === "PENDIENTE");
    const fresh = route.status === "GENERADA"; // sin empezar: ruta completa y botón
    const stop = route.status === "EN_CURSO" ? pending[0] : undefined;
    const upcoming = fresh ? pending : stop ? pending.slice(1) : [];
    // tramo actual: del depósito o la última recogida a la parada pendiente
    const leg = stop && [route.stops[route.stops.indexOf(stop) - 1]?.waypoint_index ?? 0, stop.waypoint_index];

    page.replaceChildren(...[
      head(route.order_reference),
      el("div", { class: "row" },
        el("strong", {}, `${route.n_picked} / ${route.n_stops}`),
        el("progress", { class: "pick-progress", max: route.n_stops, value: route.n_picked, "aria-label": "Paradas recogidas" }),
        statusBadge(route.status)),
      stop
        ? el("div", { class: "card card--accent-pink stack" },
          el("div", { class: "kicker" }, `Parada ${stop.seq} de ${route.n_stops}`),
          el("div", { class: "kpi-value" }, stop.location_code),
          el("div", {}, `Pasillo ${stop.aisle}, posición ${stop.position}, lado ${stop.side === "L" ? "izquierdo" : "derecho"}`),
          stop.items.map((i) =>
            el("div", {}, el("strong", { class: "pick-qty" }, `${i.quantity} × `), `${i.product_name} (${i.product_code})`)))
        : !fresh && el("p", { class: "note" }, route.status === "COMPLETADA"
          ? "Ruta completada. El pedido está preparado y el stock, actualizado."
          : "Esta ruta ya no está activa."),
      (stop || fresh) && (can("routes.confirm_stop")
        ? (fresh ? startButton() : scanForm(stop))
        : el("p", { class: "note" }, "Solo el mozo asignado o un encargado pueden confirmar paradas.")),
      upcoming.length > 0 && el("details", {
        class: "card", open: upcomingOpen,
        ontoggle: (event) => { upcomingOpen = event.target.open; },
      },
        el("summary", {}, `${fresh ? "Paradas" : "Siguientes paradas"} (${upcoming.length})`),
        el("ul", {}, upcoming.map((s) => el("li", {}, el("strong", {}, `${s.seq}. ${s.location_code}`), ` · ${itemsText(s)}`)))),
      el("div", { class: "card" }, createMap(layout, route, stop ? { leg, currentSeq: stop.seq, animate: true } : {})),
      back(),
    ].filter(Boolean));
    document.getElementById("scan")?.focus({ preventScroll: true });
  }

  async function load() {
    try {
      layout ??= await api("/api/warehouse/layout");
      const route = await api(url);
      if (alive) render(route);
    } catch (err) {
      if (alive) page.replaceChildren(el("p", { class: "empty" }, err.detail ?? "No se pudo cargar la ruta."), back());
    }
  }

  load();
  return () => { alive = false; };
});
