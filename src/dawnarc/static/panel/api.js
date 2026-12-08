// Contrato CLAUDE.md §7.3: api(path, {method, body}) → JSON; lanza ApiError {status, code, detail}.
import { currentUser } from "./app.js";
import { toast } from "./ui.js";

export class ApiError extends Error {
  constructor(status, code, detail) {
    super(detail);
    this.status = status;
    this.code = code;
    this.detail = detail;
  }
}

export async function api(path, { method = "GET", body } = {}) {
  const headers = { Accept: "application/json" };
  const user = currentUser();
  if (user) headers["X-User-Id"] = String(user.id);
  if (body !== undefined) headers["Content-Type"] = "application/json";
  let res;
  try {
    res = await fetch(path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  } catch {
    const err = new ApiError(0, "SIN_CONEXION", "No hay conexión con el servidor.");
    toast(err.detail, "danger");
    throw err;
  }
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (res.status === 401 && data?.code === "NO_AUTENTICADO") {
    location.replace(`/login?next=${encodeURIComponent(location.pathname + location.search + location.hash)}`);
    return new Promise(() => {}); // la página se va: ni errores ni avisos en quien llamó
  }
  if (!res.ok) {
    const err = new ApiError(res.status, data?.code ?? "ERROR", data?.detail ?? "Error inesperado.");
    toast(err.detail, "danger");
    throw err;
  }
  return data;
}
