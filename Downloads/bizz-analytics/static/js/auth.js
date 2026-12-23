/* auth.js - login page niceties */
(function () {
  "use strict";
  const toggle = document.getElementById("pw-toggle");
  const input = document.getElementById("password");
  if (toggle && input) {
    toggle.addEventListener("click", () => {
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      toggle.textContent = show ? "Hide" : "Show";
      toggle.setAttribute("aria-label", show ? "Hide password" : "Show password");
    });
  }
  // Tidy the URL so a refresh doesn't replay the "logged out" message.
  if (location.search.includes("msg=")) history.replaceState(null, "", location.pathname);
})();
