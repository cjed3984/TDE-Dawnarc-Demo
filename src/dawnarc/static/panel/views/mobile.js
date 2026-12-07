// Vistas del operario: #/m (sus rutas) y #/m/:id (seguimiento con escaneo simulado).
import { api } from "../api.js";
import { currentUser, registerView } from "../app.js";
import { el, statusBadge, toast } from "../ui.js";

const head = (title) =>
  el("div", { class: "page-header" },
    el("div", {}, el("div", { class: "kicker" }, "Almacén · Operario"), el("h1", { class: "page-title" }, title)));

registerView("#/m", (container) => {
  let alive = true;
  const list = el("div", { class: "stack" }, el("p", { class: "empty" }, "Cargando…"));
  container.append(el("div", { class: "page" }, head("Tus rutas"), list));
  const user = currentUser();
  (async () => {
    try {
      const routes = (await api(`/api/warehouse/routes?assigned_user_id=${user?.id ?? 0}`))
        .filter((r) => r.status === "GENERADA" || r.status === "EN_CURSO");
      if (!alive) return;
      list.replaceChildren(...(routes.length
        ? routes.map((r) =>
          el("div", { class: "card stack" },
            el("div", { class: "row" }, el("h2", { class: "card-title" }, r.order_reference), statusBadge(r.status)),
            el("div", {}, `${r.n_picked} de ${r.n_stops} paradas`),
            el("a", { class: "btn btn--primary btn--lg", href: `#/m/${r.id}` }, "Abrir ruta")))
        : [el("p", { class: "empty" }, "No tienes rutas pendientes. Cuando te asignen una, aparecerá aquí.")]));
    } catch {
      if (alive) list.replaceChildren(el("p", { class: "empty" }, "No se pudieron cargar tus rutas."));
    }
  })();
  return () => { alive = false; };
});

registerView("#/m/:id", (container, { id }) => {
  let alive = true;
  const page = el("div", { class: "page" }, el("p", { class: "empty" }, "Cargando la ruta…"));
  container.append(page);
  const url = `/api/warehouse/routes/${encodeURIComponent(id)}`;
  const back = () => el("a", { class: "btn btn--ghost btn--lg", href: "#/m" }, "Mis rutas");

  function render(route) {
    const stop = route.stops.find((s) => s.status === "PENDIENTE");
    const open = (route.status === "GENERADA" || route.status === "EN_CURSO") && stop;
    const progress = el("div", { class: "row" },
      el("strong", {}, `${route.n_picked} / ${route.n_stops}`),
      el("progress", { max: route.n_stops, value: route.n_picked, "aria-label": "Paradas recogidas" }),
      statusBadge(route.status));

    if (!open) {
      page.replaceChildren(head(route.order_reference), progress,
        el("p", { class: "note" }, route.status === "COMPLETADA"
          ? "Ruta completada. El pedido está preparado y el stock, actualizado."
          : "Esta ruta ya no está activa."),
        back());
      return;
    }

    const input = el("input", {
      class: "input", id: "scan", required: true, maxlength: 32,
      autocomplete: "off", autocapitalize: "characters", spellcheck: "false",
    });
    const button = el("button", { class: "btn btn--primary btn--lg", type: "submit" }, "Confirmar");
    const form = el("form", {
      class: "stack",
      onsubmit: async (event) => {
        event.preventDefault();
        if (button.disabled) return;
        button.disabled = true; // evita el doble toque
        try {
          const next = await api(`${url}/stops/${stop.seq}/confirm`, { method: "POST", body: { scanned_code: input.value } });
          toast(next.status === "COMPLETADA" ? "Ruta completada" : "Parada confirmada", "success");
          if (alive) render(next);
        } catch (err) {
          button.disabled = false;
          input.select();
          if (err.code === "PARADA_FUERA_DE_ORDEN" || err.code === "TRANSICION_NO_PERMITIDA") load();
        }
      },
    },
      el("label", { class: "field", for: "scan" }, el("span", { class: "field-label" }, "Escanea la ubicación"), input),
      button);

    page.replaceChildren(
      head(route.order_reference),
      progress,
      el("div", { class: "card card--accent-pink stack" },
        el("div", { class: "kicker" }, `Parada ${stop.seq}`),
        el("div", { class: "kpi-value" }, stop.location_code),
        el("div", {}, `Pasillo ${stop.aisle}, posición ${stop.position}, lado ${stop.side === "L" ? "izquierdo" : "derecho"}`),
        stop.items.map((i) =>
          el("div", {}, el("strong", {}, `${i.quantity} × `), `${i.product_name} (${i.product_code})`))),
      form,
      back());
    input.focus();
  }

  async function load() {
    try {
      const route = await api(url);
      if (alive) render(route);
    } catch (err) {
      if (alive) page.replaceChildren(el("p", { class: "empty" }, err.detail ?? "No se pudo cargar la ruta."), back());
    }
  }

  load();
  return () => { alive = false; };
});
