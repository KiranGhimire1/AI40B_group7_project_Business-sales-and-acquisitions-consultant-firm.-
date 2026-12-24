/* Decides how much drawing this computer can take, so the site also runs on old and weak computers.
     full    the whole moving scene behind real glass cards
     medium  the same scene with smaller pictures and simpler sums
     light   no graphics card needed: still pictures that move only while the page scrolls
   The first visit makes a guess. backdrop.js then watches the real speed and calls lower() if needed.
   To choose a level by hand, add ?graphics=light (or medium, full, auto) to any address. */
(function () {
  "use strict";

  const DAY = 24 * 60 * 60 * 1000;

  class Power {
    static LEVELS = ["light", "medium", "full"];
    static NOTE = "graphics";                          // the name of the note kept in the browser

    static start() {
      const asked = new URLSearchParams(location.search).get("graphics");
      if (asked === "auto") Power.write(null);
      if (Power.LEVELS.includes(asked)) Power.write({ level: asked, chosen: true });
      const note = Power.read(), fresh = note && (note.chosen || Date.now() - note.at < DAY);
      if (fresh) Power.use(note.level);
      else {
        Power.use(Power.guess());
        Power.write({ level: Power.level });
      }
    }

    static guess() {
      const cores = navigator.hardwareConcurrency || 4, memory = navigator.deviceMemory || 8;
      const savesData = navigator.connection && navigator.connection.saveData;
      const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
      if (calm || savesData || cores <= 2 || memory <= 2 || !Power.hasGraphicsCard()) return "light";
      return cores <= 4 || memory <= 4 || matchMedia("(pointer: coarse)").matches ? "medium" : "full";
    }

    /** Without a working graphics card the browser can only imitate one, which is far too slow for the scene. */
    static hasGraphicsCard() {
      let gl = null;

      try {
        gl = document.createElement("canvas").getContext(
          "webgl2",
          { failIfMajorPerformanceCaveat: true }
        );
        if (!gl) return false;

        const info = gl.getExtension("WEBGL_debug_renderer_info");
        const renderer = gl.getParameter(
          info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER
        );
        const name = String(renderer || "");

        if (!name) return false;

        return !/swiftshader|llvmpipe|software|basic render/i.test(name);
      } catch {
        return false;
      } finally {
        try {
          const release = gl && gl.getExtension("WEBGL_lose_context");
          if (release) release.loseContext();
        } catch {
          // Graphics detection must never prevent the page from loading.
        }
      }
    }

    static use(level) {
      Power.level = level;
      const { classList } = document.documentElement;
      Power.LEVELS.forEach((name) => classList.toggle(`graphics-${name}`, name === level));
    }

    /** One level down. A level the visitor chose stays the choice for the next page. */
    static lower() {
      Power.use(Power.LEVELS[Math.max(0, Power.LEVELS.indexOf(Power.level) - 1)]);
      const note = Power.read();
      if (!note || !note.chosen) Power.write({ level: Power.level });
      dispatchEvent(new Event("graphicschange"));
    }

    /** The address of a picture in the right size. The addresses are written on the backdrop canvas. */
    static picture(name) {
      const { addresses } = Power;
      return (Power.level !== "full" && addresses[`${name}Small`]) || addresses[name];
    }

    static read() {
      try { return JSON.parse(localStorage.getItem(Power.NOTE)); } catch { return null; }
    }

    static write(note) {
      try {
        if (note) localStorage.setItem(Power.NOTE, JSON.stringify({ ...note, at: Date.now() }));
        else localStorage.removeItem(Power.NOTE);
      } catch { /* private windows may not keep notes: the guess is made again on every page */ }
    }
  }

  Power.addresses = document.getElementById("backdrop").dataset;
  window.Power = Power;
  Power.start();
})();
