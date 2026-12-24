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
  state.meetings = [];
  let loadTicket = 0;
  const wanted = new URLSearchParams(location.search).get("view");
  if (["month", "week", "day"].includes(wanted)) state.view = wanted;

  // ------------------------------------------------------------ dates
  function monthDays(cursor) {
    const first = new Date(cursor.getFullYear(), cursor.getMonth(), 1);
    const start = addDays(first, -first.getDay());       // the Sunday on or before the 1st
    return Array.from({ length: 42 }, (_, i) => addDays(start, i));
  }
  function weekDays(cursor) {
    return Array.from({ length: 7 }, (_, i) => addDays(cursor, i - cursor.getDay()));
  }

  function titleText() {
    const c = state.cursor;
    if (state.view === "week") {
      const d = weekDays(c);
      const a = `${MONTHS[d[0].getMonth()].slice(0, 3)} ${d[0].getDate()}`;
      const b = d[0].getMonth() === d[6].getMonth() ? `${d[6].getDate()}` : `${MONTHS[d[6].getMonth()].slice(0, 3)} ${d[6].getDate()}`;
      return `${a} \u2013 ${b}, ${d[6].getFullYear()}`;
    }
    if (state.view === "day") {
      return `${WEEKDAYS[c.getDay()]}, ${MONTHS[c.getMonth()]} ${c.getDate()}, ${c.getFullYear()}`;
    }
    return `${MONTHS[c.getMonth()]} ${c.getFullYear()}`;
  }

  // ------------------------------------------------------------ meetings in a day
  const prep = (m) => Object.assign({}, m, { _s: new Date(m.start_at), _e: new Date(m.end_at) });

  function meetingsOn(day) {
    const from = startOfDay(day), to = addDays(day, 1);
    return state.meetings.filter((m) => m._s < to && m._e > from).sort((a, b) => a._s - b._s);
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
      if (ymd(day) === today) cell.classList.add("cal-cell--today");
      cell.append(el("span", "cal-num", String(day.getDate())));
      const list = meetingsOn(day);
      list.slice(0, 3).forEach((m) => cell.append(chip(m)));
      if (list.length > 3) cell.append(el("span", "cal-more", `+${list.length - 3} more`));
      cell.setAttribute("role", "group");
      cell.setAttribute("aria-label", `${WEEKDAYS[day.getDay()]} ${MONTHS[day.getMonth()]} ${day.getDate()}, ${list.length} meetings`);
      month.append(cell);
    });
    grid.append(heads, month);
  }

  function chip(m) {
    const b = el("button", "cal-chip", `${fmtTime(m._s)} ${m.title}`);
    b.type = "button";
    b.dataset.id = m.id;
    b.classList.add(`cal-chip--${m.status}`);
    b.title = `${m.status}: ${m.title}`;
    return b;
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
      meetingsOn(d).forEach((m) => col.append(block(m, d)));
      wrap.append(col);
    });
    grid.append(wrap);
  }

  function block(m, day) {
    const dayStart = startOfDay(day), dayEnd = addDays(day, 1);
    const s = m._s < dayStart ? dayStart : m._s;          // clip meetings that cross midnight
    const e = m._e > dayEnd ? dayEnd : m._e;
    const b = el("button", "cal-block");
    b.type = "button";
    b.dataset.id = m.id;
    b.style.top = `${((s - dayStart) / 3600000) * HOUR_PX}px`;
    b.style.height = `${Math.max(((e - s) / 3600000) * HOUR_PX, 22)}px`;
    b.append(el("strong", "", m.title), el("small", "", `${fmtTime(m._s)} \u2013 ${fmtTime(m._e)}`));
    b.classList.add(`cal-block--${m.status}`);
    b.title = `${m.status}: ${m.title}`;
    return b;
  }

  // ------------------------------------------------------------ drawing
  function render() {
    $("#cal-title").textContent = titleText();
    document.querySelectorAll("[data-view]").forEach((b) => {
      b.classList.toggle("is-active", b.dataset.view === state.view);
      b.setAttribute("aria-pressed", String(b.dataset.view === state.view));
    });
    if (state.view === "week") renderTimeGrid(weekDays(state.cursor));
    else if (state.view === "day") renderTimeGrid([state.cursor]);
    else renderMonth();
  }

  function refresh() {
    render();
    loadMeetings();
  }

  // ------------------------------------------------------------ loading meetings from the API
  function visibleRange() {
    const c = state.cursor;
    if (state.view === "week") { const d = weekDays(c); return [d[0], addDays(d[6], 1)]; }
    if (state.view === "day") return [startOfDay(c), addDays(c, 1)];
    const d = monthDays(c);
    return [d[0], addDays(d[41], 1)];
  }

  function meetingsUrl() {
    const [from, to] = visibleRange();
    return `/api/meetings?start=${encodeURIComponent(from.toISOString())}&end=${encodeURIComponent(to.toISOString())}`;
  }

  function setStatus(text, isError) {
    const box = $("#cal-status");
    box.hidden = !text;
    box.classList.toggle("is-error", Boolean(isError));
    box.textContent = text || "";
    if (isError) {
      const retry = el("button", "btn btn--sm btn--ghost", "Try again");
      retry.type = "button";
      retry.addEventListener("click", loadMeetings);
      box.append(retry);
    }
  }

  function setBusy(button, busy) { button.disabled = busy; }

  async function loadMeetings() {
    const ticket = ++loadTicket;
    setStatus("Loading your meetings\u2026");
    grid.classList.add("is-loading");
    const res = await Bizz.api(meetingsUrl());
    if (ticket !== loadTicket) return;
    grid.classList.remove("is-loading");
    if (!res.ok) { setStatus(res.data.error || "Could not load your meetings.", true); return; }
    setStatus("");
    state.meetings = res.data.meetings.map(prep);
    render();
  }

  // ------------------------------------------------------------ navigation
  function shift(dir) {
    const c = state.cursor;
    if (state.view === "week") { state.cursor = addDays(c, 7 * dir); }
    else
    if (state.view === "day") { state.cursor = addDays(c, dir); }
    else
    { state.cursor = new Date(c.getFullYear(), c.getMonth() + dir, 1); }
    refresh();
  }

  $("#cal-prev").addEventListener("click", () => shift(-1));
  $("#cal-next").addEventListener("click", () => shift(1));
  $("#cal-today").addEventListener("click", () => { state.cursor = startOfDay(new Date()); refresh(); });

  document.querySelectorAll("[data-view]").forEach((b) => b.addEventListener("click", () => {
    state.view = b.dataset.view;
    refresh();
  }));

  // ------------------------------------------------------------ dialogs
  const modal = $("#cal-modal");
  let lastFocus = null;
  function openModal(box) {
    lastFocus = document.activeElement;
    box.hidden = false;
    $(".cal-modal__card", box).setAttribute("aria-modal", "true");
    const first = box.querySelector("input:not([type=hidden]), select, textarea, button:not([data-close])");
    if (first) first.focus();
  }
  function closeModal(box) {
    box.hidden = true;
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") document.querySelectorAll(".cal-modal:not([hidden])").forEach(closeModal);
  });
  document.querySelectorAll(".cal-modal").forEach((box) => {
    box.addEventListener("click", (e) => {
      if (e.target === box || e.target.closest("[data-close]")) closeModal(box);
    });
  });

  // ------------------------------------------------------------ schedule form
  const form = $("#cal-form");
  const formError = $("#cal-error");

  function setError(box, message) {
    box.textContent = message || "";
    box.hidden = !message;
    return false;
  }

  function localDate(dateStr, timeStr) {
    const [y, m, d] = dateStr.split("-").map(Number);
    const [h, mi] = timeStr.split(":").map(Number);
    return new Date(y, m - 1, d, h, mi);
  }

  /** Same rules as the server, so people get an instant message. Returns "" when fine. */
  function checkTimes(dateStr, startStr, endStr) {
    if (!dateStr || !startStr || !endStr) return "Choose a date, a start time and an end time.";
    const start = localDate(dateStr, startStr), end = localDate(dateStr, endStr);
    if (end <= start) return "The meeting must end after it starts.";
    if (start < new Date()) return "Meetings cannot be scheduled in the past.";
    return "";
  }

  function openSchedule(dateStr) {
    form.reset();
    setError(formError, "");
    $("#f-date").value = dateStr || ymd(new Date());
    $("#f-start").value = "09:00";
    $("#f-end").value = "10:00";
    openModal(modal);
  }
  $("#cal-new").addEventListener("click", () => openSchedule());

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = new FormData(form);
    const title = String(f.get("title")).trim();
    if (!title) return setError(formError, "Please enter a title.");
    const problem = checkTimes(f.get("date"), f.get("start"), f.get("end"));
    if (problem) return setError(formError, problem);
    setError(formError, "");
    const start = localDate(f.get("date"), f.get("start"));
    const body = {
      title,
      description: f.get("description"),
      attendee_email: f.get("attendee_email"),
      start_at: start.toISOString(),
      end_at: localDate(f.get("date"), f.get("end")).toISOString(),
    };
    body.reminder_minutes = Number(f.get("reminder_minutes"));
    setBusy($("#cal-save"), true);
    const res = await Bizz.api("/api/meetings", { method: "POST", json: body });
    setBusy($("#cal-save"), false);
    if (!res.ok) return setError(formError, res.data.error || "Could not schedule the meeting.");
    closeModal(modal);
    Bizz.toast("Meeting scheduled.");
    state.cursor = startOfDay(start);
    refresh();
  });

  grid.addEventListener("click", (e) => {
    const item = e.target.closest("[data-id]");
    if (item) { openDetails(Number(item.dataset.id)); return; }
    const cell = e.target.closest("[data-date]");
    if (cell) openSchedule(cell.dataset.date);
  });

  // ------------------------------------------------------------ meeting details
  const details = $("#cal-details");
  let current = null;

  function whenText(m) {
    const day = (d) => d.toLocaleDateString(undefined, { weekday: "short", year: "numeric", month: "short", day: "numeric" });
    if (ymd(m._s) === ymd(m._e)) return `${day(m._s)}, ${fmtTime(m._s)} \u2013 ${fmtTime(m._e)}`;
    return `${day(m._s)} ${fmtTime(m._s)} \u2013 ${day(m._e)} ${fmtTime(m._e)}`;
  }

  function reminderText(minutes) {
    if (!minutes) return "None";
    if (minutes === 1440) return "1 day before";
    if (minutes === 60) return "1 hour before";
    return `${minutes} minutes before`;
  }

  const editable = (m) => Boolean(m && m.can_edit && m.status !== "cancelled");

  function setMode(mode) {
    $("#cal-d-actions").hidden = mode !== "view" || !editable(current);
    $("#cal-resched").hidden = mode !== "resched";
    $("#cal-confirm").hidden = mode !== "confirm";
  }

  function openDetails(id) {
    current = state.meetings.find((m) => m.id === id);
    if (!current) return;
    $("#cal-d-title").textContent = current.title;
    $("#cal-d-when").textContent = whenText(current);
    $("#cal-d-attendee").textContent = current.attendee_email || "None";
    $("#cal-d-notes").textContent = current.description || "None";
    const badge = $("#cal-d-status");
    badge.textContent = current.status;
    badge.className = `cal-badge cal-badge--${current.status}`;
    $("#cal-d-reminder").textContent = reminderText(current.reminder_minutes);
    setMode("view");
    openModal(details);
  }

  // ------------------------------------------------------------ reschedule
  const reschedForm = $("#cal-resched");
  const reschedError = $("#cal-r-error");

  $("#cal-d-resched").addEventListener("click", () => {
    setError(reschedError, "");
    $("#r-date").value = ymd(current._s);
    $("#r-start").value = fmtTime(current._s);
    $("#r-end").value = fmtTime(current._e);
    setMode("resched");
  });
  $("#r-back").addEventListener("click", () => setMode("view"));

  reschedForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const date = $("#r-date").value, a = $("#r-start").value, b = $("#r-end").value;
    const problem = checkTimes(date, a, b);
    if (problem) return setError(reschedError, problem);
    const start = localDate(date, a);
    const submit = $("button[type=submit]", reschedForm);
    setBusy(submit, true);
    const res = await Bizz.api(`/api/meetings/${current.id}`, {
      method: "PATCH",
      json: { start_at: start.toISOString(), end_at: localDate(date, b).toISOString() },
    });
    setBusy(submit, false);
    if (!res.ok) return setError(reschedError, res.data.error || "Could not reschedule the meeting.");
    closeModal(details);
    Bizz.toast("Meeting rescheduled.");
    state.cursor = startOfDay(start);
    refresh();
  });

  // ------------------------------------------------------------ cancel (with confirmation)
  $("#cal-d-cancel").addEventListener("click", () => setMode("confirm"));
  $("#c-keep").addEventListener("click", () => setMode("view"));
  $("#c-yes").addEventListener("click", async () => {
    setBusy($("#c-yes"), true);
    const res = await Bizz.api(`/api/meetings/${current.id}/cancel`, { method: "POST" });
    setBusy($("#c-yes"), false);
    if (!res.ok) { Bizz.toast(res.data.error || "Could not cancel the meeting.", "error"); return; }
    closeModal(details);
    Bizz.toast("Meeting cancelled.");
    refresh();
  });

  // ------------------------------------------------------------ reminders
  const reminderBox = $("#cal-reminders");
  const announced = new Set();

  async function checkReminders() {
    const res = await Bizz.api("/api/meetings/reminders");
    if (!res.ok) return;
    reminderBox.replaceChildren();
    res.data.reminders.forEach((r) => {
      const row = el("div", "cal-reminder");
      row.append(el("span", "", `${r.title} starts in ${r.minutes_left} min (${fmtTime(new Date(r.start_at))}).`));
      const dismiss = el("button", "btn btn--sm btn--ghost", "Dismiss");
      dismiss.type = "button";
      dismiss.addEventListener("click", async () => {
        const out = await Bizz.api(`/api/meetings/${r.id}/reminder/ack`, { method: "POST" });
        if (out.ok) { row.remove(); reminderBox.hidden = !reminderBox.children.length; }
      });
      row.append(dismiss);
      reminderBox.append(row);
      if (!announced.has(r.id)) {
        announced.add(r.id);
        Bizz.toast(`Reminder: ${r.title} starts soon.`, "info");
      }
    });
    reminderBox.hidden = !reminderBox.children.length;
  }
  checkReminders();
  setInterval(checkReminders, 60000);

  refresh();
})();