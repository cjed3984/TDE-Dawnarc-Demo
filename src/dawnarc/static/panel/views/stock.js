// Vista #/stock: productos, buscador, entrada o ajuste y últimos movimientos.
import { api } from "../api.js";
import { can, registerView } from "../app.js";
import { el, toast } from "../ui.js";

const dateFormat = new Intl.DateTimeFormat("es-ES", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const REASON = { ENTRADA: "Entrada", AJUSTE: "Ajuste" };

const table = (headers, body, label) =>
  el("table", { class: "table table--compact", "aria-label": label },
    el("thead", {}, el("tr", {}, headers.map((h) => el("th", { scope: "col" }, h)))), body);
const field = (label, control) =>
  el("label", { class: "field", for: control.id }, el("span", { class: "field-label" }, label), control);

registerView("#/stock", (container) => {
  if (!can("stock.view")) {
    container.append(el("div", { class: "empty" }, el("p", {}, "Tu rol no puede ver el inventario."), el("a", { href: "#/m" }, "Ir a tus rutas")));
    return;
  }
  let alive = true;
  let products = [];
  let locations = [];
  const productRows = el("tbody", {});
  const movementRows = el("tbody", {});
  const search = el("input", { class: "input", id: "stock-q", type: "search", maxlength: 100, oninput: renderProducts });
  const lowOnly = el("input", { id: "stock-low", type: "checkbox", onchange: renderProducts });

  const product = el("select", { class: "select", id: "mv-product", required: true, onchange: renderLocations });
  const location = el("select", { class: "select", id: "mv-location", required: true });
  const reason = el("select", { class: "select", id: "mv-reason" },
    Object.entries(REASON).map(([value, label]) => el("option", { value }, label)));
  const quantity = el("input", { class: "input", id: "mv-qty", type: "number", min: -999, max: 999, step: 1, required: true });
  const note = el("input", { class: "input", id: "mv-note", maxlength: 200 });
  const submit = el("button", { class: "btn btn--primary", type: "submit" }, "Registrar");

  const form = el("form", {
    class: "card stack",
    onsubmit: async (event) => {
      event.preventDefault();
      submit.disabled = true;
      try {
        await api("/api/warehouse/movements", {
          method: "POST",
          body: {
            product_id: Number(product.value), location_id: Number(location.value),
            quantity: Number(quantity.value), reason: reason.value, note: note.value || null,
          },
        });
        toast("Stock actualizado", "success");
        quantity.value = "";
        note.value = "";
        await load();
      } catch { /* api() ya avisa */ } finally {
        submit.disabled = false;
      }
    },
  },
    el("h2", { class: "card-title" }, "Entrada o ajuste"),
    el("div", { class: "grid-3" },
      field("Producto", product), field("Ubicación", location), field("Tipo", reason),
      field("Cantidad (negativa para restar)", quantity), field("Nota (opcional)", note)),
    el("div", {}, submit));

  function renderLocations() {
    const current = products.find((p) => p.id === Number(product.value));
    const own = current?.locations ?? [];
    const ownIds = new Set(own.map((l) => l.location_id));
    location.replaceChildren(
      ...own.map((l) => el("option", { value: l.location_id }, `${l.code} (hay ${l.stock})`)),
      ...locations.filter((l) => !ownIds.has(l.id) && !l.products.length)
        .map((l) => el("option", { value: l.id }, `${l.code} (vacía)`)));
  }

  function renderProducts() {
    const fold = (t) => t.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "");
    const needle = fold(search.value.trim());
    const shown = products.filter((p) =>
      (!lowOnly.checked || p.below_min) && fold(`${p.code} ${p.name}`).includes(needle));
    productRows.replaceChildren(...(shown.length
      ? shown.map((p) =>
        el("tr", {},
          el("td", {}, p.name, el("div", {}, el("small", {}, p.code))),
          el("td", {}, p.locations.map((l) => el("div", {}, `${l.code}: ${l.stock}`))),
          el("td", {}, el("strong", {}, p.stock), el("div", {}, el("small", {}, `mín. ${p.min_stock}`)),
            p.below_min && el("span", { class: "pill pill--red" }, "Bajo"))))
      : [el("tr", {}, el("td", { colspan: 3, class: "empty" }, "Ningún producto coincide."))]));
  }

  function renderMovements(movements) {
    movementRows.replaceChildren(...(movements.length
      ? movements.map((m) =>
        el("tr", {},
          el("td", {}, m.product_name,
            el("div", {}, el("small", {}, `${m.location_code} · ${dateFormat.format(new Date(m.created_at))} · ${m.user_name}`))),
          el("td", {}, m.quantity > 0 ? `+${m.quantity}` : String(m.quantity)),
          el("td", {}, m.order_reference ? `Salida por pedido ${m.order_reference}` : REASON[m.reason] ?? m.reason,
            m.note && el("div", {}, m.note))))
      : [el("tr", {}, el("td", { colspan: 3, class: "empty" }, "Aún no hay movimientos."))]));
  }

  async function load() {
    try {
      const [p, m, l] = await Promise.all([
        api("/api/warehouse/products"),
        api("/api/warehouse/movements?limit=50"),
        api("/api/warehouse/locations"),
      ]);
      if (!alive) return;
      products = p;
      locations = l;
      const selected = product.value;
      product.replaceChildren(...p.map((x) => el("option", { value: x.id }, `${x.code} · ${x.name}`)));
      if (selected) product.value = selected;
      renderLocations();
      renderProducts();
      renderMovements(m);
    } catch { /* api() ya avisa */ }
  }

  container.append(el("div", { class: "page" },
    el("div", { class: "page-header" },
      el("div", {}, el("div", { class: "kicker" }, "Almacén"), el("h1", { class: "page-title" }, "Inventario"))),
    el("div", { class: "card stack" },
      el("div", { class: "row" }, field("Buscar por código o nombre", search),
        el("label", { class: "btn btn--ghost btn--lg", for: "stock-low" }, lowOnly, "Solo bajo mínimo")),
      table(["Producto", "Ubicaciones", "Stock"], productRows, "Productos")),
    can("stock.adjust") ? form : "",
    el("div", { class: "card stack" },
      el("h2", { class: "card-title" }, "Últimos movimientos"),
      table(["Movimiento", "Cantidad", "Motivo"], movementRows, "Movimientos"))));
  load();
  return () => { alive = false; };
});
