// Vista stub del núcleo; la sustituye su módulo propietario (CLAUDE.md §7.3).
import { registerView } from "../app.js";
import { el } from "../ui.js";

registerView("#/stock", (container) => {
  container.append(el("h1", {}, "Inventario"), el("p", {}, "Pendiente."));
});
