/* calendar.js - US-16 Calendar. Plain JavaScript, uses window.Bizz (toast + api) from main.js. */
(function () {
  "use strict";

  const MONTHS = ["January", "February", "March", "April", "May", "June", "July",
                  "August", "September", "October", "November", "December"];
  const WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
  const HOUR_PX = 48;                                   // must match .cal-hours rows in calendar.css

  const $ = (sel, root = document) => root.querySelector(sel);
  const pad = (n) => String(n).padStart(2, "0");
  const ymd = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const startOfDay = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate());
  const addDays = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
  const fmtTime = (d) => `${pad(d.getHours())}:${pad(d.getMinutes())}`;
  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;     // textContent: user text is never run as HTML
    return node;
  }

  const grid = $("#cal-grid");
  const state = { view: "month", cursor: startOfDay(new Date()) };

  // ------------------------------------------------------------ dates
  function monthDays(cursor) {
    const first = new Date(cursor.getFullYear(), cursor.getMonth(), 1);
    const start = addDays(first, -first.getDay());       // the Sunday on or before the 1st
    return Array.from({ length: 42 }, (_, i) => addDays(start, i));
  }
  function titleText() {
    const c = state.cursor;
    return `${MONTHS[c.getMonth()]} ${c.getFullYear()}`;
  }

  // ------------------------------------------------------------ month view
  function renderMonth() {
    grid.replaceChildren();
    const heads = el("div", "cal-weekdays");
    WEEKDAYS.forEach((d) => heads.append(el("div", "", d.slice(0, 3))));
    const month = el("div", "cal-month");
    const today = ymd(new Date());
    monthDays(state.cursor).forEach((day) => {
      const cell = el("div", "cal-cell");
      cell.dataset.date = ymd(day);
      if (day.getMonth() !== state.cursor.getMonth()) cell.classList.add("cal-cell--muted");
      cell.append(el("span", "cal-num", String(day.getDate())));
      month.append(cell);
    });
    grid.append(heads, month);
  }

  // ------------------------------------------------------------ drawing
  function render() {
    renderMonth();
  }

  function refresh() {
    render();
  }
    // ------------------------------------------------------------ navigation
  function shift(dir) {
    const c = state.cursor;
    { state.cursor = new Date(c.getFullYear(), c.getMonth() + dir, 1); }
    refresh();
  }

  $("#cal-prev").addEventListener("click", () => shift(-1));
  $("#cal-next").addEventListener("click", () => shift(1));
  $("#cal-today").addEventListener("click", () => { state.cursor = startOfDay(new Date()); refresh(); });

  refresh();
})();