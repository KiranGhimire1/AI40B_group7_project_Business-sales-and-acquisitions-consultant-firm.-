/* Revenue and profit line chart on the dashboard. Point at it to read a day or week. */
(function () {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const HEIGHT = 250, TOP = 14, BOTTOM = 30, LEFT = 66, RIGHT = 12;
  const LINES = [["revenue", "Revenue", "#ffb454"], ["profit", "Profit", "#7fe3d4"]];

  class SalesChart {
    constructor(el, points) {
      this.el = el;
      this.points = points;
      this.draw();
      new ResizeObserver(() => { if (el.clientWidth !== this.width) this.draw(); }).observe(el);
      el.addEventListener("pointermove", (e) => this.point(e));
      el.addEventListener("pointerleave", () => this.leave());
      new IntersectionObserver((entries, observer) => {
        if (!entries.some((e) => e.isIntersecting)) return;
        el.classList.add("is-seen");
        observer.disconnect();
      }).observe(el);
    }

    static day(iso, withYear) {
      return new Date(iso + "T00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: withYear ? "numeric" : undefined });
    }

    // Same rules as the Money class in utils/formatting.py.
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
    y(value) { return HEIGHT - BOTTOM - ((HEIGHT - TOP - BOTTOM) * Math.max(value, 0)) / this.max; }

    draw() {
      this.width = this.el.clientWidth;
      this.max = SalesChart.ceiling(Math.max(...this.points.map((p) => p.revenue)));
      this.root = document.createElementNS(SVG_NS, "svg");
      this.root.setAttribute("viewBox", `0 0 ${this.width} ${HEIGHT}`);
      this.root.setAttribute("role", "img");
      this.root.setAttribute("aria-label", "Line chart of revenue and profit. The same figures are in the table below.");
      for (let i = 0; i <= 4; i++) {
        const value = (this.max * i) / 4;
        this.svg("line", { x1: LEFT, x2: this.width - RIGHT, y1: this.y(value), y2: this.y(value), stroke: "rgba(255,255,255,.12)" });
        this.svg("text", { x: LEFT - 10, y: this.y(value) + 4, "text-anchor": "end", "font-size": 12, fill: "#cdd8d7" }, SalesChart.money(value));
      }
      const last = this.points.length - 1, every = Math.ceil(this.points.length / Math.max(this.width / 95, 2));
      this.points.forEach((p, i) => {
        if ((last - i) % every) return;
        this.svg("text", { x: this.x(i), y: HEIGHT - 8, "text-anchor": i === last ? "end" : "middle", "font-size": 12, fill: "#cdd8d7" }, SalesChart.day(p.to));
      });
      LINES.forEach(([key, , color]) => {
        const d = this.points.map((p, i) => `${i ? "L" : "M"}${this.x(i).toFixed(1)},${this.y(p[key]).toFixed(1)}`).join("");
        if (key === "revenue") this.svg("path", { d: `${d}L${this.x(last)},${this.y(0)}L${this.x(0)},${this.y(0)}Z`, fill: color, opacity: 0.1, class: "appear" });
        this.svg("path", { d, class: "trace", pathLength: 1, "stroke-dasharray": 1, fill: "none", stroke: color, "stroke-width": 2, "stroke-linejoin": "round" });
      });
      this.guide = this.svg("line", { y1: TOP, y2: HEIGHT - BOTTOM, stroke: "rgba(255,255,255,.45)", visibility: "hidden" });
      this.dots = LINES.map(([, , color]) => this.svg("circle", { r: 5, fill: color, stroke: "#12262b", "stroke-width": 2, visibility: "hidden" }));
      this.tip = document.createElement("div");
      this.tip.className = "sales-chart__tip";
      this.tip.hidden = true;
      this.el.replaceChildren(this.root, this.tip);
    }

    point(e) {
      const at = e.clientX - this.el.getBoundingClientRect().left;
      const step = (this.width - LEFT - RIGHT) / Math.max(this.points.length - 1, 1);
      const i = Math.min(Math.max(Math.round((at - LEFT) / step), 0), this.points.length - 1);
      const p = this.points[i], x = this.x(i);
      this.guide.setAttribute("x1", x);
      this.guide.setAttribute("x2", x);
      this.guide.setAttribute("visibility", "visible");
      LINES.forEach(([key], n) => {
        this.dots[n].setAttribute("cx", x);
        this.dots[n].setAttribute("cy", this.y(p[key]));
        this.dots[n].setAttribute("visibility", "visible");
      });
      const when = document.createElement("span");
      when.textContent = p.from === p.to ? SalesChart.day(p.to, true) : `${SalesChart.day(p.from)} to ${SalesChart.day(p.to, true)}`;
      const lines = LINES.map(([key, name]) => {
        const line = document.createElement("div");
        line.textContent = `${name}: ${SalesChart.money(p[key])}`;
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

  document.addEventListener("DOMContentLoaded", () => {
    const data = document.getElementById("sales-data");
    if (data) new SalesChart(document.getElementById("chart-sales"), JSON.parse(data.textContent));
  });
})();
