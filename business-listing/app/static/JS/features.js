/* Small behaviours of the feature pages. Uses App.Api and App.Toast from app.js. */
(function () {
  "use strict";

  const { Api, Toast } = window.App;

  /** Sends messages and fetches the other person's while the page is open. */
  class Chat {
    static EVERY = 4000;

    constructor(log, form) {
      this.log = log;
      this.form = form;
      this.box = form.elements.body;
      this.toEnd();
      form.addEventListener("submit", (event) => { event.preventDefault(); this.send(); });
      this.box.addEventListener("keydown", (event) => {
        if (event.key === "Enter" && !event.shiftKey && !event.isComposing) { event.preventDefault(); this.send(); }
      });
      setInterval(() => { if (!document.hidden) this.refresh(); }, Chat.EVERY);
    }

    get last() {
      const bubbles = this.log.querySelectorAll("[data-message]");
      return Number(bubbles[bubbles.length - 1].dataset.message);
    }

    toEnd() { this.log.scrollTop = this.log.scrollHeight; }

    async send() {
      const body = this.box.value.trim();
      if (!body || this.busy) return;
      this.busy = true;
      try {
        const { data } = await Api.post(this.form.action, { body });
        if (data.ok) { this.box.value = ""; await this.refresh(); }
        else Toast.show((data.errors && data.errors.body) || data.message, "error");
      } catch (error) {
        Toast.show("Network problem. Please try again.", "error");
      } finally { this.busy = false; }
    }

    async refresh() {
      const after = this.last;
      const { data } = await Api.get(`${this.log.dataset.chat}?after=${after}`);
      if (!data.ok || data.last === null || after !== this.last) return;   // another refresh was faster
      this.log.insertAdjacentHTML("beforeend", data.html);
      this.toEnd();
    }
  }

  /** Says that a file is too large before it is sent. The server checks again. */
  document.querySelectorAll("form[data-max-bytes]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      const file = form.elements.file.files[0];
      if (!file || file.size <= Number(form.dataset.maxBytes)) return;
      event.preventDefault();
      Toast.show("The file is too large. The limit is 5 MB.", "error");
    });
  });

  /** Ticks of the due diligence checklist are saved at once. */
  document.querySelectorAll("[data-tick]").forEach((box) => {
    box.addEventListener("change", async () => {
      box.disabled = true;
      try {
        const { data } = await Api.post(box.dataset.tick, { done: box.checked });
        if (!data.ok) throw new Error(data.message);
        box.closest(".todo").classList.toggle("is-done", box.checked);
        document.querySelector("[data-done]").textContent = data.done;
        document.querySelector("progress").value = data.done;
      } catch (error) {
        box.checked = !box.checked;
        Toast.show("That was not saved. Please try again.", "error");
      } finally { box.disabled = false; }
    });
  });

  document.querySelectorAll("[data-print]").forEach((button) => button.addEventListener("click", () => window.print()));

  /** Copies a link. Browsers only allow navigator.clipboard on https and localhost, so there is a second way. */
  document.querySelectorAll("[data-copy]").forEach((button) => {
    button.addEventListener("click", async () => {
      const field = document.getElementById(button.dataset.copy);
      field.select();
      try { await navigator.clipboard.writeText(field.value); }
      catch (error) {
        if (!document.execCommand("copy")) return Toast.show("Press Ctrl and C to copy the link.", "info");
      }
      Toast.show("Link copied.", "success");
    });
  });

  const log = document.getElementById("chat-log");
  if (log) new Chat(log, document.getElementById("chat-form"));
})();
