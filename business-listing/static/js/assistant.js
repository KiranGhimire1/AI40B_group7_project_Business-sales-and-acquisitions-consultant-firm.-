/* The chat on Home. Sends a question to /api/ask and shows the answer. */
(function () {
  "use strict";

  class AssistantChat {
    constructor() {
      this.form = document.getElementById("ask-form");
      this.input = this.form.elements.question;
      this.send = this.form.querySelector("button");
      this.thread = document.getElementById("ask-thread");
      this.chips = document.getElementById("ask-chips");
      this.form.addEventListener("submit", (e) => {
        e.preventDefault();
        this.ask(this.input.value);
      });
      this.chips.addEventListener("click", (e) => {
        const chip = e.target.closest("[data-ask]");
        if (chip) this.ask(chip.dataset.ask);
      });
    }

    // Text is always set with textContent, so nothing typed or stored can run as code.
    static element(tag, className, text) {
      const el = document.createElement(tag);
      if (className) el.className = className;
      if (text) el.textContent = text;
      return el;
    }

    add(el) {
      this.thread.hidden = false;
      this.thread.appendChild(el);
      return el;
    }

    async ask(text) {
      const question = text.trim();
      if (!question || this.send.disabled) return;
      this.input.value = "";
      this.send.disabled = true;
      const said = this.add(AssistantChat.element("div", "said", question));
      const reply = this.add(AssistantChat.element("div", "reply reply--waiting"));
      reply.appendChild(AssistantChat.element("p", "", "Checking your figures"));
      this.show(said);
      let answer;
      try {
        const { data } = await window.App.Api.post("/api/ask", { question });
        answer = data.ok ? data.answer : { text: data.message || "Something went wrong. Please try again." };
      } catch (err) {
        answer = { text: "I could not reach the app. Check that it is running and try again." };
      }
      this.fill(reply, answer);
      this.show(said);
      this.send.disabled = false;
      this.input.focus({ preventScroll: true });
    }

    fill(reply, answer) {
      reply.className = "reply";
      reply.replaceChildren(AssistantChat.element("p", "", answer.text));
      if (answer.facts && answer.facts.length) {
        const list = reply.appendChild(AssistantChat.element("dl"));
        answer.facts.forEach(({ label, value }) => {
          const row = list.appendChild(AssistantChat.element("div"));
          row.append(AssistantChat.element("dt", "", label), AssistantChat.element("dd", "", value));
        });
      }
      if (answer.dates) reply.appendChild(AssistantChat.element("small", "", answer.dates));
      if (answer.follow_ups && answer.follow_ups.length) {
        this.chips.replaceChildren(...answer.follow_ups.map((text) => {
          const chip = AssistantChat.element("button", "chip", text);
          chip.type = "button";
          chip.dataset.ask = text;
          return chip;
        }));
      }
    }

    // Puts the newest question at the top of the chat, with its answer below.
    show(said) {
      this.thread.scrollTop = said.offsetTop - this.thread.offsetTop - 4;
    }
  }

  document.addEventListener("DOMContentLoaded", () => new AssistantChat());
})();
