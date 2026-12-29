/* The charts of the sales figures, on the dashboard and in the chat on Home.
   Exposes window.Charts = { draw }. LineChart: point at it to read a day or week. */
(function () {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const TOP = 14, BOTTOM = 30, LEFT = 66, RIGHT = 12;
  const COLORS = { revenue: "var(--main)", profit: "var(--second)" };

  // Charts draw themselves once they are on the screen (.is-seen in dashboard.css).
  function drawWhenSeen(el) {
    if (typeof IntersectionObserver !== "function") {
      el.classList.add("is-seen");
      return;
    }

    new IntersectionObserver((entries, observer) => {
      if (!entries.some((e) => e.isIntersecting)) return;
      el.classList.add("is-seen");
      observer.disconnect();
    }).observe(el);
  }

  class LineChart {
    // lines: [[key in each point, name], ...]. A point marked `forecast` is drawn dashed, with its range from low to high.
    constructor(el, points, lines, height, label) {
      this.el = el;
      this.points = points;
      this.lines = lines.map(([key, name]) => [key, name, COLORS[key]]);
      this.height = height;
      this.label = label;
      const next = points.findIndex((p) => p.forecast);
      this.known = next < 0 ? points.length : next;  // how many points have really happened
      this.draw();
      if (typeof ResizeObserver === "function") {
        new ResizeObserver(() => {
          if (el.clientWidth !== this.width) this.draw();
        }).observe(el);
      }
      el.addEventListener("pointermove", (e) => this.point(e));
      el.addEventListener("pointerleave", () => this.leave());
      drawWhenSeen(el);
    }

    static day(iso, withYear) {
      return new Date(iso + "T00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: withYear ? "numeric" : undefined });
    }

    // Same rules as the Money class in app/models/utils/formatting.py.
    static money(value) {
      const v = Math.abs(value), sign = value < 0 ? "-" : "";
      const short = (n) => n.toFixed(1).replace(/\.0$/, "");
      if (v >= 99.95e5) return `${sign}Rs ${short(v / 1e7)} Cr`;
      if (v >= 1e5) return `${sign}Rs ${short(v / 1e5)} L`;
      return `${sign}Rs ${Math.round(v).toLocaleString("en-IN")}`;
    }

    // A round number at or above the largest value, so the scale is easy to read.
    static ceiling(value) {
      const power = Math.pow(10, Math.floor(Math.log10(value || 1)));
      return [1, 2, 4, 6, 8, 10].find((n) => n * power >= value) * power;
    }

    svg(tag, attrs, text) {
      const node = document.createElementNS(SVG_NS, tag);
      Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, value));
      if (text) node.textContent = text;
      return this.root.appendChild(node);
    }

    x(i) { return LEFT + ((this.width - LEFT - RIGHT) * i) / Math.max(this.points.length - 1, 1); }
    y(value) { return this.height - BOTTOM - ((this.height - TOP - BOTTOM) * Math.max(value, 0)) / this.max; }

    draw() {
      this.width = this.el.clientWidth;
      this.max = LineChart.ceiling(Math.max(...this.points.map((p) => p.high || p.revenue)));
      this.root = document.createElementNS(SVG_NS, "svg");
      this.root.setAttribute("viewBox", `0 0 ${this.width} ${this.height}`);
      this.root.setAttribute("role", "img");
      this.root.setAttribute("aria-label", this.label);
      for (let i = 0; i <= 4; i++) {
        const value = (this.max * i) / 4;
        this.svg("line", { x1: LEFT, x2: this.width - RIGHT, y1: this.y(value), y2: this.y(value), stroke: "rgb(var(--on) / .12)" });
        this.svg("text", { x: LEFT - 10, y: this.y(value) + 4, "text-anchor": "end", "font-size": 12, fill: "var(--muted)" }, LineChart.money(value));
      }
      const last = this.points.length - 1, every = Math.ceil(this.points.length / Math.max(this.width / 95, 2));
      this.points.forEach((p, i) => {
        if ((last - i) % every) return;
        this.svg("text", { x: this.x(i), y: this.height - 8, "text-anchor": i === last ? "end" : "middle", "font-size": 12, fill: "var(--muted)" }, LineChart.day(p.to));
      });
      this.lines.forEach(([key, , color]) => {
        const at = (i, value) => `${this.x(i).toFixed(1)},${this.y(value).toFixed(1)}`;
        const d = "M" + this.points.slice(0, this.known).map((p, i) => at(i, p[key])).join("L");
        if (this.known <= last) this.forecast(key, color, at);
        if (key === "revenue") this.svg("path", { d: `${d}L${this.x(this.known - 1)},${this.y(0)}L${this.x(0)},${this.y(0)}Z`, fill: color, opacity: 0.1, class: "appear" });
        this.svg("path", { d, class: "trace", pathLength: 1, "stroke-dasharray": 1, fill: "none", stroke: color, "stroke-width": 2, "stroke-linejoin": "round" });
      });
      this.guide = this.svg("line", { y1: TOP, y2: this.height - BOTTOM, stroke: "rgb(var(--on) / .45)", visibility: "hidden" });
      this.dots = this.lines.map(([, , color]) => this.svg("circle", { r: 5, fill: color, stroke: "var(--deep)", "stroke-width": 2, visibility: "hidden" }));
      this.tip = document.createElement("div");
      this.tip.className = "sales-chart__tip";
      this.tip.hidden = true;
      this.el.replaceChildren(this.root, this.tip);
    }

    // The last real point joins up with the forecast, so the line has no gap.
    forecast(key, color, at) {
      const from = this.known - 1, ahead = this.points.slice(this.known);
      const start = at(from, this.points[from][key]);
      const high = ahead.map((p, i) => at(this.known + i, p.high)), low = ahead.map((p, i) => at(this.known + i, p.low));
      this.svg("path", { d: `M${start}L${high.join("L")}L${low.reverse().join("L")}Z`, fill: color, opacity: 0.2, class: "appear" });
      this.svg("path", {
        d: `M${start}L${ahead.map((p, i) => at(this.known + i, p[key])).join("L")}`, class: "appear", fill: "none",
        stroke: color, "stroke-width": 2, "stroke-dasharray": "2 6", "stroke-linecap": "round",
      });
    }

    point(e) {
      const at = e.clientX - this.el.getBoundingClientRect().left;
      const step = (this.width - LEFT - RIGHT) / Math.max(this.points.length - 1, 1);
      const i = Math.min(Math.max(Math.round((at - LEFT) / step), 0), this.points.length - 1);
      const p = this.points[i], x = this.x(i);
      this.guide.setAttribute("x1", x);
      this.guide.setAttribute("x2", x);
      this.guide.setAttribute("visibility", "visible");
      this.lines.forEach(([key], n) => {
        this.dots[n].setAttribute("cx", x);
        this.dots[n].setAttribute("cy", this.y(p[key]));
        this.dots[n].setAttribute("visibility", "visible");
      });
      const when = document.createElement("span");
      when.textContent = p.from === p.to ? LineChart.day(p.to, true) : `${LineChart.day(p.from)} to ${LineChart.day(p.to, true)}`;
      const lines = this.lines.map(([key, name]) => {
        const line = document.createElement("div");
        line.textContent = p.forecast ? `${name}: ${LineChart.money(p.low)} - ${LineChart.money(p.high)}` : `${name}: ${LineChart.money(p[key])}`;
        return line;
      });
      this.tip.replaceChildren(when, ...lines);
      this.tip.hidden = false;
      const right = x + 14 + this.tip.offsetWidth < this.width;
      this.tip.style.left = `${right ? x + 14 : Math.max(x - 14 - this.tip.offsetWidth, 0)}px`;
    }

    leave() {
      this.tip.hidden = true;
      [this.guide, ...this.dots].forEach((el) => el.setAttribute("visibility", "hidden"));
    }
  }

  function element(tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text) el.textContent = text;
    return el;
  }

  // One row for each item. Amounts below zero grow to the left from a middle line.
  function bars(items) {
    const most = Math.max(...items.map((i) => Math.abs(i.value))) || 1;
    const both = items.some((i) => i.value < 0);
    const list = element("ul", `bars${both ? " bars--both" : ""}`);
    items.forEach((item, i) => {
      const row = list.appendChild(element("li"));
      const track = element("span", "bars__track"), bar = track.appendChild(element("i", item.value < 0 ? "is-less" : ""));
      bar.style.setProperty("--i", i);
      bar.style.width = `${(Math.abs(item.value) / most) * (both ? 50 : 100)}%`;
      row.append(element("span", "bars__name", item.label), track, element("strong", "", item.text));
    });
    return list;
  }

  function dials(items) {
    const row = element("div", "chat-dials");
    items.forEach((item, i) => {
      const dial = row.appendChild(element("div", "chat-dial"));
      const ring = dial.appendChild(element("div", "dial__ring"));
      const svg = ring.appendChild(document.createElementNS(SVG_NS, "svg"));
      svg.setAttribute("viewBox", "0 0 120 120");
      svg.setAttribute("aria-hidden", "true");
      ["dial__track", "dial__fill"].forEach((name) => {
        if (name === "dial__fill" && !(item.fill > 0)) return;
        const circle = svg.appendChild(document.createElementNS(SVG_NS, "circle"));
        Object.entries({ class: name, cx: 60, cy: 60, r: 50, pathLength: 100 }).forEach(([k, v]) => circle.setAttribute(k, v));
        if (name === "dial__fill") circle.setAttribute("stroke-dasharray", `${item.fill} 100`);
        circle.style.setProperty("--i", i);
      });
      ring.appendChild(element("strong", "", item.text));
      dial.appendChild(element("span", "", item.label));
    });
    return row;
  }

  // Draws a chart from app/models/services/chart.py into the page.
  function draw(parent, chart) {
    const figure = parent.appendChild(element("figure", "chat-chart"));
    const head = figure.appendChild(element("figcaption", "", chart.title));
    if (chart.kind === "line") {
      if (chart.lines.length > 1) {
        const legend = head.appendChild(element("span", "legend"));
        chart.lines.forEach(([key, name]) => {
          legend.append(element("i", `legend__dot legend__dot--${key === "profit" ? "ebitda" : key}`), document.createTextNode(name));
        });
      }
      const total = LineChart.money(chart.points.filter((p) => !p.forecast).reduce((sum, p) => sum + p.revenue, 0));
      new LineChart(figure.appendChild(element("div", "chart sales-chart")), chart.points, chart.lines, 200, `${chart.title}: ${total}`);
    } else {
      figure.appendChild(chart.kind === "dials" ? dials(chart.items) : bars(chart.items));
    }
  }

  window.Charts = { draw };

  document.addEventListener("DOMContentLoaded", () => {
    const data = document.getElementById("sales-data");
    if (data) {
      new LineChart(document.getElementById("chart-sales"), JSON.parse(data.textContent), [["revenue", "Revenue"], ["profit", "Profit"]], 250,
        "Line chart of revenue and profit. The same figures are in the table below.");
    }
  });
})();
