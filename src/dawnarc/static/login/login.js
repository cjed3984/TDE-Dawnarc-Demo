const form = document.getElementById("login-form");
const error = document.getElementById("login-error");
const button = form.querySelector("button");

// Solo rutas del panel de este mismo sitio (sin redirecciones abiertas).
function destination() {
  const url = new URL(new URLSearchParams(location.search).get("next") ?? "/panel/", location.origin);
  if (url.origin !== location.origin || !url.pathname.startsWith("/panel/")) return "/panel/";
  // La redirección del servidor no ve el #hash, pero el navegador lo conserva en /login.
  return url.pathname + url.search + (url.hash || location.hash);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (button.disabled) return;
  button.disabled = true;
  error.textContent = "";
  const { username, password } = form.elements;
  let message = "No hay conexión con el servidor.";
  try {
    const res = await fetch("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: username.value.trim(), password: password.value }),
    });
    if (res.ok) {
      location.replace(destination());
      return;
    }
    const data = await res.json().catch(() => null);
    message = res.status === 422
      ? "Revisa el usuario y la contraseña."
      : typeof data?.detail === "string" ? data.detail : "No se ha podido entrar. Inténtalo de nuevo.";
  } catch { /* sin red */ }
  error.textContent = message;
  button.disabled = false;
  password.select();
});
