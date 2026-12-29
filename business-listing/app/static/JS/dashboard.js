/* Dashboard charts and deal fixes. Plain ES6 classes + SVG, no libraries. */
(function () {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const COLORS = {
    main: "var(--main)", second: "var(--second)", ink: "var(--ink)", quiet: "rgb(var(--on) / .14)", grid: "rgb(var(--on) / .14)",
    muted: "var(--muted)", good: "var(--ok)", bad: "var(--danger)",
  };

  // ---------- formatting helpers ----------
  class Format {
    // Same rules as the Money class in app/models/utils/formatting.py: L is lakh, Cr is crore.
    static money(value) {
      if (value === null || value === undefined) return "-";
      const v = Math.abs(Number(value));
      if (v < 1e5) return Format.rupees(value);
      const text = v >= 99.95e5 ? (v / 1e7).toFixed(1).replace(/\.0$/, "") + " Cr" : (v / 1e5).toFixed(1).replace(/\.0$/, "") + " L";
      return (Number(value) < 0 ? "-" : "") + "Rs " + text;
    }
    static rupees(value) {
      const amount = Math.round(Number(value));
      const digits = String(Math.abs(amount));
      const head = digits.slice(0, -3).replace(/\B(?=(\d\d)+$)/g, ",");
      return (amount < 0 ? "-" : "") + "Rs " + (head ? head + "," : "") + digits.slice(-3);
    }
    static unit(value, unit) {
      if (value === null || value === undefined) return "-";
      if (unit === "pct") return Number(value).toFixed(1).replace(".0", "") + "%";
      if (unit === "hrs") return Math.round(value) + "h";
      if (unit === "npr") return Format.rupees(value);
      if (unit === "x") return Number(value).toFixed(1) + "x";
      return String(value);
    }
    static escape(text) {
      const d = document.createElement("div");
      d.textContent = text == null ? "" : String(text);
      return d.innerHTML;
    }
  }

  // ---------- charts ----------
  class Chart {
    constructor(el, data, options) {
      if (new.target === Chart) throw new TypeError("Chart is abstract");
      this.el = el;
      this.data = data;
      this.options = Object.assign({ width: 320, height: 200 }, options || {});
    }
    svg(tag, attrs, parent) {
      const node = document.createElementNS(SVG_NS, tag);
      Object.entries(attrs || {}).forEach(([k, v]) => node.setAttribute(k, v));
      if (parent) parent.appendChild(node);
      return node;
    }
    text(parent, x, y, content, attrs) {
      const t = this.svg("text", Object.assign({ x, y, "font-size": 11, fill: COLORS.muted, "text-anchor": "middle" }, attrs), parent);
      t.textContent = content;
      return t;
    }
    // The mark itself plus a blurred copy behind it, which is the glow.
    glowing(tag, attrs, parent, glow) {
      const both = this.svg("g", {}, parent);
      const halo = this.svg("g", { class: "glow" }, both);
      this.svg(tag, Object.assign({}, attrs, glow), halo);
      return this.svg(tag, attrs, both);
    }
    // Colours that fade from light to deep marigold, or light to deep teal.
    gradients(parent) {
      const defs = this.svg("defs", {}, parent);
      const add = (id, stops, attrs) => {
        const g = this.svg("linearGradient", Object.assign({ id: `${this.el.id}-${id}`, x1: 0, y1: 0, x2: 0, y2: 1 }, attrs), defs);
        stops.forEach(([offset, color, opacity]) => this.svg("stop", { offset, "stop-color": color, "stop-opacity": opacity }, g));
      };
      add("warm", [["0%", "#ffdc94", 1], ["100%", "#ff7a33", 1]]);
      add("fade", [["0%", "#ffb454", 0.42], ["100%", "#ff7a33", 0]]);
    }
    paint(id) {
      return `url(#${this.el.id}-${id})`;
    }
    // Starts the drawing when the chart is on screen. A chart that is only updated does not play again.
    play() {
      this.el.classList.toggle("chart--still", Boolean(this.options.still));
      if (typeof IntersectionObserver !== "function") {
        this.el.classList.add("is-seen");
        return;
      }
      new IntersectionObserver((entries, observer) => {
        if (!entries.some((e) => e.isIntersecting)) return;
        this.el.classList.add("is-seen");
        observer.disconnect();
      }, { threshold: 0.35 }).observe(this.el);
    }
    root() {
      this.el.innerHTML = "";
      this.play();
      const { width, height } = this.options;
      return this.svg("svg", { viewBox: `0 0 ${width} ${height}`, width: "100%", role: "img" }, this.el);
    }
    empty(message) {
      this.el.innerHTML = `<p class="chart__empty">${Format.escape(message)}</p>`;
    }
    render() {
      throw new Error("render() must be implemented by a subclass");
    }
  }

  class DonutChart extends Chart {
    render() {
      const { value, benchmark } = this.data;
      const s = this.root();
      const cx = this.options.width / 2, cy = 92, r = 64, stroke = 16;
      const circ = 2 * Math.PI * r;
      this.gradients(s);
      const pct = Math.max(0, Math.min(Number(value) || 0, 100));
      this.svg("circle", { cx, cy, r, fill: "none", stroke: COLORS.quiet, "stroke-width": stroke }, s);
      this.glowing("circle", {
        class: "ring", cx, cy, r, fill: "none", stroke: this.paint("warm"), "stroke-width": stroke, "stroke-linecap": "round",
        "stroke-dasharray": `${(pct / 100) * circ} ${circ}`, transform: `rotate(-90 ${cx} ${cy})`,
      }, s);
      this.text(s, cx, cy + 4, pct.toFixed(1) + "%", { "font-size": 26, "font-weight": 600, fill: COLORS.ink });
      this.text(s, cx, cy + 24, "EBITDA margin", { "font-size": 11 });
      if (benchmark !== null && benchmark !== undefined) {
        const better = pct >= benchmark;
        this.text(s, cx, 186, `Industry ${benchmark}% · ${better ? "above" : "below"} benchmark`,
          { "font-size": 12, "font-weight": 600, fill: better ? COLORS.good : COLORS.bad });
      }
    }
  }

  class BarChart extends Chart {
    render() {
      const items = this.data || [];
      if (!items.length) return this.empty(this.options.emptyText || "No data yet.");
      const s = this.root();
      const { width, height } = this.options;
      const fmt = this.options.format || ((v) => v);
      const top = 22, bottom = 34, left = 8, right = 8;
      const max = Math.max(...items.map((i) => Number(i.value))) || 1;
      const slot = (width - left - right) / items.length;
      const barW = Math.min(slot * 0.56, 48);
      this.gradients(s);
      this.svg("line", { x1: left, x2: width - right, y1: height - bottom, y2: height - bottom, stroke: COLORS.grid }, s);
      items.forEach((item, i) => {
        const h = ((height - top - bottom) * Number(item.value)) / max;
        const x = left + slot * i + (slot - barW) / 2;
        const y = height - bottom - h;
        const bar = { class: "grow", style: `--i:${i}`, x, y, width: barW, height: Math.max(h, 2), rx: 7 };
        if (this.options.highlightFirst && i > 0) this.svg("rect", Object.assign(bar, { fill: COLORS.quiet, stroke: COLORS.grid }), s);
        else this.glowing("rect", Object.assign(bar, { fill: this.paint("warm"), opacity: 1 - i * 0.14 }), s);
        this.text(s, x + barW / 2, y - 8, fmt(item.value), { class: "appear", style: `--i:${i}`, "font-weight": 600, fill: COLORS.ink });
        const label = item.label.length > 14 ? item.label.slice(0, 13) + "…" : item.label;
        this.text(s, x + barW / 2, height - bottom + 16, label, { "font-size": 10.5 });
      });
    }
  }

  class LineChart extends Chart {
    render() {
      const rows = this.data || [];
      if (rows.length < 2) return this.empty("Add at least two fiscal years to see the trend.");
      const s = this.root();
      const { width, height } = this.options;
      const top = 18, bottom = 30, left = 66, right = 24;
      const max = Math.max(...rows.map((r) => r.revenue)) * 1.1 || 1;
      const x = (i) => left + ((width - left - right) * i) / (rows.length - 1);
      const y = (v) => height - bottom - ((height - top - bottom) * v) / max;

      for (let g = 0; g <= 4; g++) {
        const val = (max / 4) * g;
        this.svg("line", { x1: left, x2: width - right, y1: y(val), y2: y(val), stroke: COLORS.grid, "stroke-dasharray": g ? "3 4" : "" }, s);
        this.text(s, left - 8, y(val) + 4, Format.money(val), { "text-anchor": "end", "font-size": 10 });
      }

      this.gradients(s);
      const path = (key) => rows.map((r, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(r[key]).toFixed(1)}`).join(" ");
      const revenuePath = path("revenue");
      this.svg("path", { d: `${revenuePath} L${x(rows.length - 1)},${y(0)} L${x(0)},${y(0)} Z`, class: "appear", fill: this.paint("fade") }, s);
      const line = (key, stroke, width) => this.glowing("path", {
        class: "trace", d: path(key), pathLength: 1, "stroke-dasharray": 1, fill: "none", stroke,
        "stroke-width": width, "stroke-linejoin": "round", "stroke-linecap": "round",
      }, s, { "stroke-width": width * 2.4 });
      line("ebitda", COLORS.second, 2.2);
      line("revenue", COLORS.main, 3);

      rows.forEach((r, i) => {
        this.svg("circle", { cx: x(i), cy: y(r.revenue), r: 4, class: "appear", style: `--i:${i * 2}`, fill: "#fff6e6", stroke: COLORS.main, "stroke-width": 2 }, s);
        this.svg("circle", { cx: x(i), cy: y(r.ebitda), r: 3, class: "appear", style: `--i:${i * 2}`, fill: COLORS.second }, s);
        this.text(s, x(i), height - bottom + 16, String(r.year), { "font-size": 10.5 });
        if (r.growth !== null && r.growth !== undefined) {
          this.text(s, x(i), y(r.revenue) - 10, (r.growth >= 0 ? "+" : "") + r.growth + "%",
            { class: "appear", style: `--i:${i * 2}`, "font-size": 10, "font-weight": 600, fill: r.growth >= 0 ? COLORS.good : COLORS.bad });
        }
      });
    }
  }

  // ---------- tables / cards ----------
  class BenchmarkTable {
    constructor(tbody) {
      this.tbody = tbody;
    }
    render(rows) {
      this.tbody.innerHTML = rows.map((r) => `
        <tr>
          <td>${Format.escape(r.label)}</td>
          <td><strong>${Format.unit(r.yours, r.unit)}</strong></td>
          <td class="muted">${Format.unit(r.industry, r.unit)}</td>
          <td><span class="pill ${r.better ? "pill--green" : "pill--red"}">${r.better ? "Better" : "Below"}</span></td>
        </tr>`).join("");
    }
  }

  class TipBoard {
    constructor(container, onToggle) {
      this.container = container;
      this.container.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-tip]");
        if (btn) onToggle(btn.dataset.tip, btn);
      });
    }
    static icon(tag) {
      const paths = {
        "Valuation impact": '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
        Operations: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M2 12h3M19 12h3M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1"/>',
        Growth: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
        "Deal readiness": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
      };
      return `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">${paths[tag] || paths["Valuation impact"]}</svg>`;
    }
    render(tips) {
      if (!tips.length) {
        this.container.innerHTML = '<p class="muted">Your business beats its industry on every metric. Nothing to fix right now.</p>';
        return;
      }
      this.container.innerHTML = tips.map((t) => `
        <article class="tip-card ${t.applied ? "is-applied" : ""}">
          <div class="tip-card__top">
            <span class="tile">${TipBoard.icon(t.tag)}</span>
            <span class="tip-card__tag">${Format.escape(t.tag)}</span>
          </div>
          <h3>${Format.escape(t.title)}</h3>
          <p>${Format.escape(t.description)}</p>
          <div class="tip-card__foot">
            <span class="tip-card__impact">${Format.escape(t.impact_label)}</span>
            <button type="button" class="tip-card__btn" data-tip="${Format.escape(t.code)}">
              ${t.applied ? "Applied ✓" : "Apply fix →"}
            </button>
          </div>
        </article>`).join("");
    }
  }

  // ---------- page controller ----------
  class DashboardView {
    constructor(data) {
      this.data = data;
      this.shown = {};
      this.still = false;
      this.table = new BenchmarkTable(document.getElementById("benchmark-rows"));
      this.tips = new TipBoard(document.getElementById("tips"), (code, btn) => this.toggleTip(code, btn));
    }

    bind(name, value) {
      document.querySelectorAll(`[data-bind="${name}"]`).forEach((el) => (el.textContent = value));
    }

    // Runs a rupee figure smoothly from what it showed before to its new value.
    count(name, value) {
      const from = this.shown[name] ?? (name === "valuation" ? 0 : this.data.valuation);
      this.shown[name] = value;
      if (from === value || matchMedia("(prefers-reduced-motion: reduce)").matches) return this.bind(name, Format.money(value));
      const start = performance.now();
      const tick = (now) => {
        const p = Math.min(Math.max((now - start) / 1300, 0), 1);
        if (this.shown[name] !== value) return;
        this.bind(name, Format.money(from + (value - from) * (1 - Math.pow(1 - p, 4))));
        if (p < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    }

    renderHero() {
      const d = this.data;
      this.count("valuation", d.valuation);
      this.count("potential", d.potential_valuation);
      this.bind("health", d.health_score);
      this.bind("health-label", d.health_label);
      const bar = document.querySelector('[data-bind="health-bar"]');
      if (bar) bar.style.width = d.health_score + "%";
      const row = document.querySelector('[data-bind="potential-row"]');
      if (row) row.hidden = !(d.potential_valuation > d.valuation);
    }

    renderAdjustments() {
      const list = document.getElementById("adjustments");
      if (!list) return;
      const items = this.data.adjustments || [];
      list.innerHTML = items.length
        ? items.map((a) => `<li><span>${Format.escape(a.reason)}</span><strong class="${a.change >= 0 ? "up" : "down"}">${a.change >= 0 ? "+" : ""}${a.change.toFixed(1)}x</strong></li>`).join("")
        : '<li><span class="muted">No adjustments: you sit at the industry multiple.</span></li>';
    }

    render() {
      const d = this.data, still = this.still;
      this.renderHero();
      new DonutChart(document.getElementById("chart-margin"), { value: d.ebitda_margin, benchmark: d.benchmark_margin }, { width: 220, height: 200, still }).render();
      new BarChart(document.getElementById("chart-streams"), (d.streams || []).map((s) => ({ label: s.label, value: s.amount })),
        { still, format: Format.money, emptyText: "Add revenue streams on the My Business page." }).render();
      new LineChart(document.getElementById("chart-trend"), d.trend, { still, width: 640, height: 220 }).render();
      new BarChart(document.getElementById("chart-multiples"), d.multiples,
        { format: (v) => Number(v).toFixed(1) + "x", highlightFirst: true, still }).render();
      this.renderAdjustments();
      this.table.render(d.benchmarks || []);
      this.tips.render(d.tips || []);
    }

    update(newData) {
      if (!newData) return;
      this.data = newData;
      this.still = true;
      this.render();
    }

    async toggleTip(code, btn) {
      const App = window.App;

      if (btn.disabled) return;

      btn.disabled = true;

      try {
        const res = await App.Api.post(
          "/api/tips/" + encodeURIComponent(code) + "/toggle",
          {}
        );

        if (res.data && res.data.ok) {
          App.Toast.show(res.data.message, "success");
          this.update(res.data.data);
        } else {
          App.Toast.show(
            (res.data && res.data.message) || "Could not update that fix.",
            "error"
          );
        }
      } catch (err) {
        App.Toast.show(
          "Network problem. Please try again.",
          "error"
        );
      } finally {
        btn.disabled = false;
      }
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    const node = document.getElementById("dashboard-data");
    if (!node) return;
    let data = null;
    try { data = JSON.parse(node.textContent); } catch (e) { data = null; }
    if (!data || !data.has_data && !data.business) return;
    window.dashboard = new DashboardView(data);
    window.dashboard.render();
  });
})();
