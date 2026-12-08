// Arranque del panel (fuera del HTML para que la CSP no necesite 'unsafe-inline' en scripts).
import { start } from "./app.js";
import { toast } from "./ui.js";
// allSettled: si una vista falla al cargar, el resto del panel sigue funcionando.
const results = await Promise.allSettled([
  import("./views/dashboard.js"),
  import("./views/orders.js"),
  import("./views/registrations.js"),
  import("./views/stock.js"),
  import("./views/route.js"),
  import("./views/mobile.js"),
  import("./views/simulator.js"),
]);
for (const r of results.filter((r) => r.status === "rejected")) {
  console.error(r.reason);
  toast("Una parte del panel no se ha podido cargar. Recarga la página.", "danger");
}
start();
