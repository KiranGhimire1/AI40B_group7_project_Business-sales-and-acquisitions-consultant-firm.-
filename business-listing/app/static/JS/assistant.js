/* The chat on Home. Sends a typed or spoken question to /api/ask, thinks for a moment, then shows the answer
   with its chart. A spoken question also gets a spoken reply. */
(function () {
  "use strict";

  const THINKING = 2600;  // the shortest time the thinking animation runs, in milliseconds
  const REMEMBERED = 8;   // earlier questions and answers sent along, so "and khalti?" makes sense
  const NEPALI = /[\u0900-\u097f]/;
  const STEPS = {
    en: ["Reading your message", "Thinking it through", "Writing the answer"],
    ne: ["तपाईंको कुरा पढ्दैछु", "सोच्दैछु", "जवाफ लेख्दैछु"],
  };

  const wait = (time) => new Promise((resolve) => setTimeout(resolve, time));

  class AssistantChat {
    constructor() {
      this.form = document.getElementById("ask-form");
      this.panel = this.form.closest(".ask__panel");
      this.input = this.form.elements.question;
      this.send = this.form.querySelector(".ask__send");
      this.thread = document.getElementById("ask-thread");
      this.chips = document.getElementById("ask-chips");
      this.thinking = document.getElementById("ask-thinking");
      this.history = [];
      if (window.innerWidth < 720) this.input.placeholder = "Ask anything";
      this.form.addEventListener("submit", (e) => {
        e.preventDefault();
        this.ask(this.input.value);
      });
      this.chips.addEventListener("click", (e) => {
        const chip = e.target.closest("[data-ask]");
        if (chip) this.ask(chip.textContent)  // the words on the button, so Nepali gets a Nepali answer;
      });
      if (window.Voice && window.Voice.Recorder.canRecord()) this.voice = new VoiceButton(this);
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

    async ask(text, aloud = false) {
      const question = text.trim();
      if (!question || this.send.disabled) return;
      if (this.voice) this.voice.quiet();
      this.input.value = "";
      this.send.disabled = true;
      const said = this.add(AssistantChat.element("div", "said", question));
      said.translate = false;
      const reply = this.add(this.thinking.content.firstElementChild.cloneNode(true));
      this.show(said);

      try {
        const [answer] = await Promise.all([
          this.fetch(question),
          this.think(reply, NEPALI.test(question) ? "ne" : "en"),
        ]);
        this.fill(reply, answer);
        this.show(said);
        if (aloud && this.voice) this.voice.say(answer, reply);
        else this.input.focus({ preventScroll: true });
      } catch (err) {
        this.panel.classList.remove("is-thinking");
        reply.classList.remove("is-thinking");
        const body = reply.querySelector(".reply__body");
        body.replaceChildren(
          AssistantChat.sentence(AssistantChat.own("Something went wrong. Please try again."))
        );
        this.show(said);
        this.input.focus({ preventScroll: true });
      } finally {
        this.panel.classList.remove("is-thinking");
        this.send.disabled = false;
      }
    }

    async fetch(question) {
      const history = this.history.slice(-REMEMBERED);
      try {
        const { data } = await window.App.Api.post("/api/ask", { question, history });
        if (!data.ok) return { text: data.message || "Something went wrong. Please try again." };
        this.history.push([question, data.answer.text]);
        return data.answer;
      } catch (err) {
        return { text: "I could not reach the app. Check that it is running and try again." };
      }
    }

    // Says what it is doing, one step after the other. The last step stays until the answer is here.
    async think(reply, language) {
      this.panel.classList.add("is-thinking");
      const status = reply.querySelector(".reply__status");
      for (const step of STEPS[language]) {
        const next = AssistantChat.element("span", "", step);
        status.replaceChildren(next);
        await wait(THINKING / STEPS[language].length);
      }
    }

    /** A message of the app itself, in the language of the page. */
    static own(message) {
      return window.toNepali ? window.toNepali(message) : message;
    }

    // The words appear one after the other. Screen readers get the sentence in one piece.
    static sentence(text) {
      const p = AssistantChat.element("p", "words");
      // "Rs 41.5 L" counts as one word, so an amount is never split over two lines.
      const amounts = text.replace(/(?:Rs|रु) [\d,.]*\d(?: (?:L|Cr|लाख|करोड))?/g, (amount) => amount.replace(/ /g, "\u00a0"));
      amounts.split(/( +)/).forEach((word, i) => {
        if (!word.trim()) return p.append(word);
        const span = p.appendChild(AssistantChat.element("span", "", word));
        span.style.setProperty("--i", i / 2);
      });
      return p;
    }

    fill(reply, answer) {
      this.panel.classList.remove("is-thinking");
      reply.classList.remove("is-thinking");
      const body = reply.querySelector(".reply__body");
      body.translate = !answer.language;  // an answer is already in the language of the question
      body.replaceChildren(AssistantChat.sentence(answer.language ? answer.text : AssistantChat.own(answer.text)));
      if (answer.language) body.lang = answer.language;
      if (answer.chart) window.Charts.draw(body, answer.chart);
      if (answer.facts && answer.facts.length) {
        const list = body.appendChild(AssistantChat.element("dl"));
        answer.facts.forEach(({ label, value }, i) => {
          const row = list.appendChild(AssistantChat.element("div"));
          row.style.setProperty("--i", i);
          row.append(AssistantChat.element("dt", "", label), AssistantChat.element("dd", "", value));
        });
      }
      if (answer.dates) body.appendChild(AssistantChat.element("small", "", answer.dates));
      if (answer.follow_ups && answer.follow_ups.length) {
        this.chips.replaceChildren(...answer.follow_ups.map((text, i) => {
          const chip = AssistantChat.element("button", "chip chip--new", text);
          chip.type = "button";
          chip.dataset.ask = "";
          chip.translate = false;
          chip.style.setProperty("--i", i);
          return chip;
        }));
      }
    }

    // Puts the newest question at the top of the chat, with its answer below.
    show(said) {
      this.thread.scrollTop = said.offsetTop - this.thread.offsetTop - 4;
    }
  }

  /* The microphone button, the language beside it, and the reply that is read out. */
  class VoiceButton {
    constructor(chat) {
      this.chat = chat;
      this.button = document.getElementById("ask-mic");
      this.languageButton = document.getElementById("ask-language");
      this.placeholder = chat.input.placeholder;
      this.speaker = new window.Voice.Speaker();
      this.recorder = new window.Voice.Recorder(
        () => this.show(true, `Listening. Ask in ${this.language === "ne" ? "Nepali" : "English"}`),
        (level) => this.button.style.setProperty("--level", level.toFixed(2)),
      );
      this.button.hidden = this.languageButton.hidden = false;
      let savedLanguage = "en";
      try {
        savedLanguage = localStorage.getItem("voice-language") === "ne" ? "ne" : "en";
      } catch {
        // Voice controls remain available when browser storage is blocked.
      }
      this.setLanguage(savedLanguage);
      this.button.addEventListener("click", () => (this.listening ? this.recorder.stop() : this.listen()));
      this.languageButton.addEventListener("click", () => this.setLanguage(this.language === "en" ? "ne" : "en"));
    }

    setLanguage(language) {
      this.language = language;
      try {
        localStorage.setItem("voice-language", language);
      } catch {
        // The selected language still applies for this page session.
      }
      this.languageButton.textContent = language === "ne" ? "Nepali" : "English";
      this.languageButton.setAttribute("aria-label", `You speak ${this.languageButton.textContent}. Press to change.`);
    }

    post(path, options = {}) {
      return window.App.Api.request(`/api/voice/${path}?language=${this.language}`, { method: "POST", ...options });
    }

    show(listening, text) {
      this.listening = listening;
      this.button.classList.toggle("is-listening", listening);
      this.button.setAttribute("aria-pressed", listening);
      this.languageButton.disabled = listening;
      this.chat.input.placeholder = text || this.placeholder;
    }

    async listen() {
      if (this.chat.send.disabled || this.busy) return;
      this.busy = true;
      this.quiet();
      try {
        this.show(false, "Starting the microphone");
        this.post("wake").catch(() => {});
        const recording = await this.recorder.record();
        if (!recording) throw new Error("I did not hear anything. Please try again.");
        this.show(false, "Writing down what you said");
        const { data } = await this.post("hear", { body: recording, headers: { "Content-Type": "audio/wav" } });
        if (!data.ok) throw new Error(data.message || "I did not catch that. Please try again.");
        this.chat.ask(data.text, true);
      } catch (err) {
        const messages = {
          NotAllowedError: "The browser is not allowed to use the microphone. Allow it beside the address bar and try again.",
          NotFoundError: "No microphone was found on this computer.",
          TypeError: "I could not reach the app. Check that it is running and try again.",
        };
        window.App.Toast.show(messages[err.name] || err.message, "error");
      } finally {
        this.show(false);
        this.busy = false;
      }
    }

    // Reads the reply out. The logo beside it moves while it speaks, and a button stops it.
    async say(answer, reply) {
      const stop = AssistantChat.element("button", "chip reply__stop", "Stop speaking");
      stop.type = "button";
      stop.addEventListener("click", () => this.speaker.stop());
      reply.querySelector(".reply__body").appendChild(stop);
      reply.classList.add("is-speaking");
      try {
        await this.speaker.say(answer.speech || answer.text, answer.language || "en");
      } catch (err) {
        window.App.Toast.show("The reply could not be read out.", "error");
      }
      reply.classList.remove("is-speaking");
      stop.remove();
    }

    quiet() {
      this.speaker.stop();
    }
  }

  document.addEventListener("DOMContentLoaded", () => new AssistantChat());
})();
