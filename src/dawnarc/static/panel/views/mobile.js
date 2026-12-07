// Vista stub del núcleo; la sustituye su módulo propietario (CLAUDE.md §7.3).
import { registerView } from "../app.js";
import { el } from "../ui.js";

registerView("#/m", (container) => {
  container.append(el("h1", {}, "Tus rutas"), el("p", {}, "Pendiente."));
});
registerView("#/m/:id", (container) => {
  container.append(el("h1", {}, "Vista móvil"), el("p", {}, "Pendiente."));
});
