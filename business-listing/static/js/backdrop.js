/* The moving Himalayan scene behind the app, and the glass cards in front of it.
   Backdrop films a photo of the hills: close on the peaks at the top of the page, then pulling back
   and down to the forest as the page scrolls. It then draws that picture on the page. Wherever a card is,
   it bends, blurs and lights the picture the way thick polished glass would.
   GlassCards tells it where the cards are and glides them in as the page scrolls.
   Without WebGL 2 the cards fall back to plain frosted panels (see style.css). */
(function () {
  "use strict";

  const CALM = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const TOUCH = matchMedia("(pointer: coarse)").matches;
  const MAX_CARDS = 28;

  const VERTEX = `#version 300 es
in vec2 p; void main() { gl_Position = vec4(p, 0., 1.); }`;

  // ---------- the flight: the photo, seen from a camera that pulls back as the page scrolls ----------
  const SCENE = `#version 300 es
precision highp float;
uniform sampler2D photo; uniform vec2 res; uniform float t, scroll, shape; out vec4 color;   // shape: photo width / height

float pm(float x) { return mod((34. * x + 1.) * x, 289.); }
float hash(vec2 p) { p = mod(floor(p + .5), 289.); return fract(pm(pm(p.x) + p.y) / 41.); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) { float s = 0., a = .5; for (int i = 0; i < 4; i++) { s += a * noise(p); p = p * 2.03 + 7.1; a *= .5; } return s; }

void main() {
  vec2 p = vec2(gl_FragCoord.x / res.x, 1. - gl_FragCoord.y / res.y);
  float wide = res.x / res.y, x = (p.x - .5) * wide;
  float flying = 4. * scroll * (1. - scroll);

  // Where the camera looks. It starts close on the peaks and ends wide, down in the forest.
  float most = min(1., .97 * wide / shape), w = most * mix(.60, 1., smoothstep(0., .85, scroll));
  float h = w * shape / wide;
  float top = mix(max(.205 - h * .52, 0.), 1. - h, scroll);
  float middle = clamp(mix(.64, .5, smoothstep(0., .8, scroll)) + .006 * sin(t * .07), w * .5, 1. - w * .5);
  // Ground near the bottom of the screen is closer, so it is larger and settles back as it moves away.
  float close = p.y * p.y * (.05 + .17 * flying);
  vec2 at = vec2(middle + (p.x - .5) * w * (1. - close), top + h * (p.y - close * .35 * (1. - p.y)));

  // wind in the trees, only in the lower half of the photo
  float trees = smoothstep(.55, .85, at.y);
  at += trees * .0011 * vec2(sin(t * 1.1 + at.y * 70. + at.x * 19.), .4 * sin(t * .9 + at.x * 60.));
  vec3 c = texture(photo, vec2(at.x, at.y)).rgb;

  // lamps in the villages flicker
  float lamp = smoothstep(.10, .30, c.r - c.b) * smoothstep(.27, .30, at.y) * smoothstep(.60, .52, at.y);
  c += c * lamp * (.55 + .45 * sin(t * 1.7 + hash(floor(at * 160.)) * 40.));
  // the first sun warms the snow, slowly
  float snow = smoothstep(.42, .75, dot(c, vec3(.33))) * smoothstep(.225, .19, at.y) * smoothstep(.14, .16, at.y);
  c *= 1. + snow * vec3(.16, .06, .0) * (.5 + .5 * sin(t * .35));

  // thin high cloud
  float high = fbm(vec2(at.x * 5. + t * .020, at.y * 26. + .5 * fbm(at * 7. - t * .012)));
  c = mix(c, vec3(.98, .80, .80), smoothstep(.50, .82, high) * smoothstep(.20, .10, at.y) * .42);

  // Mist. It shrinks towards the horizon while the page scrolls, which is what makes it feel like flying.
  vec2 q = vec2(x, p.y - .30);
  for (int i = 0; i < 3; i++) {
    float k = float(i), far = exp(scroll * (1.1 + k * 1.1));
    vec2 m = q * far * vec2(1.5, 4.2) / (1. + k * .35) + vec2(-t * (.030 + k * .020), k * 7.3 + .2 * sin(t * .09 + k));
    float body = smoothstep(.46, .80, fbm(m));
    float band = smoothstep(.12, .45, p.y) * smoothstep(1.15, .60, p.y);
    c = mix(c, mix(vec3(.60, .68, .80), vec3(.74, .80, .82), scroll), body * band * (.16 + .34 * flying) * (1. - k * .18));
  }

  // griffons circling
  float sky = smoothstep(.75, .25, scroll);
  for (int i = 0; i < 5; i++) {
    float k = float(i), a = t * (.16 + k * .013) + k * 1.9;
    vec2 b = vec2(x - .34 * sin(a) - .18 * sin(t * .05 + k), p.y - .20 - .035 * k + scroll * .3 - .03 * cos(a * 1.3)) / (.011 + .002 * k);
    float wing = abs(b.x), flap = .30 * sin(t * (3. + k * .4) + k * 2.) * smoothstep(-.2, .8, sin(t * .5 + k));
    float line = abs(b.y + (.34 + flap) * wing - .42 * wing * wing);
    c = mix(c, vec3(.05, .08, .13), smoothstep(.17, .07, line + wing * .07) * step(wing, 1.) * .8 * sky);
  }

  c = mix(vec3(dot(c, vec3(.3, .59, .11))), c, 1.12) * (1.04 + .22 * scroll);
  color = vec4(c + (hash(gl_FragCoord.xy + fract(t) * 91.) - .5) * .022, 1.);
}`;

  // ---------- the page: the picture, seen through each glass card ----------
  const GLASS = `#version 300 es
precision highp float;
uniform sampler2D scene; uniform vec2 size, light; uniform float ratio; uniform int count;
uniform vec4 box[${MAX_CARDS}]; uniform vec2 look[${MAX_CARDS}];   // centre + half size; corner radius + how visible
out vec4 color;

vec3 at(vec2 p, float blur) { return textureLod(scene, vec2(p.x / size.x, 1. - p.y / size.y), blur).rgb; }
vec3 soft(vec2 p) {
  return .25 * (at(p + vec2(7, 3), 2.4) + at(p + vec2(-3, 7), 2.4) + at(p + vec2(-7, -3), 2.4) + at(p + vec2(3, -7), 2.4));
}

void main() {
  vec2 p = vec2(gl_FragCoord.x, 0.) / ratio; p.y = size.y - gl_FragCoord.y / ratio;
  vec3 c = at(p, 0.);
  for (int i = 0; i < count; i++) {
    vec2 q = p - box[i].xy, h = box[i].zw; float r = look[i].x, seen = look[i].y;
    vec2 w = abs(q) - h + r;
    float d = length(max(w, 0.)) + min(max(w.x, w.y), 0.) - r;       // distance to the card's edge
    if (d > 60.) continue;
    float cover = clamp(.5 - d * ratio, 0., 1.);                     // smooth outline
    if (d > 0.) c *= 1. - .30 * seen * exp(-d / 20.);                // soft shadow around it
    if (cover <= 0.) continue;

    vec2 side = w.x > 0. && w.y > 0. ? normalize(w) * sign(q) : (w.x > w.y ? vec2(sign(q.x), 0.) : vec2(0., sign(q.y)));
    float rim = 1. - clamp(-d / 26., 0., 1.), curve = rim * rim * rim;
    vec2 bend = -side * curve * 62. - q * .035;                      // light bends most at the rounded rim
    vec3 g = vec3(soft(p + bend * 1.14).r, soft(p + bend).g, soft(p + bend * .86).b);  // and splits into colour
    g = mix(g, vec3(.020, .062, .075), .67 - .25 * curve);

    vec2 to = light - p; float facing = max(dot(side, normalize(to)), 0.);
    float edge = exp(d / 1.6);
    g += vec3(1., .95, .86) * edge * (.10 + .75 * facing * facing);                    // bright edge towards the light
    g += vec3(.75, .92, 1.) * edge * .22 * max(dot(side, -normalize(to)), 0.);         // cool edge on the far side
    g += vec3(1., .93, .82) * curve * facing * .13;
    float sweep = dot(q, vec2(.82, .57)) - (light.x - box[i].x) * .55;
    g += vec3(1.) * (exp(-sweep * sweep / 5200.) * .050 + exp(-pow(sweep - 105., 2.) / 420.) * .028);  // reflections
    c = mix(c, g, seen * cover);
  }
  color = vec4(c, 1.);
}`;

  class Backdrop {
    constructor(canvas, photo) {
      this.canvas = canvas;
      this.photo = photo;
      const gl = this.gl = canvas.getContext("webgl2", { antialias: false, alpha: false, powerPreference: "low-power" });
      if (!gl) throw new Error("WebGL 2 is not available");
      this.scene = this.program(SCENE, ["photo", "res", "t", "scroll", "shape"]);
      this.glass = this.program(GLASS, ["scene", "size", "light", "ratio", "count", "box", "look"]);
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      this.loadPhoto();
      this.texture = gl.createTexture();
      this.target = gl.createFramebuffer();
      this.quality = 1;
      this.painted = -1;
      this.boxes = new Float32Array(MAX_CARDS * 4);
      this.looks = new Float32Array(MAX_CARDS * 2);
      this.resize();
    }

    loadPhoto() {
      const gl = this.gl;
      gl.activeTexture(gl.TEXTURE1);
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, this.photo);
      gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.activeTexture(gl.TEXTURE0);
    }

    program(fragment, names) {
      const gl = this.gl, program = gl.createProgram();
      [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, fragment]].forEach(([type, source]) => {
        const shader = gl.createShader(type);
        gl.shaderSource(shader, source);
        gl.compileShader(shader);
        if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
        gl.attachShader(program, shader);
      });
      gl.bindAttribLocation(program, 0, "p");
      gl.linkProgram(program);
      return { program, at: Object.fromEntries(names.map((n) => [n, gl.getUniformLocation(program, n)])) };
    }

    resize() {
      const gl = this.gl;
      this.width = document.documentElement.clientWidth;   // without the scrollbar
      this.height = innerHeight;
      this.ratio = Math.min(devicePixelRatio || 1, TOUCH ? 1 : 1.5) * Math.max(this.quality, 0.7);
      this.canvas.width = Math.round(this.width * this.ratio);
      this.canvas.height = Math.round(this.height * this.ratio);
      const scale = Math.min(1, (TOUCH ? 900 : 1500) * this.quality / Math.max(this.width, this.height));
      this.sceneWidth = Math.max(2, Math.round(this.width * scale));
      this.sceneHeight = Math.max(2, Math.round(this.height * scale));
      gl.bindTexture(gl.TEXTURE_2D, this.texture);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, this.sceneWidth, this.sceneHeight, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.MIRRORED_REPEAT);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.MIRRORED_REPEAT);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.target);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, this.texture, 0);
      this.painted = -1;
    }

    // The scenery moves slowly, so about 40 pictures a second are plenty, or every frame while the page moves.
    paintScene(seconds, scroll) {
      const gl = this.gl, { program, at } = this.scene;
      if (this.painted >= 0 && seconds - this.painted < 0.024 && Math.abs(scroll - this.paintedScroll) < 0.0002) return;
      this.paintedScroll = scroll;
      this.painted = seconds;
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.target);
      gl.viewport(0, 0, this.sceneWidth, this.sceneHeight);
      gl.useProgram(program);
      gl.uniform2f(at.res, this.sceneWidth, this.sceneHeight);
      gl.uniform1f(at.t, seconds + 40);
      gl.uniform1i(at.photo, 1);
      gl.uniform1f(at.shape, this.photo.naturalWidth / this.photo.naturalHeight);
      gl.uniform1f(at.scroll, scroll);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      gl.generateMipmap(gl.TEXTURE_2D);
    }

    draw(seconds, scroll, cards, light) {
      const gl = this.gl, { program, at } = this.glass;
      this.paintScene(seconds, scroll);
      cards.forEach((c, i) => {
        this.boxes.set([c.x + c.w / 2, c.y + c.h / 2, c.w / 2, c.h / 2], i * 4);
        this.looks.set([c.radius, c.seen], i * 2);
      });
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.viewport(0, 0, this.canvas.width, this.canvas.height);
      gl.useProgram(program);
      gl.uniform1i(at.scene, 0);
      gl.uniform2f(at.size, this.width, this.height);
      gl.uniform2f(at.light, light.x, light.y);
      gl.uniform1f(at.ratio, this.ratio);
      gl.uniform1i(at.count, cards.length);
      gl.uniform4fv(at.box, this.boxes);
      gl.uniform2fv(at.look, this.looks);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }

    // If a computer struggles, draw a slightly softer picture instead of stuttering.
    keepSmooth(ms) {
      if (ms > 250) return;
      this.total = (this.total || 0) + ms;
      this.frames = (this.frames || 0) + 1;
      if (this.frames < 40) return;
      const average = this.total / this.frames;
      this.total = this.frames = 0;
      if (average > 24 && this.quality > 0.45) {
        this.quality *= 0.8;
        this.resize();
      }
    }
  }

  class GlassCards {
    static SELECTOR = ".val-hero, .chart-card, .tip-card, .mini-stat, .panel, .stat, .listing-card, " +
      ".filter-bar, .auth-card, .audience__item, .audience-card, .empty, .sidebar, " +
      ".fig, .rail, .big, .rows article, .q, .facts, .phone, .folds article, .ledger, .plans article, .methods";

    constructor() {
      this.states = new WeakMap();
      this.find();
      new MutationObserver(() => this.find(true)).observe(document.body, { childList: true, subtree: true });
    }

    find(later = false) {
      this.cards = [...document.querySelectorAll(GlassCards.SELECTOR)]
        .filter((el) => !el.parentElement.closest(GlassCards.SELECTOR));
      this.cards.forEach((el) => {
        if (this.states.has(el)) return;
        const still = CALM || el.matches(".sidebar, .rail") || (later && el.closest("#tips"));
        this.states.set(el, { seen: still ? 1 : 0, still, wait: 0, radius: parseFloat(getComputedStyle(el).borderTopLeftRadius) || 0 });
      });
    }

    // Moves every card one step and returns the ones on screen, for the glass to be drawn behind.
    step(ms) {
      const places = this.cards.map((el) => el.getBoundingClientRect());
      const visible = [];
      let turn = 0;
      this.cards.forEach((el, i) => {
        const s = this.states.get(el), r = places[i], shift = s.shift || 0;
        const y = r.top - shift;
        if (!s.still) {
          if (y > innerHeight + 60) { s.shown = false; s.seen = 0; }       // below the screen: ready to glide in again
          else if (!s.shown && y < innerHeight * 0.96) { s.shown = true; s.wait = 70 * turn++; }
          if (s.shown && s.seen < 1) {
            if (s.wait > 0) s.wait -= ms;
            else s.seen = Math.min(1, s.seen + ms / 850);
          }
          const eased = 1 - Math.pow(1 - s.seen, 4);
          s.shift = s.seen < 1 ? 64 * (1 - eased) : 0;
          s.fade = eased;
          if (s.drawn !== s.seen) {
            el.style.transform = s.seen < 1 ? `translate3d(0, ${s.shift.toFixed(2)}px, 0)` : "";
            el.style.opacity = s.seen < 1 ? eased.toFixed(3) : "";
            s.drawn = s.seen;
          }
        }
        const top = y + (s.shift || 0);
        if (top < innerHeight + 60 && top + r.height > -60 && r.width && visible.length < MAX_CARDS) {
          visible.push({ x: r.left, y: top, w: r.width, h: r.height, radius: s.radius, seen: s.still ? 1 : s.fade });
        }
      });
      return visible;
    }
  }

  class Stage {
    constructor(canvas, photo) {
      this.backdrop = new Backdrop(canvas, photo);
      this.cards = new GlassCards();
      this.light = { x: innerWidth * 0.25, y: -80 };
      this.pointer = null;
      this.scroll = 0;
      document.documentElement.classList.add("has-glass");
      addEventListener("resize", () => { this.backdrop.resize(); this.request(); });
      addEventListener("scroll", () => this.request(), { passive: true });
      addEventListener("pointermove", (e) => { if (e.pointerType === "mouse") this.pointer = e; }, { passive: true });
      document.addEventListener("visibilitychange", () => this.request());
      canvas.addEventListener("webglcontextlost", () => {
        this.stopped = true;
        document.documentElement.classList.remove("has-glass");
        canvas.remove();
      });
      this.request();
    }

    request() {
      if (this.waiting || this.stopped || document.hidden) return;
      this.waiting = true;
      requestAnimationFrame((now) => this.frame(now));
    }

    frame(now) {
      this.waiting = false;
      if (this.stopped) return;
      const ms = Math.min(now - (this.last || now - 16), 200), ease = 1 - Math.exp(-ms / 160), glide = 1 - Math.exp(-ms / 260);
      if (this.last) this.backdrop.keepSmooth(now - this.last);
      this.last = now;
      const room = Math.max(document.documentElement.scrollHeight - innerHeight, 1);
      const scrolled = Math.min(Math.max(scrollY / room, 0), 1);
      this.scroll = CALM ? scrolled : this.scroll + (scrolled - this.scroll) * glide;
      // the light drifts by itself, follows the mouse, and slides as the page scrolls
      const seconds = CALM ? 0 : now / 1000;
      const x = this.pointer ? this.pointer.clientX : innerWidth * (0.35 + 0.25 * Math.sin(seconds * 0.23) + 0.35 * this.scroll);
      const y = this.pointer ? this.pointer.clientY - 120 : -80;
      this.light.x += (x - this.light.x) * ease * 0.6;
      this.light.y += (y - this.light.y) * ease * 0.6;
      if (CALM) this.backdrop.painted = -1;
      this.backdrop.draw(seconds, this.scroll, this.cards.step(ms), this.light);
      if (!CALM) this.request();
    }
  }

  const canvas = document.getElementById("backdrop");
  if (canvas) {
    const giveUp = (reason) => { console.warn("Still background used:", reason); canvas.remove(); };
    const photo = new Image();
    photo.onload = () => {
      try { window.stage = new Stage(canvas, photo); } catch (err) { giveUp(err.message); }
    };
    photo.onerror = () => giveUp("the photo did not load");
    photo.src = canvas.dataset.photo;
  }
})();
