/* The microphone and the spoken replies on Home. Exposes window.Voice = { Recorder, Speaker }.
   Recordings go to our own app only (/api/voice/hear). English replies use a voice that is built into this
   computer, Nepali ones come from /api/voice/say. */
(function () {
  "use strict";

  const RATE = 16000;      // samples a second, the same as in app/models/services/voice.py
  const LONGEST = 15;      // seconds
  const PAUSE = 1.3;       // seconds of silence that end a question
  const NOTHING = 6;       // seconds to wait for the first word

  class Recorder {
    static canRecord() {
      return Boolean(navigator.mediaDevices && window.AudioWorkletNode);
    }

    // onReady() is called once sound is really coming in, so nobody starts speaking too early.
    // onLevel(0 to 1) is called with the loudness, so the button can move with the voice.
    constructor(onReady, onLevel) {
      this.onReady = onReady;
      this.onLevel = onLevel;
    }

    // Records until the speaker pauses, or until stop() is called. Resolves to a WAV file, or null if nobody spoke.
    async record() {
      const context = new AudioContext();
      let stream;
      try {
        await context.audioWorklet.addModule(document.getElementById("ask-mic").dataset.worklet);
        stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } });
        const node = new AudioWorkletNode(context, "microphone", { numberOfOutputs: 0 });
        context.createMediaStreamSource(stream).connect(node);
        const parts = await this.listen(node, context.sampleRate);
        return parts ? await Recorder.toWav(parts, context.sampleRate) : null;
      } finally {
        if (stream) stream.getTracks().forEach((track) => track.stop());
        context.close();
        this.onLevel(0);
      }
    }

    listen(node, rate) {
      return new Promise((resolve) => {
        const parts = [];
        let seconds = 0, quietFor = 0, spoken = 0, background = 0.01;
        const finish = () => {
          node.port.onmessage = null;
          this.stop = () => {};
          resolve(spoken > 0.15 ? parts : null);
        };
        this.stop = finish;
        node.port.onmessage = ({ data }) => {
          if (!parts.length) this.onReady();
          const length = data.length / rate;
          const loudness = Math.sqrt(data.reduce((sum, v) => sum + v * v, 0) / data.length);
          const isVoice = loudness > Math.max(background * 2.5, 0.008);
          if (!isVoice) background = background * 0.95 + loudness * 0.05;  // learns how noisy the room is
          parts.push(data);
          seconds += length;
          spoken += isVoice ? length : 0;
          quietFor = isVoice ? 0 : quietFor + length;
          this.onLevel(Math.min(loudness * 9, 1));
          if ((spoken > 0.15 && quietFor > PAUSE) || seconds > LONGEST || (spoken <= 0.15 && seconds > NOTHING)) finish();
        };
      });
    }

    stop() {}

    static async toWav(parts, rate) {
      const length = parts.reduce((sum, p) => sum + p.length, 0);
      const offline = new OfflineAudioContext(1, Math.ceil((length * RATE) / rate), RATE);
      const buffer = offline.createBuffer(1, length, rate);
      let at = 0;
      parts.forEach((p) => { buffer.copyToChannel(p, 0, at); at += p.length; });
      const source = offline.createBufferSource();
      source.buffer = buffer;
      source.connect(offline.destination);
      source.start();
      const samples = (await offline.startRendering()).getChannelData(0).subarray(0, RATE * LONGEST);
      const view = new DataView(new ArrayBuffer(44 + samples.length * 2));
      const word = (offset, text) => [...text].forEach((c, i) => view.setUint8(offset + i, c.charCodeAt(0)));
      word(0, "RIFF"); view.setUint32(4, 36 + samples.length * 2, true); word(8, "WAVEfmt ");
      view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
      view.setUint32(24, RATE, true); view.setUint32(28, RATE * 2, true); view.setUint16(32, 2, true); view.setUint16(34, 16, true);
      word(36, "data"); view.setUint32(40, samples.length * 2, true);
      samples.forEach((v, i) => view.setInt16(44 + i * 2, Math.max(-1, Math.min(1, v)) * 32767, true));
      return new Blob([view], { type: "audio/wav" });
    }
  }

  class Speaker {
    constructor() {
      if (window.speechSynthesis) window.speechSynthesis.getVoices();  // Chrome loads the list on the first call
    }

    // Resolves when the reply has been read out, or straight away if this computer has no voice for it.
    say(text, language) {
      this.stop();
      return language === "ne" ? this.sayNepali(text) : this.sayEnglish(text);
    }

    sayEnglish(text) {
      // Only voices on this computer. The others would send the figures to a company on the internet.
      const voices = window.speechSynthesis ? window.speechSynthesis.getVoices().filter((v) => v.localService && v.lang.startsWith("en")) : [];
      const voice = ["en-GB", "en-IN", "en-US"].map((lang) => voices.find((v) => v.lang.replace("_", "-") === lang)).find(Boolean) || voices[0];
      if (!voice) return Promise.resolve();
      return new Promise((resolve) => {
        const speech = new SpeechSynthesisUtterance(text);
        speech.voice = voice;
        speech.lang = voice.lang;
        speech.onend = speech.onerror = resolve;
        this.speech = speech;  // kept, because Chrome forgets a speech that nothing points at and never ends it
        window.speechSynthesis.speak(speech);
      });
    }

    async sayNepali(text) {
      const turn = this.turn;
      const reply = await fetch("/api/voice/say", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": window.App.Api.csrf(), "X-Requested-With": "fetch" },
        body: JSON.stringify({ text }),
      });
      if (!reply.ok || turn !== this.turn) return;
      const context = new AudioContext();
      this.context = context;

      try {
        const source = context.createBufferSource();
        const audio = await reply.arrayBuffer();

        if (turn !== this.turn) return;

        source.buffer = await context.decodeAudioData(audio);

        if (turn !== this.turn) return;

        source.connect(context.destination);

        await new Promise((resolve) => {
          this.finish = resolve;
          source.onended = resolve;

          if (turn === this.turn) source.start();
          else resolve();
        });
      } finally {
        if (this.context === context) this.context = null;
        if (context.state !== "closed") {
          await context.close().catch(() => {});
        }
        this.finish = null;
      }
    }

    stop() {
      this.turn = (this.turn || 0) + 1;
      if (window.speechSynthesis) window.speechSynthesis.cancel();
      if (this.context && this.context.state !== "closed") this.context.close();
      if (this.finish) this.finish();
    }
  }

  window.Voice = { Recorder, Speaker };
})();
