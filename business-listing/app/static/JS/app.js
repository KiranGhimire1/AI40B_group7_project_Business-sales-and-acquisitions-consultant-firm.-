
/* Bizznalatics core front-end (ES6 classes).
   Toast, Api, AjaxForm, PasswordToggle, StrengthMeter, CharCounter, ConfirmForms.
   Exposes window.App = { Toast, Api } for listings.js and dashboard.js. */
(function () {
  "use strict";

  class Toast {
    static container() {
      return document.getElementById("toasts");
    }

    static show(message, type = "info") {
      if (!message) return;

      const container = Toast.container();
      if (!container) return;

      const el = document.createElement("div");
      el.className = `toast toast--${type}`;
      el.setAttribute("role", type === "error" ? "alert" : "status");
      el.setAttribute("aria-live", type === "error" ? "assertive" : "polite");
      el.setAttribute("aria-atomic", "true");

      const text = document.createElement("span");
      text.className = "toast__message";
      text.textContent = message;

      const dismiss = document.createElement("button");
      dismiss.type = "button";
      dismiss.className = "toast__dismiss";
      dismiss.setAttribute("aria-label", "Dismiss notification");
      dismiss.textContent = "?";
      dismiss.addEventListener("click", () => Toast.remove(el));

      el.append(text, dismiss);
      container.appendChild(el);
      Toast.dismissLater(el);
    }

    static remove(el) {
      if (!el || el.dataset.removing === "true") return;

      el.dataset.removing = "true";
      el.classList.add("is-leaving");

      setTimeout(() => el.remove(), 320);
    }

    static dismissLater(el, delay = 4000) {
      let remaining = delay;
      let startedAt = Date.now();
      let timer = null;
      let paused = false;

      const pause = () => {
        if (paused || el.dataset.removing === "true") return;

        paused = true;
        clearTimeout(timer);
        remaining = Math.max(0, remaining - (Date.now() - startedAt));
      };

      const resume = () => {
        if (!paused || el.dataset.removing === "true") return;

        paused = false;
        startedAt = Date.now();

        timer = setTimeout(() => Toast.remove(el), remaining);
      };

      el.addEventListener("mouseenter", pause);
      el.addEventListener("mouseleave", resume);
      el.addEventListener("focusin", pause);

      el.addEventListener("focusout", (event) => {
        if (!el.contains(event.relatedTarget)) {
          resume();
        }
      });

      timer = setTimeout(() => Toast.remove(el), remaining);
    }
  }

  class Api {
    static csrf() {
      const meta = document.querySelector('meta[name="csrf-token"]');
      return meta ? meta.content : "";
    }

    static async request(url, options = {}) {
      const res = await fetch(url, {
        credentials: "same-origin",
        ...options,
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": Api.csrf(),
          "X-Requested-With": "fetch",
          ...(options.headers || {}),
        },
      });

      if (res.status === 401) {
        window.location.href =
          "/login?next=" + encodeURIComponent(location.pathname);

        return { status: 401, data: { ok: false } };
      }

      let data;

      try {
        data = await res.json();
      } catch (e) {
        data = null;
      }

      if (!data || typeof data !== "object" || Array.isArray(data)) {
        data = {
          ok: false,
          message: "Unexpected server response.",
        };
      }

      return { status: res.status, data };
    }

    static post(url, body = {}) {
      return Api.request(url, {
        method: "POST",
        body: JSON.stringify(body),
      });
    }

    static get(url) {
      return Api.request(url, { method: "GET" });
    }
  }

  class AjaxForm {
    constructor(form) {
      this.form = form;
      this.submit = form.querySelector('button[type="submit"]');
      this.startsDisabled = this.submit ? this.submit.disabled : false;
      this.initial = this.snapshot();

      if (this.startsDisabled) {
        form.addEventListener("input", () => {
          this.submit.disabled = this.snapshot() === this.initial;
        });
      }

      form.addEventListener("submit", (e) => this.handle(e));
    }

    snapshot() {
      return JSON.stringify(
        Object.fromEntries(new FormData(this.form))
      );
    }

    clearErrors() {
      this.form.querySelectorAll(".field").forEach((field) => {
        field.classList.remove("has-error");

        const controls = field.querySelectorAll(
          "input, select, textarea"
        );

        controls.forEach((input) => {
          input.setAttribute("aria-invalid", "false");
        });

        const message = field.querySelector(".field__error");

        if (message) {
          message.textContent = "";
        }
      });
    }

    showErrors(errors) {
      Object.entries(errors).forEach(([name, message]) => {
        const input = this.form.elements[name];

        if (!input || !input.closest) return;

        const field = input.closest(".field");

        if (!field) return;

        field.classList.add("has-error");
        input.setAttribute("aria-invalid", "true");

        const box = field.querySelector(".field__error");

        if (box) {
          const fieldId = input.id || input.name;
          box.id = `${fieldId}-error`;

          const describedBy = new Set(
            (input.getAttribute("aria-describedby") || "")
              .split(/\s+/)
              .filter(Boolean)
          );

          describedBy.add(box.id);

          input.setAttribute(
            "aria-describedby",
            [...describedBy].join(" ")
          );

          box.textContent = message;
        }
      });
    }

    async handle(e) {
      e.preventDefault();

      if (this.isSubmitting) return;

      if (
        this.form.dataset.confirm &&
        !window.confirm(this.form.dataset.confirm)
      ) {
        return;
      }

      this.isSubmitting = true;
      this.clearErrors();

      const original = this.submit ? this.submit.innerHTML : "";

      if (this.submit) {
        this.submit.disabled = true;
        this.submit.textContent = "Saving...";
      }

      const body = Object.fromEntries(new FormData(this.form));
      delete body.csrf_token;

      try {
        const { status, data } = await Api.post(this.form.action, body);

        if (status < 200 || status >= 300) {
          if (data.errors) {
            this.showErrors(data.errors);
          }

          Toast.show(
            data.message || "The server could not complete your request. Please try again.",
            "error"
          );
          return;
        }

        if (!data.ok) {
          this.showErrors(data.errors || {});

          Toast.show(
            data.message || "Please fix the highlighted fields.",
            "error"
          );
        } else {
          Toast.show(data.message, "success");

          if (data.user) {
            AjaxForm.updateHeader(data.user);
          }

          if (data.go) {
            setTimeout(() => window.location.assign(data.go), 600);
          } else if (data.reload) {
            setTimeout(() => window.location.reload(), 600);
          } else if (
            this.form.hasAttribute("data-reset-on-success")
          ) {
            this.form.reset();

            const bar = this.form.querySelector(
              ".meter--strength i"
            );

            if (bar) {
              bar.style.width = "0";
            }
          } else {
            this.initial = this.snapshot();
          }

          this.form.dispatchEvent(
            new CustomEvent("ajax:success", {
              detail: data,
            })
          );
        }
      } catch (err) {
        Toast.show(
          "Network problem. Please try again.",
          "error"
        );
      } finally {
        this.isSubmitting = false;

        if (this.submit) {
          this.submit.innerHTML = original;

          this.submit.disabled = this.startsDisabled
            ? this.snapshot() === this.initial
            : false;
        }
      }
    }

    static updateHeader(user) {
      document.querySelectorAll("[data-user-name]").forEach((el) => {
        el.textContent = user.full_name;
      });

      document.querySelectorAll("[data-user-initials]").forEach((el) => {
        el.textContent = user.initials;
      });
    }
  }

  class PasswordToggle {
    constructor(btn) {
      btn.addEventListener("click", () => {
        const input = document.getElementById(
          btn.dataset.togglePassword
        );

        if (!input) return;

        const show = input.type === "password";

        input.type = show ? "text" : "password";
        btn.textContent = show ? "Hide" : "Show";

        btn.setAttribute("aria-label", show ? "Hide password" : "Show password");
      });
    }
  }

  class StrengthMeter {
    static COLORS = [
      "#dc2626",
      "#dc2626",
      "#f59e0b",
      "#2563eb",
      "#16a34a",
    ];

    constructor(input) {
      this.bar = document.querySelector(
        `#${input.dataset.strength} i`
      );

      if (!this.bar) return;

      input.addEventListener("input", () => {
        this.update(input.value);
      });
    }

    update(value) {
      let score = 0;

      if (value.length >= 8) score++;
      if (/[A-Za-z]/.test(value) && /\d/.test(value)) score++;
      if (value.length >= 12) score++;
      if (/[^A-Za-z0-9]/.test(value)) score++;

      this.bar.style.width = (value ? score * 25 : 0) + "%";
      this.bar.style.background = StrengthMeter.COLORS[score];
    }
  }

  class CharCounter {
    constructor(counter) {
      const input = document.getElementById(
        counter.dataset.counterFor
      );

      if (!input) return;

      const max = input.getAttribute("maxlength") || 300;

      const update = () => {
        counter.textContent = `${input.value.length}/${max}`;
      };

      input.addEventListener("input", update);
      update();
    }
  }

  // ---------- boot ----------

  document.querySelectorAll(".toast").forEach((el) => {
    Toast.dismissLater(el);
  });

  document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
    new PasswordToggle(btn);
  });

  document.querySelectorAll("[data-strength]").forEach((input) => {
    new StrengthMeter(input);
  });

  document.querySelectorAll("[data-counter-for]").forEach((counter) => {
    new CharCounter(counter);
  });

  document.querySelectorAll("form[data-ajax-form]").forEach((form) => {
    new AjaxForm(form);
  });

  document
    .querySelectorAll("form[data-confirm]:not([data-ajax-form])")
    .forEach((form) => {
      form.addEventListener("submit", (e) => {
        if (!window.confirm(form.dataset.confirm)) {
          e.preventDefault();
        }
      });
    });

  // On phones the menu is one row: slide it so that the current page is in view.
  const here = document.querySelector(".side-link.is-active");

  if (here && here.parentElement) {
    here.parentElement.scrollLeft =
      here.offsetLeft - here.parentElement.offsetLeft - 60;
  }

  window.App = { Toast, Api, AjaxForm };
})();
