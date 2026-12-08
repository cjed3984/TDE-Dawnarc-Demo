// Plano del almacén en SVG. Frontal abajo (depósito), trasero arriba. Unidades: metros.
const NS = "http://www.w3.org/2000/svg";

function node(tag, attrs, text) {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (text !== undefined) n.textContent = text;
  return n;
}

export function drawMap(svg, layout, route, { currentSeq = null, animate = false, leg = null } = {}) {
  const length = layout.aisle_length;
  const width = layout.aisle_x[layout.aisle_x.length - 1];
  const x = (v) => v;
  const y = (v) => length - v;
  const band = 1.6;
  svg.setAttribute("viewBox", `-3 -3 ${width + 6} ${length + 7}`);
  svg.setAttribute("width", "100%");
  svg.style.maxHeight = "70vh";
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", `Plano del almacén con ${route.stops.length} paradas. La lista de paradas da el mismo recorrido en texto.${currentSeq ? ` Resaltada la parada ${currentSeq}.` : ""}`);
  svg.replaceChildren();

  for (const v of [0, length]) {
    svg.append(node("rect", { x: -1, y: y(v) - band / 2, width: width + 2, height: band, style: "fill: var(--surface-2)" }));
  }
  layout.aisle_x.forEach((ax, i) => {
    svg.append(node("rect", { x: x(ax) - 0.7, y: y(length) + band / 2, width: 1.4, height: length - band, style: "fill: var(--border)" }));
    svg.append(node("text", { x: x(ax), y: -1.4, "text-anchor": "middle", "font-size": 1.3, style: "fill: var(--muted)" }, `P${String(i).padStart(2, "0")}`));
  });

  // Con `leg` ([desde, hasta] sobre waypoints): lo recorrido atenuado y solo el tramo actual resaltado.
  const path = leg ? route.waypoints.slice(leg[0], leg[1] + 1) : route.waypoints;
  const line = (points, extra, cls = "") => node("polyline", {
    class: cls,
    points: points.map((w) => `${x(w.x)},${y(w.y)}`).join(" "),
    style: `fill: none; stroke: var(--accent); stroke-linejoin: round; stroke-linecap: round; ${extra}`,
  });
  if (leg) svg.append(line(route.waypoints.slice(0, leg[0] + 1), "stroke-width: .35; opacity: .3"));
  svg.append(line(path, `stroke-width: ${leg ? ".6" : ".35"}`, animate ? "map-route--anim" : ""));
  // Una flecha en medio de cada tramo, desplazada a la derecha de la marcha:
  // así la ida y la vuelta por el mismo pasillo no se tapan.
  const arrows = node("g", { style: "fill: var(--accent)" });
  path.forEach((w, i) => {
    const p = path[i - 1];
    if (!p) return;
    const dx = x(w.x) - x(p.x), dy = y(w.y) - y(p.y), len = Math.hypot(dx, dy);
    if (len < 2) return;
    const ux = dx / len, uy = dy / len;
    const mx = (x(p.x) + x(w.x)) / 2 - uy * 0.5, my = (y(p.y) + y(w.y)) / 2 + ux * 0.5;
    const deg = (Math.atan2(uy, ux) * 180) / Math.PI;
    arrows.append(node("path", { d: "M-.55 -.45 L.6 0 L-.55 .45 z", transform: `translate(${mx} ${my}) rotate(${deg})` }));
  });
  svg.append(arrows);

  svg.append(node("rect", { x: x(layout.depot_x) - 1.1, y: y(0) - 0.8, width: 2.2, height: 1.6, rx: 0.4, style: "fill: var(--text)" }));
  svg.append(node("text", { x: x(layout.depot_x), y: y(0) + 2.6, "text-anchor": "middle", "font-size": 1.3, style: "fill: var(--text)" }, "Depósito"));

  const seen = new Map(); // dos paradas en el mismo punto (lados L y R) se separan
  let top = null;
  for (const stop of route.stops) {
    const key = `${stop.aisle}-${stop.position}`;
    const shift = seen.get(key) ? 1.8 : 0;
    seen.set(key, true);
    const cx = x(layout.aisle_x[stop.aisle]) + shift;
    const cy = y((stop.position - 0.5) * layout.location_length);
    const done = stop.status === "RECOGIDA";
    const current = stop.seq === currentSeq;
    const r = current ? 1.25 : 0.85;
    const fill = done ? "--teal" : current ? "--pill-pink" : "--muted";
    const g = node("g", {});
    if (current) g.append(node("circle", { cx, cy, r: 2, style: "fill: none; stroke: var(--accent); stroke-width: .35" }));
    g.append(
      node("title", {}, `Parada ${stop.seq}: ${stop.location_code}${done ? " (recogida)" : current ? " (actual)" : ""}`),
      node("circle", { cx, cy, r, style: `fill: var(${fill}); stroke: var(--surface); stroke-width: .2` }),
      node("text", { x: cx, y: cy + 0.4, "text-anchor": "middle", "font-size": current ? 1.45 : 1.05, "font-weight": 700, style: "fill: #fff" }, stop.seq),
    );
    svg.append(g);
    if (current) top = g;
  }
  if (top) svg.append(top); // la actual, por encima de sus vecinas
  return svg;
}

export function createMap(layout, route, opts) {
  return drawMap(document.createElementNS(NS, "svg"), layout, route, opts);
}
