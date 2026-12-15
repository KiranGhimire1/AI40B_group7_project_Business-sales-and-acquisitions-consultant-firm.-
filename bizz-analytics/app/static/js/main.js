/* main.js - shared helpers: toasts, API wrapper, sidebar. Loaded on every logged-in page. */
(function () {
  "use strict";

  const csrf = () => document.querySelector('meta[name="csrf-token"]')?.content || "";

  /* ---------- toasts ---------- */
  function toast(message, type = "success", ms = 5000) {
    const host = document.getElementById("toasts");
    if (!host) return;
    const el = document.createElement("div");
    el.className = "toast" + (type === "error" ? " toast--error" : type === "info" ? " toast--info" : "");
    el.setAttribute("role", type === "error" ? "alert" : "status");
    const text = document.createElement("span");
    text.textContent = message;                      // textContent: never inject HTML
    const close = document.createElement("button");
    close.className = "toast__close"; close.type = "button"; close.setAttribute("aria-label", "Dismiss");
    close.textContent = "\u00d7";
    close.addEventListener("click", () => el.remove());
    el.append(text, close);
    host.append(el);
    setTimeout(() => el.remove(), ms);
  }

  /* ---------- fetch wrapper (adds CSRF header, handles expired sessions) ---------- */
  async function api(url, { method = "GET", json, form } = {}) {
    const headers = { "X-CSRF-Token": csrf(), Accept: "application/json" };
    const opts = { method, headers, credentials: "same-origin" };
    if (json !== undefined) { headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(json); }
    if (form) opts.body = form;                      // browser sets multipart boundary itself
    let res;
    try { res = await fetch(url, opts); }
    catch { return { ok: false, status: 0, data: { error: "Network problem. Check your connection and try again." } }; }
    const data = await res.json().catch(() => ({}));
    if (res.status === 401) { window.location.href = "/login?msg=login_required"; }
    return { ok: res.ok, status: res.status, data };
  }

  window.Bizz = { toast, api };

  /* ---------- flash messages from Flask ---------- */
  document.querySelectorAll("[data-flash]").forEach((n) => toast(n.textContent.trim(), n.dataset.flash));

  /* ---------- sidebar: collapse on desktop, slide-in on mobile ---------- */
  const shell = document.getElementById("shell");
  const scrim = document.getElementById("scrim");
  const mobile = () => window.matchMedia("(max-width: 900px)").matches;

  function openSidebar() {
    if (mobile()) { shell.classList.add("is-open"); scrim.hidden = false; }
    else { shell.classList.remove("is-collapsed"); try { localStorage.setItem("bizz:sidebar", "open"); } catch {} }
  }
  function closeSidebar() {
    if (mobile()) { shell.classList.remove("is-open"); scrim.hidden = true; }
    else { shell.classList.add("is-collapsed"); try { localStorage.setItem("bizz:sidebar", "closed"); } catch {} }
  }

  document.getElementById("sidebar-open")?.addEventListener("click", openSidebar);
  document.getElementById("sidebar-close")?.addEventListener("click", closeSidebar);
  scrim?.addEventListener("click", closeSidebar);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && shell.classList.contains("is-open")) closeSidebar(); });

  try { if (!mobile() && localStorage.getItem("bizz:sidebar") === "closed") shell.classList.add("is-collapsed"); } catch {}
  window.addEventListener("resize", () => { if (!mobile()) { shell.classList.remove("is-open"); scrim.hidden = true; } });
})();
