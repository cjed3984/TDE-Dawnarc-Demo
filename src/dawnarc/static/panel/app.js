// Contrato CLAUDE.md §7.3: registerView, navigate, currentUser. Router por hash con parámetros.
const views = [];
let cleanup = null;
let users = [];
const USER_KEY = "dawnarc.userId";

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

export function currentUser() {
  let id = null;
  try { id = Number(localStorage.getItem(USER_KEY)); } catch { /* sin localStorage */ }
  return users.find((u) => u.id === id) ?? users[0] ?? null;
}

function route() {
  if (typeof cleanup === "function") cleanup();
  cleanup = null;
  const hash = location.hash || "#/";
  const container = document.getElementById("view");
  container.replaceChildren();
  for (const view of views) {
    const match = hash.match(view.regex);
    if (match) {
      const params = Object.fromEntries(view.names.map((n, i) => [n, decodeURIComponent(match[i + 1])]));
      cleanup = view.render(container, params) ?? null;
      return;
    }
  }
  container.textContent = "Esta página no existe.";
}

export async function start() {
  try {
    users = await (await fetch("/api/users")).json();
  } catch {
    users = [];
  }
  const select = document.getElementById("user-select");
  if (select) {
    for (const u of users) select.append(new Option(`${u.name} (${u.role})`, u.id));
    select.value = currentUser()?.id ?? "";
    select.addEventListener("change", () => {
      try { localStorage.setItem(USER_KEY, select.value); } catch { /* sin localStorage */ }
      route();
    });
  }
  window.addEventListener("hashchange", route);
  route();
}
