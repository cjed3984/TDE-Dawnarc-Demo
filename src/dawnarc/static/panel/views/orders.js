// Pedidos: tablero (#/orders) y detalle (#/orders/:id).
import { api } from "../api.js";
import { registerView, navigate, can } from "../app.js";
import { el, toast, statusBadge } from "../ui.js";
// Origen del pedido: [nombre, icono, color]. El actor «hermes» toma el nombre del canal.
const SOURCES = {
  WHATSAPP: ["WhatsApp", "💬", "teal"],
  TELEGRAM: ["Telegram", "✈️", "blue"],
  MANUAL: ["Manual", "✍️", "grey"],
};

const POLL_MS = 3000;
const COLUMNS = [
  ["PENDIENTE_REVISION", "En revisión"],
  ["CONFIRMADO", "Confirmado"],
  ["EN_PREPARACION", "En preparación"],
  ["PREPARADO", "Preparado"],
  ["EN_REPARTO", "En reparto"],
  ["ENTREGADO", "Entregado", true],
  ["CANCELADO", "Cancelado", true],
];

const number = (n) => n.toLocaleString("es-ES", { maximumFractionDigits: 1 });
const date = (iso) =>
  new Date(iso).toLocaleString("es-ES", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

function age(iso) {
  const minutes = Math.max(0, Math.round((Date.now() - new Date(iso)) / 60000));
  if (minutes < 60) return `hace ${minutes} min`;
  if (minutes < 1440) return `hace ${Math.floor(minutes / 60)} h`;
  return `hace ${Math.floor(minutes / 1440)} d`;
}

const button = (label, onclick, kind = "") =>
  el("button", { type: "button", class: `btn ${kind}`, onclick }, label);

const field = (label, control) =>
  el("label", { class: "field" }, el("span", { class: "field-label" }, label), control);

// Ejecuta una acción sin permitir dobles clics; api() ya avisa de los errores.
async function busy(node, action) {
  node.disabled = true;
  try {
    await action();
  } catch {
    node.disabled = false;
  }
}

// Líneas editables con selector de producto con búsqueda (datalist nativo).
function lineEditor(products, initial, onChange = () => {}) {
  const label = (p) => `${p.name} · ${p.code}`;
  const byLabel = new Map(products.map((p) => [label(p), p.id]));
  const byId = new Map(products.map((p) => [p.id, label(p)]));
  const list = el("datalist", { id: "product-options" }, products.map((p) => el("option", { value: label(p) })));
  const rows = el("div", { class: "stack" });

  function addRow(line = {}) {
    const product = el("input", {
      class: "input", list: "product-options", placeholder: "Busca un producto", autocomplete: "off",
      value: byId.get(line.product_id) ?? "",
    });
    const quantity = el("input", {
      class: "input", type: "number", min: 1, max: 999, step: 1, value: line.quantity ?? 1,
    });
    const row = el("div", { class: "stack" });
    row.append(
      field(line.product_id === null ? `Producto (pedía «${line.product_text}»)` : "Producto", product),
      el("div", { class: "row" }, field("Cantidad", quantity),
        button("Quitar", () => { row.remove(); onChange(); }, "btn--ghost")),
    );
    row.read = () => ({ product_id: byLabel.get(product.value), quantity: Number(quantity.value) });
    rows.append(row);
  }
  initial.forEach(addRow);
  rows.addEventListener("input", onChange);

  return {
    node: el("div", { class: "stack" }, list, rows,
      el("div", { class: "row" }, button("Añadir línea", () => { addRow(); onChange(); }, "btn--ghost"))),
    // Devuelve las líneas válidas o null (con aviso).
    read() {
      const lines = [...rows.children].map((row) => row.read());
      const valid = lines.length > 0 && lines.every(
        (l) => l.product_id && Number.isInteger(l.quantity) && l.quantity >= 1 && l.quantity <= 999);
      if (valid) return lines;
      toast("Revisa las líneas: elige un producto de la lista y una cantidad entre 1 y 999.", "warning");
      return null;
    },
  };
}

// ---------- Tablero ----------

registerView("#/orders", (container) => {
  const orders = new Map();
  const cards = new Map();
  const openColumns = new Set();
  const board = el("div", { class: "board" });
  const closed = el("div", { class: "grid-2" });
  const columns = el("div", { class: "stack" }, board, closed);
  const form = el("div");
  const empty = el("p", { class: "empty", hidden: true },
    "Aún no hay pedidos. Escribe al bot de Telegram de la demo para crear uno.");
  let since = null;
  let timer = null;
  let alive = true;
  let fresh = new Set();

  function card(order) {
    return el("a", { class: `board-card${fresh.has(order.id) ? " highlight-new" : ""}`, href: `#/orders/${order.id}` },
      el("strong", {}, order.reference),
      el("div", {}, order.customer ?? "Sin cliente"),
      el("div", { class: "row" },
        el("span", { class: `pill pill--${SOURCES[order.source][2]}` },
          `${SOURCES[order.source][1]} ${SOURCES[order.source][0]}`),
      ),
      el("div", {}, `${order.line_count} ${order.line_count === 1 ? "línea" : "líneas"} · `,
        el("span", { dataset: { created: order.created_at } }, age(order.created_at))),
    );
  }

  function draw() {
    const focused = document.activeElement?.getAttribute?.("href");
    const sorted = [...orders.values()].sort((a, b) => b.id - a.id);
    const nodesByColumn = COLUMNS.map(([status, title, folded]) => {
      const mine = sorted.filter((o) => o.status === status);
      const nodes = mine.map((o) => {
        if (!cards.has(o.id)) cards.set(o.id, card(o));
        return cards.get(o.id);
      });
      const heading = `${title} (${mine.length})`;
      if (!folded) return el("section", { class: "board-col" }, el("h2", { class: "card-title" }, heading), nodes);
      return el("details", {
        class: "board-col", open: openColumns.has(status),
        ontoggle: (e) => openColumns[e.target.open ? "add" : "delete"](status),
      }, el("summary", { class: "card-title", style: "padding: 12px 0; cursor: pointer" }, heading), nodes);
    });
    board.replaceChildren(...nodesByColumn.filter((n) => n.tagName === "SECTION"));
    closed.replaceChildren(...nodesByColumn.filter((n) => n.tagName === "DETAILS"));
    if (focused) columns.querySelector(`[href="${focused}"]`)?.focus();
    empty.hidden = orders.size > 0;
  }

  async function poll() {
    try {
      // Margen de 5 s: un pedido guardado justo durante la consulta anterior no se pierde.
      const query = since ? `?since=${encodeURIComponent(new Date(since - 5000).toISOString())}` : "";
      const changed = await api(`/api/orders${query}`);
      if (!alive) return;
      let dirty = since === null;
      fresh = new Set();
      for (const order of changed) {
        const known = orders.get(order.id);
        if (known?.updated_at === order.updated_at) continue;
        if (!known && since !== null) {
          fresh.add(order.id);
          if (order.source !== "MANUAL") {
            toast(`Nuevo pedido por ${SOURCES[order.source][0]} · ${order.reference}`, "success");
          }
        } else if (known && known.status !== order.status) {
          fresh.add(order.id);
        }
        orders.set(order.id, order);
        cards.delete(order.id);
        dirty = true;
      }
      since = changed.reduce((max, o) => Math.max(max, Date.parse(o.updated_at)), since ?? 0);
      if (dirty) draw();
      for (const node of columns.querySelectorAll("[data-created]")) node.textContent = age(node.dataset.created);
    } catch { /* api() ya ha avisado; se reintenta */ }
    if (alive) timer = setTimeout(poll, POLL_MS);
  }

  async function openForm() {
    const [customers, products] = await Promise.all([api("/api/customers"), api("/api/warehouse/products")]);
    const customer = el("select", { class: "select" }, customers.map((c) => el("option", { value: c.id }, c.name)));
    const editor = lineEditor(products, [{}]);
    const save = button("Crear pedido", () => {
      const lines = editor.read();
      if (!lines) return;
      busy(save, async () => {
        const order = await api("/api/orders", { method: "POST", body: { customer_id: Number(customer.value), lines } });
        toast(`Pedido ${order.reference} creado. Revísalo y confírmalo.`, "success");
        navigate(`#/orders/${order.id}`);
      });
    }, "btn--primary");
    form.replaceChildren(el("div", { class: "card stack" },
      el("h2", { class: "card-title" }, "Nuevo pedido"),
      field("Cliente", customer), editor.node,
      el("div", { class: "row" }, save, button("Descartar", () => form.replaceChildren(), "btn--ghost"))));
    customer.focus();
  }

  container.append(el("div", { class: "page stack" },
    el("div", { class: "page-header row" },
      el("h1", { class: "page-title" }, "Pedidos"),
      can("orders.create") && button("Nuevo pedido", () => openForm().catch(() => {}), "btn--primary")),
    form, empty, columns));
  poll();
  return () => { alive = false; clearTimeout(timer); };
});

// ---------- Detalle ----------

registerView("#/orders/:id", (container, { id }) => {
  const page = el("div", { class: "page stack" });
  let alive = true;
  let timer = null;
  let version = null;
  container.append(page);

  const setStatus = (status) => api(`/api/orders/${id}/status`, { method: "POST", body: { status } });

  async function load() {
    const order = await api(`/api/orders/${encodeURIComponent(id)}`);
    const review = order.status === "PENDIENTE_REVISION" && can("orders.review");
    const products = review ? await api("/api/warehouse/products") : [];
    if (!alive) return;
    version = order.updated_at;
    render(order, review, products);
  }

  function statusButton(label, status, kind, question) {
    const node = button(label, () => {
      if (question && !window.confirm(question)) return;
      busy(node, async () => { await setStatus(status); await load(); });
    }, kind);
    return node;
  }

  // La disponibilidad solo importa antes de preparar el pedido.
  function linesTable(lines, showStock) {
    return el("table", { class: "table" },
      el("thead", {}, el("tr", {}, ["Producto", "Cantidad", ...(showStock ? ["Disponibles"] : [])].map((h) => el("th", { scope: "col" }, h)))),
      el("tbody", {}, lines.map((l) => el("tr", {},
        el("td", {}, l.product_name ?? `«${l.product_text}» (sin reconocer)`),
        el("td", {}, l.quantity),
        showStock && el("td", {}, l.available === null ? "—" : el("span",
          { class: `pill pill--${l.available >= l.quantity ? "teal" : "red"}` },
          l.available >= l.quantity ? `${l.available}` : `Solo ${l.available}`))))));
  }

  // Botones de almacén para un pedido confirmado.
  function pickingCard() {
    const heuristic = el("select", { class: "select" }, el("option", { value: "" }, "Por defecto"));
    const picker = el("select", { class: "select" }, el("option", { value: "" }, "Sin asignar"));
    const result = el("div");
    let names = {};
    api("/api/heuristics").then((list) => {
      names = Object.fromEntries(list.map((h) => [h.key, h.name]));
      heuristic.append(...list.map((h) => el("option", { value: h.key }, h.name)));
    }).catch(() => {});
    api("/api/users").then((users) => picker.append(
      ...users.filter((u) => u.role === "MOZO").map((u) => el("option", { value: u.id }, u.name)),
    )).catch(() => {});

    const compare = button("Comparar heurísticas", () => busy(compare, async () => {
      const data = await api(`/api/warehouse/orders/${id}/compare`, { method: "POST" });
      // DECISIÓN: se admite lista, {results: [...]} o diccionario por clave.
      const raw = data.results ?? data.routes ?? data.heuristics ?? data;
      const rows = (Array.isArray(raw) ? raw : Object.entries(raw).map(([key, r]) => ({ heuristic: key, ...r })))
        .sort((a, b) => a.distance - b.distance);
      result.replaceChildren(el("table", { class: "table table--compact" },
        el("thead", {}, el("tr", {}, ["Heurística", "Distancia", "Mejora"].map((h) => el("th", { scope: "col" }, h)))),
        el("tbody", {}, rows.map((r) => el("tr", {},
          el("td", {}, r.name ?? names[r.heuristic ?? r.key] ?? r.heuristic ?? r.key),
          el("td", {}, `${number(r.distance)} m`),
          el("td", {}, `${number(r.improvement_pct)} %`))))));
      compare.disabled = false;
    }), "btn--ghost");

    const generate = button("Generar ruta", () => busy(generate, async () => {
      const route = await api(`/api/warehouse/orders/${id}/routes`, {
        method: "POST",
        body: {
          ...(heuristic.value && { heuristic: heuristic.value }),
          ...(picker.value && { assigned_user_id: Number(picker.value) }),
        },
      });
      navigate(`#/routes/${route.route_id ?? route.id}`);
    }), "btn--primary");

    return el("div", { class: "card stack" },
      el("h2", { class: "card-title" }, "Preparación en el almacén"),
      el("div", { class: "row" }, field("Heurística", heuristic), field("Mozo", picker)),
      el("div", { class: "row" }, generate, can("routes.compare") && compare),
      result);
  }

  function render(order, review, products) {
    const actions = el("div", { class: "row" });
    let body;
    if (review) {
      let dirty = false;
      const editor = lineEditor(products, order.lines, () => { dirty = true; });
      const save = async () => {
        const lines = editor.read();
        if (!lines) return false;
        await api(`/api/orders/${id}/lines`, { method: "PUT", body: { lines } });
        dirty = false;
        return true;
      };
      const saveButton = button("Guardar cambios", () => busy(saveButton, async () => {
        if (await save()) { toast("Líneas guardadas.", "success"); await load(); }
        else saveButton.disabled = false;
      }), "btn--ghost");
      const confirm = button("Confirmar pedido", () => busy(confirm, async () => {
        // Si hay una línea sin reconocer, save() obliga a elegir producto antes de confirmar.
        if ((dirty || order.lines.some((l) => l.product_id === null)) && !(await save())) {
          confirm.disabled = false;
          return;
        }
        try {
          await setStatus("CONFIRMADO");
          toast(`Pedido ${order.reference} confirmado.`, "success");
        } finally {
          await load();
        }
      }), "btn--primary");
      body = editor.node;
      if (can("orders.update_status")) actions.append(confirm);
      actions.append(saveButton);
    } else {
      body = linesTable(order.lines, ["PENDIENTE_REVISION", "CONFIRMADO"].includes(order.status));
    }
    if (can("orders.update_status")) {
      if (order.status === "PREPARADO") actions.append(statusButton("Salir a reparto", "EN_REPARTO", "btn--primary"));
      if (order.status === "EN_REPARTO") actions.append(statusButton("Entregado", "ENTREGADO", "btn--primary"));
      if (["PENDIENTE_REVISION", "CONFIRMADO"].includes(order.status)) {
        actions.append(statusButton("Cancelar", "CANCELADO", "btn--danger",
          `¿Cancelar el pedido ${order.reference}? No se puede deshacer.`));
      }
    }
    if (order.route && can("routes.view_all")) actions.append(el("a", { class: "btn btn--ghost", href: `#/routes/${order.route.id}` }, "Ver ruta"));

    // replaceChildren no ignora null/false como el(): se filtran.
    page.replaceChildren(...[
      el("div", { class: "row" }, el("a", { class: "btn btn--ghost", href: "#/orders" }, "← Pedidos")),
      el("div", { class: "row" },
        el("h1", { class: "page-title" }, `${order.reference} · ${order.customer ?? "Sin cliente"}`),
        statusBadge(order.status)),
      order.review_reasons.length > 0 && order.status === "PENDIENTE_REVISION" && el("div", { class: "note" },
        el("strong", {}, "Hay que revisarlo:"),
        el("ul", {}, order.review_reasons.map((r) => el("li", {}, r)))),
      el("div", { class: "grid-2" },
        el("div", { class: "card stack" },
          el("h2", { class: "card-title" }, order.source === "MANUAL" ? "Pedido manual" : "Mensaje original"),
          order.raw_text
            ? el("div", { class: "chat-bubble" }, order.raw_text)
            : el("p", { class: "empty" }, "Creado en el panel, sin mensaje."),
          order.customer_phone && el("p", {}, `Teléfono: ${order.customer_phone}`)),
        el("div", { class: "card stack" },
          el("h2", { class: "card-title" }, "Líneas del pedido"), body, actions)),
      order.status === "CONFIRMADO" && can("routes.generate") && pickingCard(),
      el("div", { class: "card" },
        el("h2", { class: "card-title" }, "Historial"),
        el("ol", { class: "timeline" }, order.events.map((e) => el("li", { class: "timeline-item" },
          statusBadge(e.to_status), " ",
          el("span", {}, [e.note, e.actor === "hermes" ? SOURCES[order.source][0] : e.actor === "sistema" ? "Sistema" : e.actor,
            date(e.created_at)].filter(Boolean).join(" · ")))))),
    ].filter(Boolean));
  }

  // Si otra persona (o el almacén) cambia el pedido, se vuelve a pintar.
  async function poll() {
    try {
      const order = await api(`/api/orders/${encodeURIComponent(id)}`);
      if (alive && order.updated_at !== version) await load();
    } catch { /* api() ya ha avisado */ }
    if (alive) timer = setTimeout(poll, POLL_MS);
  }

  load()
    .then(() => { if (alive) timer = setTimeout(poll, POLL_MS); })
    .catch(() => page.replaceChildren(el("p", { class: "empty" }, "No se puede mostrar este pedido."),
      el("a", { href: "#/orders" }, "Volver a pedidos")));
  return () => { alive = false; clearTimeout(timer); };
});
