/* The elephant from the Rs 1,000 note. It walks through the meadow where the flight ends.
   Elephant draws one moment of the walk. Parade walks it past the big words at the end of the
   landing page, in front of the letters. On other pages backdrop.js paints it into the scenery. */
(function () {
  "use strict";

  const CALM = matchMedia("(prefers-reduced-motion: reduce)").matches;

  class Elephant {
    // The sheet holds 40 steps of one full stride, 8 in a row.
    static WIDTH = 624; static HEIGHT = 396; static STEPS = 40; static IN_A_ROW = 8;
    static STEPS_PER_SECOND = 21;
    static STEP_LENGTH = 8.2;             // how far it moves on each step, so its feet do not slide
    static FEET = 0.955;                  // where the ground is, from the top of the picture

    constructor(sheet) {
      this.sheet = sheet;
      this.canvas = document.createElement("canvas");
      this.canvas.width = Elephant.WIDTH;
      this.canvas.height = Elephant.HEIGHT;
      this.pen = this.canvas.getContext("2d");
      this.steps = 0;
    }

    static load(address) {
      return new Promise((done, fail) => {
        const sheet = new Image();
        sheet.onload = () => done(new Elephant(sheet));
        sheet.onerror = () => fail(new Error("the elephant did not load"));
        sheet.src = address;
      });
    }

    walk(seconds) { this.steps += seconds * Elephant.STEPS_PER_SECOND; }

    /** Distance walked, for an elephant drawn `width` wide. */
    distance(width) { return this.steps * Elephant.STEP_LENGTH * width / Elephant.WIDTH; }

    /** Draws the current moment: the two nearest steps, blended. */
    draw() {
      const { pen } = this, { WIDTH, HEIGHT, STEPS, IN_A_ROW } = Elephant;
      const now = Math.floor(this.steps), part = this.steps - now;
      pen.globalCompositeOperation = "source-over";
      pen.clearRect(0, 0, WIDTH, HEIGHT);
      this.shadow();
      const body = this.body || (this.body = Object.assign(document.createElement("canvas"), { width: WIDTH, height: HEIGHT }));
      const b = body.getContext("2d");
      b.globalCompositeOperation = "source-over";
      b.clearRect(0, 0, WIDTH, HEIGHT);
      b.globalCompositeOperation = "lighter";
      [[now, 1 - part], [now + 1, part]].forEach(([step, amount]) => {
        const n = step % STEPS;
        b.globalAlpha = amount;
        b.drawImage(this.sheet, (n % IN_A_ROW) * WIDTH, Math.floor(n / IN_A_ROW) * HEIGHT, WIDTH, HEIGHT, 0, 0, WIDTH, HEIGHT);
      });
      // the grass hides the soles of its feet
      b.globalAlpha = 1;
      b.globalCompositeOperation = "destination-out";
      const grass = b.createLinearGradient(0, HEIGHT * 0.935, 0, HEIGHT * 0.975);
      grass.addColorStop(0, "transparent");
      grass.addColorStop(1, "rgba(0, 0, 0, .9)");
      b.fillStyle = grass;
      b.fillRect(0, HEIGHT * 0.93, WIDTH, HEIGHT * 0.07);
      pen.drawImage(body, 0, 0);
      return this.canvas;
    }

    shadow() {
      const { pen } = this, { WIDTH, HEIGHT } = Elephant;
      pen.save();
      pen.translate(WIDTH * 0.5, HEIGHT * 0.95);
      pen.scale(1, 0.062);
      const dark = pen.createRadialGradient(0, 0, 0, 0, 0, WIDTH * 0.46);
      dark.addColorStop(0, "rgba(4, 16, 4, .8)");
      dark.addColorStop(0.55, "rgba(4, 16, 4, .46)");
      dark.addColorStop(1, "transparent");
      pen.fillStyle = dark;
      pen.fillRect(-WIDTH / 2, -HEIGHT, WIDTH, HEIGHT * 2);
      pen.restore();
    }
  }

  class Parade {
    constructor(section) {
      this.section = section;
      this.words = section.querySelector("[data-words]");
      this.place = section.querySelector(".walker");
      this.splitWords();
      addEventListener("langchange", () => this.splitWords());
      addEventListener("resize", () => this.measure());
      new IntersectionObserver(([entry]) => {
        this.onScreen = entry.isIntersecting;
        if (!this.onScreen) return;
        section.classList.add("seen");
        this.start();
      }, { threshold: 0.12 }).observe(section);
    }

    /** Puts every letter in its own box so it can move. Nepali letters join up, so whole words move there. */
    splitWords() {
      const nepali = document.documentElement.lang === "ne";
      let count = 0;
      this.words.querySelectorAll("[data-t]").forEach((line) => {
        const text = line.textContent;
        line.setAttribute("aria-label", text);
        line.replaceChildren(...text.split(" ").flatMap((word, w) => {
          const box = document.createElement("span");
          box.className = "word";
          box.setAttribute("aria-hidden", "true");
          (nepali ? [word] : [...word]).forEach((letter) => {
            const b = document.createElement("b");
            b.textContent = letter;
            b.style.setProperty("--i", count++);
            box.append(b);
          });
          return w ? [" ", box] : [box];
        }));
      });
      this.letters = [...this.words.querySelectorAll("b")].map((el) => ({ el, near: 0 }));
      this.measure();
    }

    measure() {
      this.width = this.section.clientWidth;
      const tall = Math.min(this.section.clientHeight * 0.47, this.width * (this.width < 700 ? 0.66 : 0.5));
      this.size = tall * Elephant.WIDTH / Elephant.HEIGHT;
      this.place.style.width = `${this.size}px`;
      const from = this.section.getBoundingClientRect().left;
      this.letters.forEach((letter) => {
        const box = letter.el.getBoundingClientRect();
        letter.middle = box.left - from + box.width / 2;
      });
    }

    async start() {
      if (this.running) return;
      this.running = true;
      try {
        this.elephant = this.elephant || await Elephant.load(document.getElementById("backdrop")?.dataset.elephant || this.section.dataset.elephant);
      } catch (error) {
        console.warn(error.message);
        return;
      }
      this.place.replaceChildren(this.elephant.canvas);
      this.measure();
      this.last = 0;
      requestAnimationFrame((now) => this.frame(now));
    }

    frame(now) {
      if (!this.onScreen) { this.running = false; return; }
      const seconds = Math.min((now - (this.last || now)) / 1000, 0.1);
      this.last = now;
      if (!CALM) this.elephant.walk(seconds);
      const lap = this.width + this.size * 1.15;
      const x = CALM ? this.width * 0.5 - this.size / 2 : (this.elephant.distance(this.size) + this.size * 0.45) % lap - this.size;
      this.elephant.draw();
      this.place.style.transform = `translate3d(${x.toFixed(2)}px, 0, 0)`;
      if (CALM) return;
      this.liftLetters(x + this.size * 0.55);
      requestAnimationFrame((next) => this.frame(next));
    }

    /** Letters rise a little and warm up as the elephant passes them. */
    liftLetters(middle) {
      this.letters.forEach((letter) => {
        const gap = (letter.middle - middle) / (this.size * 0.55);
        const near = Math.exp(-gap * gap);
        if (Math.abs(near - letter.near) < 0.015) return;
        letter.near = near;
        letter.el.style.setProperty("--near", near.toFixed(2));
      });
    }
  }

  window.Elephant = Elephant;
  const parade = document.querySelector(".parade");
  if (parade) window.parade = new Parade(parade);
})();
