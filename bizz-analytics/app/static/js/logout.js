/* logout.js - US-30 Logout
 *
 * The logout buttons are normal <form method="post"> buttons, so they work even without
 * JavaScript. This file only adds polish:
 *   1. prevents double clicks and shows "Logging out..."
 *   2. logs out other open tabs of the same browser
 *   3. makes sure the Back button never shows a private page from the bfcache
 */
(function () {
  "use strict";
  const KEY = "bizz:logout";
  const loginUrl = "/login?msg=logged_out";

  document.querySelectorAll(".js-logout-form").forEach((form) => {
    form.addEventListener("submit", () => {
      const btn = form.querySelector("button[type=submit]");
      if (btn) {
        btn.disabled = true;
        const label = btn.querySelector("span") || btn;
        label.textContent = "Logging out\u2026";
      }
      try { localStorage.setItem(KEY, String(Date.now())); } catch {}
    });
  });

  // Another tab logged out -> this tab is no longer signed in either.
  window.addEventListener("storage", (e) => { if (e.key === KEY && e.newValue) window.location.replace(loginUrl); });

  // Page restored from the back/forward cache -> re-check with the server.
  window.addEventListener("pageshow", (e) => { if (e.persisted) window.location.reload(); });
})();
