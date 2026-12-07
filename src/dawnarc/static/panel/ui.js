// Contrato CLAUDE.md §7.3: toast, statusBadge, el.
export function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs ?? {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "dataset") Object.assign(node.dataset, value);
    else if (key.startsWith("on") && typeof value === "function") node.addEventListener(key.slice(2).toLowerCase(), value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : String(child));
  }
  return node;
}

export function toast(message, kind = "info") {
  const area = document.getElementById("toasts");
  if (!area) return;
  // El polling puede repetir el mismo error cada 3 s: no se apilan.
  if ([...area.children].some((n) => n.textContent === message)) return;
  const node = el("div", { class: `toast toast--${kind}`, role: kind === "danger" ? "alert" : null }, message);
  area.append(node);
  setTimeout(() => node.remove(), kind === "danger" ? 6000 : 4000);
}

const STATUS = {
  PENDIENTE_REVISION: ["En revisión", "orange"],
  CONFIRMADO: ["Confirmado", "blue"],
  EN_PREPARACION: ["En preparación", "pink"],
  PREPARADO: ["Preparado", "teal"],
  EN_REPARTO: ["En reparto", "blue"],
  ENTREGADO: ["Entregado", "grey"],
  CANCELADO: ["Cancelado", "red"],
  GENERADA: ["Generada", "blue"],
  EN_CURSO: ["En curso", "pink"],
  COMPLETADA: ["Completada", "teal"],
  ANULADA: ["Anulada", "red"],
  RECALCULADA: ["Recalculada", "grey"],
  FALTANTE: ["Faltante", "red"],
};

export function statusBadge(status) {
  const [label, color] = STATUS[status] ?? [status, "grey"];
  return el("span", { class: `badge-status pill pill--${color}` }, label);
}
