// Contrato CLAUDE.md §7.3: registerView, navigate, currentUser. Router por hash con parámetros.
import { renderDesign } from "./design.js";
import { el, toast } from "./ui.js";

const views = [];
let cleanup = null;
let users = [];
const USER_KEY = "dawnarc.userId";
const THEME_KEY = "dawnarc.theme";
const ROLES = { GERENTE: "Gerente", GESTOR_ALMACEN: "Gestión de almacén", ENCARGADO: "Encargado", MOZO: "Mozo", VISITANTE: "solo lectura" };
const TITLES = [
  [/^#\/$/, "Resumen"],
  [/^#\/orders$/, "Pedidos"],
  [/^#\/orders\//, "Detalle del pedido"],
  [/^#\/stock$/, "Inventario"],
  [/^#\/routes\//, "Ruta de picking"],
  [/^#\/m$/, "Tus rutas"],
  [/^#\/m\//, "Ruta en curso"],
  [/^#\/design$/, "Componentes"],
];

export function registerView(pattern, render) {
  const names = [];
  const regex = new RegExp(
    "^" + pattern.replace(/:(\w+)/g, (_, name) => (names.push(name), "([^/]+)")) + "$",
  );
  views.push({ regex, names, render });
}

export function navigate(hash) {
  if (location.hash === hash) route();
  else location.hash = hash;
}

// Para ocultar lo que el usuario no puede hacer; quien manda es la API (permisos de /api/users).
export function can(action) {
  return currentUser()?.permissions?.includes(action) ?? false;
}

export function currentUser() {
  let id = null;
  try { id = Number(localStorage.getItem(USER_KEY)); } catch { /* sin localStorage */ }
  return users.find((u) => u.id === id) ?? users[0] ?? null;
}

registerView("#/design", renderDesign);

function route() {
  try {
    if (typeof cleanup === "function") cleanup();
  } catch (err) {
    console.error(err);
  }
  cleanup = null;
  const hash = location.hash || "#/";

  document.body.classList.toggle("is-mobile", /^#\/m(\/|$)/.test(hash));
  const title = TITLES.find(([regex]) => regex.test(hash))?.[1] ?? "No encontrada";
  document.getElementById("view-title").textContent = title;
  document.title = `${title} · DawnArc`;
  for (const link of document.querySelectorAll(".sidebar nav a")) {
    const href = link.getAttribute("href");
    const active = href === "#/" ? hash === "#/" : hash === href || hash.startsWith(`${href}/`);
    if (active) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }

  // Un contenedor nuevo por vista: una respuesta que llegue tarde no pinta sobre la siguiente.
  const container = el("div");
  document.getElementById("view").replaceChildren(container);
  try {
    for (const view of views) {
      const match = hash.match(view.regex);
      if (match) {
        const params = Object.fromEntries(view.names.map((n, i) => [n, decodeURIComponent(match[i + 1])]));
        const result = view.render(container, params);
        if (result instanceof Promise) {
          // Vista async: su limpieza llega tarde; si ya se ha salido de la vista, se ejecuta al momento.
          result
            .then((fn) => {
              if (typeof fn !== "function") return;
              if (container.isConnected) cleanup = fn;
              else fn();
            })
            .catch((err) => {
              console.error(err);
              container.replaceChildren(el("div", { class: "empty" }, "No se ha podido mostrar esta página. Recárgala."));
            });
        } else {
          cleanup = result ?? null;
        }
        return;
      }
    }
    container.append(el("div", { class: "empty" }, el("p", {}, "Esta página no existe."), el("a", { href: "#/" }, "Ir al resumen")));
  } catch (err) {
    console.error(err);
    container.replaceChildren(el("div", { class: "empty" }, "No se ha podido mostrar esta página. Recárgala."));
  }
}

function setupTheme() {
  const button = document.getElementById("theme-toggle");
  const root = document.documentElement;
  const sync = () => button.setAttribute("aria-pressed", String(root.dataset.theme === "dark"));
  sync();
  button.addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    try { localStorage.setItem(THEME_KEY, root.dataset.theme); } catch { /* sin localStorage */ }
    sync();
  });
}

export async function start() {
  setupTheme();
  const view = document.getElementById("view");
  // Botón y no enlace: un href="#view" lo interpretaría el router.
  document.getElementById("skip").addEventListener("click", () => view.focus());
  try {
    const res = await fetch("/api/users");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    users = await res.json();
  } catch {
    toast("No se han podido cargar los usuarios. Recarga la página.", "danger");
  }
  const select = document.getElementById("user-select");
  for (const u of users) select.append(new Option(`${u.name} (${ROLES[u.role] ?? u.role})`, u.id));
  select.value = currentUser()?.id ?? "";
  select.addEventListener("change", () => {
    try { localStorage.setItem(USER_KEY, select.value); } catch { /* sin localStorage */ }
    users.sort((a, b) => (b.id === Number(select.value)) - (a.id === Number(select.value)));  // vale sin localStorage
    route();
  });
  window.addEventListener("hashchange", () => {
    route();
    window.scrollTo(0, 0);
    view.focus({ preventScroll: true });
  });
  route();
}
