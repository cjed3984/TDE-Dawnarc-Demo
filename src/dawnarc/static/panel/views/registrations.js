// Altas de clientes por Telegram (#/registrations): pendientes arriba, revisadas plegadas.
import { api } from "../api.js";
import { registerView, can } from "../app.js";
import { el, toast } from "../ui.js";

const POLL_MS = 3000;
const STATES = { PENDIENTE: ["Pendiente", "orange"], APROBADA: ["Aprobada", "teal"], RECHAZADA: ["Rechazada", "red"] };

const date = (iso) =>
  new Date(iso).toLocaleString("es-ES", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const field = (label, control) =>
  el("label", { class: "field" }, el("span", { class: "field-label" }, label), control);

registerView("#/registrations", (container) => {
  const pending = el("div", { class: "grid-2" });
  const empty = el("p", { class: "empty", hidden: true }, "No hay altas pendientes de revisar.");
  const reviewedList = el("div", { class: "grid-2" });
  const reviewedTitle = el("summary", { class: "card-title", style: "padding: 12px 0; cursor: pointer" });
  const reviewed = el("details", { hidden: true }, reviewedTitle, reviewedList);
  // Una tarjeta solo se rehace si cambia: así no se pierde lo que se está escribiendo.
  const cards = new Map();
  let alive = true;
  let timer = null;

  async function act(button, path, body, done) {
    button.disabled = true;
    try {
      await api(path, { method: "POST", body });
      toast(done, "success");
    } catch { /* api() ya ha avisado */ }
    button.disabled = false;
    clearTimeout(timer);
    poll();
  }

  function actions(r, customers) {
    const path = `/api/registrations/${r.id}`;
    const samePhone = customers.find((c) => c.phone === r.phone);
    const approve = (button, customerId, question) => {
      if (window.confirm(question)) {
        act(button, `${path}/approve`, { customer_id: customerId }, `Alta de ${r.business_name} aprobada.`);
      }
    };
    const asNew = el("button", {
      type: "button", class: "btn btn--primary", disabled: Boolean(samePhone),
      onclick: () => approve(asNew, null, `¿Dar de alta ${r.business_name} como cliente nuevo? Podrá hacer pedidos.`),
    }, "Aprobar como cliente nuevo");
    const select = el("select", { class: "select" },
      el("option", { value: "" }, "Elige un cliente"),
      customers.map((c) => el("option", { value: c.id }, c.name)));
    select.value = samePhone?.id ?? "";
    const associate = el("button", {
      type: "button", class: "btn",
      onclick: () => {
        if (!select.value) { toast("Elige el cliente al que quieres asociarlo.", "warning"); return; }
        const name = select.selectedOptions[0].textContent;
        approve(associate, Number(select.value),
          `¿Asociar esta cuenta de Telegram a ${name}? Podrá hacer pedidos en su nombre.`);
      },
    }, "Asociar a este cliente");
    const reason = el("input", { class: "input", maxlength: 300, autocomplete: "off" });
    const reject = el("button", {
      type: "button", class: "btn btn--danger",
      onclick: () => {
        const text = reason.value.trim();
        if (!text) { toast("Escribe el motivo: se le enseñará al cliente.", "warning"); reason.focus(); return; }
        act(reject, `${path}/reject`, { reason: text }, `Alta de ${r.business_name} rechazada.`);
      },
    }, "Rechazar");
    return [
      samePhone && el("p", { class: "note" },
        `El teléfono ya es de ${samePhone.name}. Comprueba que es quien dice ser y asócialo a ese cliente.`),
      el("div", { class: "row" }, asNew),
      field("Cliente existente", select),
      el("div", { class: "row" }, associate),
      field("Motivo del rechazo", reason),
      el("div", { class: "row" }, reject),
    ];
  }

  function card(r, customers) {
    const [label, color] = STATES[r.status];
    const rows = [
      ["CIF", r.tax_id],
      ["Dirección", `${r.address}, ${r.city}`],
      ["Contacto", r.contact_name],
      ["Teléfono", r.phone],
      ["Telegram", `${r.telegram_name ?? "Sin nombre"} · ID ${r.telegram_user_id}`],
      ["Enviada", date(r.created_at)],
    ];
    if (r.reviewed_by) rows.push(["Revisada", `${r.reviewed_by} · ${date(r.reviewed_at)}`]);
    if (r.customer) rows.push(["Cliente", r.customer]);
    if (r.review_note) rows.push(["Motivo", r.review_note]);
    return el("article", { class: `card card--accent-${color} stack` },
      el("div", { class: "row" },
        el("h2", { class: "card-title" }, r.business_name),
        el("span", { class: `pill pill--${color}` }, label)),
      el("table", { class: "table table--compact" },
        el("tbody", {}, rows.map(([name, value]) => el("tr", {},
          el("th", { scope: "row" }, name), el("td", {}, value))))),
      r.status === "PENDIENTE" && can("registrations.review") && actions(r, customers));
  }

  async function poll() {
    try {
      const [list, customers] = await Promise.all([api("/api/registrations"), api("/api/customers")]);
      if (!alive) return;
      const node = (r) => {
        const key = r.status === "PENDIENTE" ? `${r.status}|${customers.length}` : r.status;
        if (cards.get(r.id)?.key !== key) cards.set(r.id, { key, node: card(r, customers) });
        return cards.get(r.id).node;
      };
      const waiting = list.filter((r) => r.status === "PENDIENTE").map(node);
      const done = list.filter((r) => r.status !== "PENDIENTE").map(node);
      // Solo se repinta si cambia algo, para no quitar el foco cada 3 s.
      for (const [parent, nodes] of [[pending, waiting], [reviewedList, done]]) {
        if (nodes.length !== parent.children.length || nodes.some((n, i) => parent.children[i] !== n)) {
          parent.replaceChildren(...nodes);
        }
      }
      empty.hidden = waiting.length > 0;
      reviewed.hidden = done.length === 0;
      reviewedTitle.textContent = `Revisadas (${done.length})`;
    } catch { /* api() ya ha avisado; se reintenta */ }
    if (alive) {
      clearTimeout(timer);
      timer = setTimeout(poll, POLL_MS);
    }
  }

  container.append(el("div", { class: "page stack" },
    el("div", { class: "page-header" }, el("h1", { class: "page-title" }, "Altas de clientes")),
    el("p", {}, "Nadie puede pedir por Telegram hasta que una persona comprueba quién es."),
    empty, pending, reviewed));
  poll();
  return () => { alive = false; clearTimeout(timer); };
});
