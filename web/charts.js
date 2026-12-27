// Small SVG charts, drawn by hand so the page needs no chart library.

function svg(tag, attributes, text) {
  const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const name in attributes) e.setAttribute(name, attributes[name]);
  if (text !== undefined) e.textContent = text;
  return e;
}

const percent = v => Math.round(v * 100) + "%";

// A square chart where being on the diagonal line means being exactly right.
function diagonalChart(element, { low, high, step, format, xLabel, yLabel, size = 440 }) {
  const left = 44,
    bottom = size - 46,
    right = size - 18,
    top = 26;
  const x = v => left + ((v - low) / (high - low)) * (right - left);
  const y = v => bottom - ((v - low) / (high - low)) * (bottom - top);
  element.setAttribute("viewBox", `0 0 ${size} ${size}`);
  element.replaceChildren();
  for (let v = low; v <= high + 1e-9; v += step) {
    element.append(svg("line", { x1: left, x2: right, y1: y(v), y2: y(v), stroke: "#d9d9d9" }));
    element.append(svg("text", { x: left - 8, y: y(v) + 4, "text-anchor": "end" }, format(v)));
    element.append(svg("text", { x: x(v), y: bottom + 19, "text-anchor": "middle" }, format(v)));
  }
  element.append(svg("line", { x1: x(low), y1: y(low), x2: x(high), y2: y(high), stroke: "#000" }));
  element.append(
    svg("text", { x: (left + right) / 2, y: size - 6, "text-anchor": "middle", class: "strong" }, xLabel),
  );
  element.append(svg("text", { x: 0, y: 13, class: "strong" }, yLabel));
  return { x, y, add: (...items) => element.append(...items) };
}

// One team's chance over the season.
function historyChart(points, paint, label) {
  const width = 360,
    height = 200,
    left = 38,
    right = width - 48,
    top = 12,
    bottom = height - 26;
  const highest = Math.max(...points.map(p => p.value));
  const ceiling = [0.1, 0.25, 0.5, 1].find(c => highest <= c);
  const day = p => new Date(p.date + "T12:00").getTime(),
    first = day(points[0]),
    last = day(points.at(-1));
  const x = p => left + ((day(p) - first) / (last - first || 1)) * (right - left),
    y = v => bottom - (v / ceiling) * (bottom - top);
  const chart = svg("svg", { viewBox: `0 0 ${width} ${height}`, role: "img", "aria-label": label });
  for (const v of [0, ceiling / 2, ceiling]) {
    chart.append(svg("line", { x1: left, x2: right, y1: y(v), y2: y(v), stroke: "#d9d9d9" }));
    chart.append(
      svg(
        "text",
        { x: left - 7, y: y(v) + 4, "text-anchor": "end" },
        (v * 100).toFixed((v * 100) % 1 ? 1 : 0) + "%",
      ),
    );
  }
  let shown = "",
    labelled = -99;
  for (const p of points) {
    const month = new Date(p.date + "T12:00").toLocaleDateString("en", { month: "short" });
    if (month !== shown && x(p) < right - 14 && x(p) > labelled + 34) {
      chart.append(svg("text", { x: x(p), y: height - 6 }, month));
      labelled = x(p);
    }
    shown = month;
  }
  chart.append(
    svg("polyline", {
      points: points.map(p => `${x(p)},${y(p.value)}`).join(" "),
      fill: "none",
      stroke: paint,
      "stroke-width": 3,
      "stroke-linejoin": "round",
    }),
  );
  const end = points.at(-1);
  chart.append(svg("circle", { cx: x(end), cy: y(end.value), r: 4.5, fill: paint }));
  chart.append(svg("text", { x: x(end) + 9, y: y(end.value) + 5, class: "strong" }, percent(end.value)));
  return chart;
}
