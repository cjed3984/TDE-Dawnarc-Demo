// Vista stub del núcleo; la sustituye su módulo propietario (CLAUDE.md §7.3).
import { registerView } from "../app.js";
import { el } from "../ui.js";

registerView("#/routes/:id", (container) => {
  container.append(el("h1", {}, "Ruta"), el("p", {}, "Pendiente."));
});
