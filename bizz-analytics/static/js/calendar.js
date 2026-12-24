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
    const wanted = new URLSearchParams(location.search).get("view");
    if (["month", "week", "day"].includes(wanted)) state.view = wanted;

  // ------------------------------------------------------------ dates
  function monthDays(cursor) {
    const first = new Date(cursor.getFullYear(), cursor.getMonth(), 1);
    const start = addDays(first, -first.getDay());       // the Sunday on or before the 1st
    return Array.from({ length: 42 }, (_, i) => addDays(start, i));
      function weekDays(cursor) {
    return Array.from({ length: 7 }, (_, i) => addDays(cursor, i - cursor.getDay()));
  }
  }
  function titleText() {
    const c = state.cursor;
    return `${MONTHS[c.getMonth()]} ${c.getFullYear()}`;
        if (state.view === "week") {
      const d = weekDays(c);
      const a = `${MONTHS[d[0].getMonth()].slice(0, 3)} ${d[0].getDate()}`;
      const b = d[0].getMonth() === d[6].getMonth() ? `${d[6].getDate()}` : `${MONTHS[d[6].getMonth()].slice(0, 3)} ${d[6].getDate()}`;
          if (state.view === "day") {
      return `${WEEKDAYS[c.getDay()]}, ${MONTHS[c.getMonth()]} ${c.getDate()}, ${c.getFullYear()}`;
    }
      return `${a} \u2013 ${b}, ${d[6].getFullYear()}`;
    }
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
  // ------------------------------------------------------------ week and day views (time grid)
  function renderTimeGrid(days) {
    grid.replaceChildren();
    const today = ymd(new Date());
    const wrap = el("div", "cal-time");
    wrap.style.setProperty("--cols", days.length);
    wrap.append(el("div"));
    days.forEach((d) => {
      const head = el("div", "cal-time__head", `${WEEKDAYS[d.getDay()].slice(0, 3)} ${d.getDate()}`);
      if (ymd(d) === today) head.classList.add("is-today");
      wrap.append(head);
    });
    const hours = el("div", "cal-hours");
    for (let h = 0; h < 24; h++) hours.append(el("span", "", `${pad(h)}:00`));
    wrap.append(hours);
    days.forEach((d) => {
      const col = el("div", "cal-col");
      col.dataset.date = ymd(d);
      wrap.append(col);
    });
    grid.append(wrap);
  }
  // ------------------------------------------------------------ drawing
  function render() {
            if (state.view === "week") renderTimeGrid(weekDays(state.cursor));
    else if (state.view === "day") renderTimeGrid([state.cursor]);
    else renderMonth();
  }

  function refresh() {
    render();
  }
    // ------------------------------------------------------------ navigation
  function shift(dir) {
    const c = state.cursor;
        if (state.view === "week") { state.cursor = addDays(c, 7 * dir); }
    else
    { state.cursor = new Date(c.getFullYear(), c.getMonth() + dir, 1); }
    { state.cursor = new Date(c.getFullYear(), c.getMonth() + dir, 1); }
    refresh();
        if (state.view === "week") { state.cursor = addDays(c, 7 * dir); }
    else
    if (state.view === "day") { state.cursor = addDays(c, dir); }
    else
    { state.cursor = new Date(c.getFullYear(), c.getMonth() + dir, 1); }
  }

  $("#cal-prev").addEventListener("click", () => shift(-1));
  $("#cal-next").addEventListener("click", () => shift(1));
  $("#cal-today").addEventListener("click", () => { state.cursor = startOfDay(new Date()); refresh(); });

  refresh();
})();