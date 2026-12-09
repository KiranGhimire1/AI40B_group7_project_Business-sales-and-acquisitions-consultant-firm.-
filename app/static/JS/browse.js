/* browse.js: live search. The results block is replaced without reloading the page. */
(function () {
  "use strict";
  var form = document.getElementById("filter-form");
  var results = document.getElementById("results");
  if (!form || !results) return;

  var timer = null;
  var controller = null;

  function buildQuery(page) {
    var params = new URLSearchParams();
    new FormData(form).forEach(function (value, key) {
      var text = String(value).trim();
      if (text !== "" && !(key === "sort" && text === "newest")) params.set(key, text);
    });
    if (page > 1) params.set("page", page);
    return params.toString();
  }

  async function load(query) {
    if (controller) controller.abort();
    controller = new AbortController();
    results.classList.add("is-loading");
    results.setAttribute("aria-busy", "true");
    try {
      var response = await fetch(results.dataset.src + (query ? "?" + query : ""), { signal: controller.signal });
      if (response.status === 401) { window.location.href = form.dataset.login; return; }
      results.innerHTML = await response.text();
      history.replaceState(null, "", window.location.pathname + (query ? "?" + query : ""));
    } catch (error) {
      if (error.name === "AbortError") return;
      results.innerHTML = '<div class="state state--error" role="alert"><strong>The list could not be updated.</strong><p>Check your connection and try again.</p></div>';
    } finally {
      results.classList.remove("is-loading");
      results.removeAttribute("aria-busy");
    }
  }

  function clearAll() {
    form.querySelectorAll("input").forEach(function (input) { input.value = ""; });
    form.querySelectorAll("select").forEach(function (select) { select.selectedIndex = 0; });
    load("");
  }

  form.addEventListener("submit", function (event) { event.preventDefault(); load(buildQuery(1)); });

  form.addEventListener("input", function (event) {
    clearTimeout(timer);
    var delay = event.target.tagName === "SELECT" ? 0 : 350;   // wait while the person is still typing
    timer = setTimeout(function () { load(buildQuery(1)); }, delay);
  });

  results.addEventListener("click", function (event) {
    var pageLink = event.target.closest("a[data-page]");
    if (pageLink) {
      event.preventDefault();
      load(buildQuery(Number(pageLink.dataset.page)));
      window.scrollTo({ top: 0, behavior: "smooth" });
      return;
    }
    if (event.target.closest("[data-clear]")) { event.preventDefault(); clearAll(); }
  });
})();
