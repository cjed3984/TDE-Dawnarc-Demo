// Plano del almacén en SVG. Frontal abajo (depósito), trasero arriba. Unidades: metros.
const NS = "http://www.w3.org/2000/svg";

function node(tag, attrs, text) {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (text !== undefined) n.textContent = text;
  return n;
}

export function drawMap(svg, layout, route) {
  const length = layout.aisle_length;
  const width = layout.aisle_x[layout.aisle_x.length - 1];
  const x = (v) => v;
  const y = (v) => length - v;
  const band = 1.6;
  svg.setAttribute("viewBox", `-3 -3 ${width + 6} ${length + 7}`);
  svg.setAttribute("width", "100%");
  svg.style.maxHeight = "70vh";
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", `Plano del almacén con ${route.stops.length} paradas. La lista de paradas da el mismo recorrido en texto.`);
  svg.replaceChildren();

  const marker = node("marker", { id: "arrow", viewBox: "0 0 10 10", refX: 5, refY: 5, markerWidth: 3, markerHeight: 3, orient: "auto" });
  marker.append(node("path", { d: "M0 0 L10 5 L0 10 z", style: "fill: var(--accent)" }));
  const defs = node("defs", {});
  defs.append(marker);
  svg.append(defs);

  for (const v of [0, length]) {
    svg.append(node("rect", { x: -1, y: y(v) - band / 2, width: width + 2, height: band, style: "fill: var(--surface-2)" }));
  }
  layout.aisle_x.forEach((ax, i) => {
    svg.append(node("rect", { x: x(ax) - 0.7, y: y(length) + band / 2, width: 1.4, height: length - band, style: "fill: var(--border)" }));
    svg.append(node("text", { x: x(ax), y: -1.4, "text-anchor": "middle", "font-size": 1.3, style: "fill: var(--muted)" }, `P${String(i).padStart(2, "0")}`));
  });

  // un punto intermedio por tramo para que cada tramo lleve su flecha
  const points = [];
  route.waypoints.forEach((w, i) => {
    const prev = route.waypoints[i - 1];
    if (prev) points.push(`${x((prev.x + w.x) / 2)},${y((prev.y + w.y) / 2)}`);
    points.push(`${x(w.x)},${y(w.y)}`);
  });
  svg.append(node("polyline", {
    points: points.join(" "), "marker-mid": "url(#arrow)",
    style: "fill: none; stroke: var(--accent); stroke-width: .35; stroke-linejoin: round",
  }));

  svg.append(node("rect", { x: x(layout.depot_x) - 1.1, y: y(0) - 0.8, width: 2.2, height: 1.6, rx: 0.4, style: "fill: var(--text)" }));
  svg.append(node("text", { x: x(layout.depot_x), y: y(0) + 2.6, "text-anchor": "middle", "font-size": 1.3, style: "fill: var(--text)" }, "Depósito"));

  const seen = new Map(); // dos paradas en el mismo punto (lados L y R) se separan
  for (const stop of route.stops) {
    const key = `${stop.aisle}-${stop.position}`;
    const shift = seen.get(key) ? 1.8 : 0;
    seen.set(key, true);
    const cx = x(layout.aisle_x[stop.aisle]) + shift;
    const cy = y((stop.position - 0.5) * layout.location_length);
    const done = stop.status === "RECOGIDA";
    const g = node("g", {});
    g.append(
      node("title", {}, `Parada ${stop.seq}: ${stop.location_code}${done ? " (recogida)" : ""}`),
      node("circle", { cx, cy, r: 0.85, style: `fill: var(${done ? "--teal" : "--muted"}); stroke: var(--surface); stroke-width: .2` }),
      node("text", { x: cx, y: cy + 0.4, "text-anchor": "middle", "font-size": 1.05, "font-weight": 700, style: "fill: #fff" }, stop.seq),
    );
    svg.append(g);
  }
  return svg;
}

export function createMap(layout, route) {
  return drawMap(document.createElementNS(NS, "svg"), layout, route);
}
