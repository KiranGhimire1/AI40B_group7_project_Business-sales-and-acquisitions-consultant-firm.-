/* The elephant from the Rs 1,000 note. It walks through the meadow where the flight ends.
   Elephant draws one moment of the walk. Parade walks it past the big words at the end of the
   landing page, in front of the letters. On other pages backdrop.js paints it into the scenery. */
(function () {
  "use strict";

  const CALM = matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* Draws any moment of the walk, also the ones between two pictures. A second picture says how far
     every part of the body moves from one step to the next, so a leg halfway between two steps is
     really halfway, instead of two faded legs. */
  class Body {
    static SHADER = `#version 300 es
precision highp float;
uniform highp sampler2D sheet, moves;
uniform float from, to, part;
in vec2 at; out vec4 color;
const vec2 SIZE = vec2(312., 198.);                 // movement is counted in these units
vec2 cell(float n) { return vec2(mod(n, 8.), floor(n / 8.)); }
vec2 move(float back, vec2 p) {
  p = clamp(p, .5 / SIZE * 2., 1. - .5 / SIZE * 2.);
  return (texture(moves, (cell(from) + vec2(0., back * 6.) + p) / vec2(8., 12.)).rg * 255. - 128.) / 4. / SIZE;
}
vec4 look(float n, vec2 p) {
  return texture(sheet, (cell(n) + clamp(p, 1. / SIZE, 1. - 1. / SIZE)) / vec2(8., 6.));
}
// Where this point was in picture n, and how far that answer can be trusted: going there and back must end at the same spot.
vec4 pull(float n, float back, float share, out float trust) {
  vec2 p = at;
  for (int i = 0; i < 5; i++) p = at - share * move(back, p);
  vec2 gone = move(back, p);
  vec2 off = (p + share * gone - at) * SIZE, home = (gone + move(1. - back, p + gone)) * SIZE;
  float wrong = (length(home) + 2. * length(off)) / 2.5;
  trust = exp(-wrong * wrong);
  return look(n, p);
}
void main() {
  float trustA, trustB;
  vec4 a = pull(from, 0., part, trustA), b = pull(to, 1., 1. - part, trustB);
  trustA *= 1. - part;
  trustB *= part;
  float sum = trustA + trustB;
  // Where one leg hides another, only one picture shows what is there. If neither does, take the emptier one.
  vec4 plainA = look(from, at), plainB = look(to, at);
  vec4 c = mix(plainA.a < plainB.a ? plainA : plainB, (a * trustA + b * trustB) / max(sum, 1e-5), clamp(sum / .08, 0., 1.));
  color = c * (1. - .9 * smoothstep(.935, .975, at.y));      // the grass hides the soles of its feet
}`;

    constructor(sheet, moves) {
      this.canvas = document.createElement("canvas");
      this.canvas.width = Elephant.WIDTH;
      this.canvas.height = Elephant.HEIGHT;
      const gl = this.gl = this.canvas.getContext("webgl2", { antialias: false, depth: false });
      if (!gl) throw new Error("no WebGL 2");
      const program = gl.createProgram();
      [[gl.VERTEX_SHADER, `#version 300 es
out vec2 at;
void main() { at = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.; gl_Position = vec4(at * vec2(2., -2.) + vec2(-1., 1.), 0., 1.); }`],
      [gl.FRAGMENT_SHADER, Body.SHADER]].forEach(([type, source]) => {
        const shader = gl.createShader(type);
        gl.shaderSource(shader, source);
        gl.compileShader(shader);
        gl.attachShader(program, shader);
      });
      gl.linkProgram(program);
      if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program) || "shader error");
      gl.useProgram(program);
      this.at = Object.fromEntries(["sheet", "moves", "from", "to", "part"].map((name) => [name, gl.getUniformLocation(program, name)]));
      this.load(0, sheet, true);
      this.load(1, moves, false);
      gl.uniform1i(this.at.moves, 1);
    }

    load(slot, picture, seeThrough) {
      const { gl } = this, most = gl.getParameter(gl.MAX_TEXTURE_SIZE);
      if (picture.width > most) {
        const copy = document.createElement("canvas");
        copy.width = most;
        copy.height = Math.round(picture.height * most / picture.width);
        copy.getContext("2d").drawImage(picture, 0, 0, copy.width, copy.height);
        picture = copy;
      }
      gl.activeTexture(gl.TEXTURE0 + slot);
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, seeThrough);
      gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, picture);
      [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER].forEach((name) => gl.texParameteri(gl.TEXTURE_2D, name, gl.LINEAR));
      [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T].forEach((name) => gl.texParameteri(gl.TEXTURE_2D, name, gl.CLAMP_TO_EDGE));
    }

    draw(steps) {
      const { gl, at } = this, now = Math.floor(steps);
      gl.uniform1f(at.from, now % Elephant.STEPS);
      gl.uniform1f(at.to, (now + 1) % Elephant.STEPS);
      gl.uniform1f(at.part, steps - now);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      return this.canvas;
    }
  }

  class Elephant {
    // The sheet holds 41 steps of one full stride, 8 in a row.
    static WIDTH = 624; static HEIGHT = 396; static STEPS = 41; static IN_A_ROW = 8;
    static STEPS_PER_SECOND = 21;
    static FEET = 0.955;                  // where the ground is, from the top of the picture
    // How far the foot on the ground moves back in each step. The body moves forward just as much, so feet do not slide.
    static STRIDE = [9.3, 8.9, 8.8, 8.7, 8.6, 8.5, 8.4, 8.2, 8.2, 8.2, 8.4, 8.5, 8.6, 8.6, 8.5, 8.4, 8.4, 8.5, 8.5, 8.6,
      8.6, 8.5, 8.4, 8.4, 8.3, 8.3, 8.1, 8.0, 8.0, 7.9, 8.2, 8.5, 8.7, 9.1, 9.4, 9.9, 10.3, 10.5, 10.6, 10.2, 9.7];
    static WALKED = Elephant.STRIDE.reduce((sums, step) => [...sums, sums[sums.length - 1] + step], [0]);

    /** Without `moves` it walks in plain steps, which needs no graphics card. */
    constructor(sheet, moves = null) {
      this.sheet = sheet;
      this.canvas = document.createElement("canvas");
      this.canvas.width = moves ? Elephant.WIDTH : Elephant.WIDTH * 2 / 3;
      this.canvas.height = moves ? Elephant.HEIGHT : Elephant.HEIGHT * 2 / 3;
      this.pen = this.canvas.getContext("2d");
      this.pen.scale(this.canvas.width / Elephant.WIDTH, this.canvas.height / Elephant.HEIGHT);
      this.steps = 0;
      if (!moves) return;
      addEventListener("graphicschange", () => { if (window.Power.level === "light") this.body = null; });
      try {
        this.body = new Body(sheet, moves);
      } catch (error) {
        console.warn("Simple elephant used:", error.message);
      }
    }

    /** Loads the elephant in the size this computer can take. */
    static async load() {
      const picture = (address) => new Promise((done, fail) => {
        const image = new Image();
        image.onload = () => done(image);
        image.onerror = () => fail(new Error("the elephant did not load"));
        image.src = address;
      });
      const sheet = await picture(window.Power.picture("elephant"));

      if (window.Power.level === "light") {
        return new Elephant(sheet);
      }

      try {
        const moves = await picture(window.Power.picture("elephantSteps"));
        return new Elephant(sheet, moves);
      } catch (error) {
        console.warn("Simple elephant used:", error.message);
        return new Elephant(sheet);
      }
    }

    walk(seconds) { this.steps += seconds * Elephant.STEPS_PER_SECOND; }

    /** Distance walked, for an elephant drawn `width` wide. */
    distance(width) {
      const { STEPS, STRIDE, WALKED, WIDTH } = Elephant, now = Math.floor(this.steps), step = now % STEPS;
      const walked = Math.floor(now / STEPS) * WALKED[STEPS] + WALKED[step] + (this.body ? STRIDE[step] * (this.steps - now) : 0);
      return walked * width / WIDTH;
    }

    draw() {
      const { pen, sheet } = this, { WIDTH, HEIGHT, STEPS, IN_A_ROW } = Elephant, step = Math.floor(this.steps);
      if (!this.body && step === this.drawn) return this.canvas;
      this.drawn = step;
      pen.clearRect(0, 0, WIDTH, HEIGHT);
      this.shadow();
      if (this.body) {
        pen.drawImage(this.body.draw(this.steps), 0, 0, WIDTH, HEIGHT);
      } else {
        const n = step % STEPS, w = sheet.width / IN_A_ROW, h = sheet.height / Math.ceil(STEPS / IN_A_ROW);
        pen.drawImage(sheet, (n % IN_A_ROW) * w, Math.floor(n / IN_A_ROW) * h, w, h, 0, 0, WIDTH, HEIGHT);
      }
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
        this.elephant = this.elephant || await Elephant.load();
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
      if (window.Power.level !== "light") this.liftLetters(x + this.size * 0.55);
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
