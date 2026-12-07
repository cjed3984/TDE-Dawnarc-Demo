// Vista stub del núcleo; la sustituye su módulo propietario (CLAUDE.md §7.3).
import { registerView } from "../app.js";
import { el } from "../ui.js";

registerView("#/orders/:id", (container) => {
  container.append(el("h1", {}, "Pedido"), el("p", {}, "Pendiente."));
});
registerView("#/orders", (container) => {
  container.append(el("h1", {}, "Pedidos"), el("p", {}, "Pendiente."));
});
