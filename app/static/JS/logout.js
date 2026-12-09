/* logout.js: small extras for Logout. The buttons are normal POST forms, so Logout works without JavaScript.
 * This adds: no double clicks, other open tabs log out too, and the Back button never shows a private page. */
(function () {
  "use strict";
  var KEY = "bizz:logout";            // other tabs listen to this key
  var PENDING = "bizz:logout-pending"; // remembered by this tab while the logout request is running
  var forms = document.querySelectorAll(".js-logout-form");
  var loginUrl = forms.length ? forms[0].dataset.loginUrl : "/login";

  // This page was loaded right after a logout finished (the server has already ended the session):
  // only now tell the other tabs, so they never reach the login page too early.
  try {
    if (sessionStorage.getItem(PENDING)) {
      sessionStorage.removeItem(PENDING);
      localStorage.setItem(KEY, String(Date.now()));
    }
  } catch (e) { /* storage blocked */ }

  forms.forEach(function (form) {
    form.addEventListener("submit", function () {
      var button = form.querySelector("button[type=submit]");
      if (button) {
        button.disabled = true;
        var label = button.querySelector("span");
        if (label) label.textContent = "Logging out\u2026";
      }
      try { sessionStorage.setItem(PENDING, "1"); } catch (e) { /* storage blocked */ }
    });
  });

  // Another tab logged out: this tab is no longer signed in either.
  window.addEventListener("storage", function (event) {
    if (forms.length && event.key === KEY && event.newValue) window.location.replace(loginUrl);
  });

  // Page restored from the back/forward cache: ask the server again.
  window.addEventListener("pageshow", function (event) {
    if (event.persisted) window.location.reload();
  });
})();
