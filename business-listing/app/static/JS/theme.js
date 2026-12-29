/* Changes between dark and light at once. The server remembers the choice. */
(function () {
  "use strict";
  const form = document.querySelector("[data-theme-form]");
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const choice = new FormData(form);
    document.documentElement.dataset.theme = choice.get("theme");
    form.elements.theme.value = choice.get("theme") === "light" ? "dark" : "light";
    fetch(form.action, { method: "POST", body: choice, redirect: "manual" });
  });
})();
