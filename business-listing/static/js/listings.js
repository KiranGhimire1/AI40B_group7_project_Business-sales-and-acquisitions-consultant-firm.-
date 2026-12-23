/* Listings page: watchlist hearts and live search (ES6 classes). Needs window.App from app.js. */
(function () {
  "use strict";
  const App = window.App;

  class WatchButton {
    static init() {
      document.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-watch]");
        if (btn) WatchButton.toggle(btn);
      });
    }

    static async toggle(btn) {
      const id = btn.dataset.watch;
      btn.disabled = true;
      try {
        const res = await App.Api.post("/api/listings/" + id + "/watch", {});
        if (!res || !res.data) return;
        const data = res.data;
        if (data.ok) {
          document.querySelectorAll('[data-watch="' + id + '"]').forEach((b) => {
            b.classList.toggle("is-on", data.saved);
            b.setAttribute("aria-pressed", data.saved ? "true" : "false");
          });
        }
        App.Toast.show(data.message || "Done.", data.ok ? "success" : "error");
      } catch (err) {
        App.Toast.show("Network problem. Please try again.", "error");
      } finally {
        btn.disabled = false;
      }
    }
  }

  class ListingSearch {
    constructor(form) {
      this.form = form;
      this.results = document.getElementById("listing-results");
      this.count = document.getElementById("result-count");
      this.pager = document.getElementById("pagination");
      this.pageInput = form.querySelector('input[name="page"]');
      this.timer = null;
      this.requestId = 0;
      this.controller = null;
      this.bind();
    }

    bind() {
      const later = () => {
        this.pageInput.value = 1;
        clearTimeout(this.timer);
        this.timer = setTimeout(() => this.load(), 300);
      };
      this.form.addEventListener("input", later);
      this.form.addEventListener("change", later);
      this.form.addEventListener("submit", (e) => {
        e.preventDefault();
        this.load();
      });
      this.pager.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-page]");
        if (!btn) return;
        this.pageInput.value = btn.dataset.page;
        this.load();
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
    }

    params() {
      const params = new URLSearchParams();
      new FormData(this.form).forEach((value, key) => {
        if (String(value).trim() !== "") params.append(key, value);
      });
      return params;
    }

    async load() {
      const params = this.params();
      const requestId = ++this.requestId;

      if (this.controller) {
        this.controller.abort();
      }

      const controller = new AbortController();
      this.controller = controller;
      this.results.classList.add("is-loading");

      try {
        const res = await fetch("/api/listings?" + params.toString(), {
          headers: { "X-Requested-With": "fetch" },
          signal: controller.signal,
        });

        const data = await res.json();

        if (requestId !== this.requestId) return;
        if (!res.ok || !data.ok) throw new Error("search failed");

        this.results.innerHTML = data.html;
        this.count.textContent = data.total + " business" + (data.total === 1 ? "" : "es") + " found";
        this.renderPager(data.page, data.pages);
        history.replaceState(null, "", "/listings?" + params.toString());
      } catch (err) {
        if (err.name !== "AbortError" && requestId === this.requestId) {
          App.Toast.show("Could not load listings. Please try again.", "error");
        }
      } finally {
        if (requestId === this.requestId) {
          this.results.classList.remove("is-loading");
          this.controller = null;
        }
      }
    }

    renderPager(page, pages) {
      this.pager.innerHTML = "";
      if (pages <= 1) return;
      for (let p = 1; p <= pages; p++) {
        const b = document.createElement("button");
        b.type = "button";
        b.dataset.page = p;
        b.textContent = p;
        if (p === page) b.className = "is-active";
        this.pager.appendChild(b);
      }
    }
  }

  WatchButton.init();
  const form = document.getElementById("listing-filters");
  if (form) new ListingSearch(form);
})();
