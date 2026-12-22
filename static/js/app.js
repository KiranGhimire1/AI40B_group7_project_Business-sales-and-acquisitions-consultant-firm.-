/* Bizz Analytics front-end: toasts, show/hide password, strength meter,
   live profile saving (fetch), bio counter and sign-out confirmation. */
(function () {
  "use strict";

  const csrf = () => document.querySelector('meta[name="csrf-token"]').content;

  // ---------- toasts ----------
  function toast(message, type) {
    const box = document.getElementById("toasts");
    const el = document.createElement("div");
    el.className = "toast toast--" + (type || "info");
    el.textContent = message;
    box.appendChild(el);
    dismissLater(el);
  }
  function dismissLater(el) {
    setTimeout(() => {
      el.classList.add("is-leaving");
      setTimeout(() => el.remove(), 320);
    }, 4000);
  }
  document.querySelectorAll(".toast").forEach(dismissLater);

  // ---------- show / hide password ----------
  document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const input = document.getElementById(btn.dataset.togglePassword);
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      btn.textContent = show ? "Hide" : "Show";
    });
  });

  // ---------- password strength meter ----------
  document.querySelectorAll("[data-strength]").forEach((input) => {
    const bar = document.querySelector("#" + input.dataset.strength + " i");
    input.addEventListener("input", () => {
      const v = input.value;
      let score = 0;
      if (v.length >= 8) score++;
      if (/[A-Za-z]/.test(v) && /\d/.test(v)) score++;
      if (v.length >= 12) score++;
      if (/[^A-Za-z0-9]/.test(v)) score++;
      bar.style.width = (v ? score * 25 : 0) + "%";
      bar.style.background = ["#dc2626", "#dc2626", "#f59e0b", "#2563eb", "#16a34a"][score];
    });
  });

  // ---------- bio character counter ----------
  const bio = document.getElementById("bio");
  const counter = document.querySelector('[data-counter-for="bio"]');
  if (bio && counter) {
    const update = () => (counter.textContent = bio.value.length + "/300");
    bio.addEventListener("input", update);
    update();
  }

  // ---------- sign-out confirmation ----------
  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (e) => {
      if (!window.confirm(form.dataset.confirm)) e.preventDefault();
    });
  });

  // ---------- copy share link ----------
  document.querySelectorAll("[data-copy]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const input = document.getElementById(btn.dataset.copy);
      try {
        await navigator.clipboard.writeText(input.value);
        toast("Link copied.", "success");
      } catch (err) {
        input.select(); // clipboard blocked: leave it selected for Ctrl+C
        toast("Press Ctrl+C to copy the link.", "info");
      }
    });
  });

  // ---------- AJAX forms (profile + password) ----------
  document.querySelectorAll("form[data-ajax-form]").forEach((form) => {
    const submit = form.querySelector('button[type="submit"]');
    const startsDisabled = submit.disabled;
    const snapshot = () => JSON.stringify(Object.fromEntries(new FormData(form)));
    let initial = snapshot();

    if (startsDisabled) {
      // Save button only lights up once something has changed.
      form.addEventListener("input", () => (submit.disabled = snapshot() === initial));
    }

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      clearErrors(form);
      submit.disabled = true;
      const original = submit.textContent;
      submit.textContent = "Saving...";

      try {
        const res = await fetch(form.action, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRF-Token": csrf(),
            "X-Requested-With": "fetch",
          },
          body: JSON.stringify(Object.fromEntries(new FormData(form))),
        });
        const data = await res.json();

        if (res.status === 401) {
          window.location.href = "/login";
          return;
        }
        if (!data.ok) {
          showErrors(form, data.errors || {});
          toast(data.message || "Please fix the highlighted fields.", "error");
          submit.disabled = startsDisabled ? snapshot() === initial : false;
        } else {
          toast(data.message, "success");
          if (data.user) updateHeader(data.user);
          if (form.hasAttribute("data-reset-on-success")) {
            form.reset();
            const bar = form.querySelector(".meter--strength i");
            if (bar) bar.style.width = "0";
            submit.disabled = false;
          } else {
            initial = snapshot();
            submit.disabled = startsDisabled;
          }
        }
      } catch (err) {
        toast("Network problem. Please try again.", "error");
        submit.disabled = false;
      } finally {
        submit.textContent = original;
      }
    });
  });

  function clearErrors(form) {
    form.querySelectorAll(".field").forEach((f) => {
      f.classList.remove("has-error");
      const msg = f.querySelector(".field__error");
      if (msg) msg.textContent = "";
    });
  }
  function showErrors(form, errors) {
    Object.entries(errors).forEach(([name, message]) => {
      const input = form.elements[name];
      if (!input) return;
      const field = input.closest(".field");
      field.classList.add("has-error");
      field.querySelector(".field__error").textContent = message;
    });
  }
  function updateHeader(user) {
    document.querySelectorAll("[data-user-name]").forEach((el) => (el.textContent = user.full_name));
    document.querySelectorAll("[data-user-initials]").forEach((el) => (el.textContent = user.initials));
  }
})();
