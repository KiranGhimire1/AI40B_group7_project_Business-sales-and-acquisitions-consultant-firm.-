/* The moving Himalayan scene behind the app, and the glass cards in front of it.
   Flight decides where the camera is: tight on the summit at the top of the page, then flying backwards
   over the ranges, fast down the valley and out onto a meadow by the river at the end.
   Backdrop films that from three pictures and draws it on the page. Wherever a card is, it bends,
   blurs and lights the picture the way thick polished glass would.
   GlassCards tells it where the cards are and glides them in as the page scrolls.
   power.js says how much of this the computer can take. On weak computers LightScene moves plain
   pictures instead, the cards are flat dark panels, and nothing at all is drawn while the page rests. */
(function () {
  "use strict";

  const CALM = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const TOUCH = matchMedia("(pointer: coarse)").matches;
  const MAX_CARDS = 28;

  const clamp = (x) => Math.min(1, Math.max(0, x));

  const VERTEX = `#version 300 es
in vec2 p; void main() { gl_Position = vec4(p, 0., 1.); }`;

  // ---------- the scenery ----------
  const SCENE = `#version 300 es
precision highp float;
uniform sampler2D valley, peak, river, movement, beast, grain;
uniform vec4 land, bank;        // what the camera sees of the valley and the river picture: centre x, top, width, height
uniform vec4 walker;            // where the elephant is on the screen: left, top, width, height
uniform vec2 res, lean; uniform float t, scroll, fast, arrive, shape;
out vec4 color;

const vec4 PEAK = vec4(.5202, .055, .4798, .09);   // where the summit close-up sits inside the valley picture

float pm(float x) { return mod((34. * x + 1.) * x, 289.); }
float hash(vec2 p) { p = mod(floor(p + .5), 289.); return fract(pm(pm(p.x) + p.y) / 41.); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  return textureLod(grain, (i + f * f * (3. - 2. * f) + .5) / 256., 0.).r;       // random dots, prepared once
}
float fbm(vec2 p) { float s = 0., a = .5; for (int i = 0; i < WAVES; i++) { s += a * noise(p); p = p * 2.03 + 7.1; a *= .5; } return s * .9375 / (1. - 2. * a); }

// The picture with its fine detail brought out.
vec3 crisp(sampler2D s, vec2 at, vec2 dx, vec2 dy) {
  vec3 c = textureGrad(s, at, dx, dy).rgb;
  if (EASY) return c;
  return c + (c - textureGrad(s, at, dx * 3.2, dy * 3.2).rgb) * .42;
}
// Water and mist drift one way for ever: two copies take turns, so there is never a jump.
vec3 drift(sampler2D s, vec2 at, vec2 way, float speed, vec2 dx, vec2 dy) {
  float a = fract(t * speed), b = fract(a + .5);
  return mix(crisp(s, at - way * (b - .5), dx, dy), crisp(s, at - way * (a - .5), dx, dy), 1. - abs(2. * a - 1.));
}

vec3 theValley(vec2 q) {
  vec2 at = vec2(land.x + (q.x - .5) * land.z, land.y + q.y * land.w);
  at.x += lean.x * (q.y * q.y - .25) * .012 * land.z;                              // near things shift more than far ones
  vec2 dx = dFdx(at), dy = dFdy(at);
  float trees = smoothstep(.24, .5, at.y);
  at += trees * .00045 * vec2(sin(t * 1.3 + at.y * 210. + at.x * 31.), .3 * sin(t * 1.1 + at.x * 90.));
  vec3 c = crisp(valley, at, dx, dy);

  vec2 pu = (at - PEAK.xy) / PEAK.zw;
  vec2 rim = smoothstep(vec2(0.), vec2(.10, .14), pu) * vec2(1., smoothstep(1., .82, pu.y));
  float closeUp = rim.x * rim.y * smoothstep(1., .75, land.z);
  if (closeUp > .004) c = mix(c, crisp(peak, clamp(pu, 0., 1.), dx / PEAK.zw, dy / PEAK.zw), closeUp);

  // the mist lying in the valley drifts, and the stream runs
  if (at.y > .13 && at.y < .78) {
    vec3 around = textureGrad(valley, at, dx * 22., dy * 22.).rgb;
    float light = dot(around, vec3(.33)), pale = max(around.r, max(around.g, around.b)) - min(around.r, min(around.g, around.b));
    float mist = smoothstep(.17, .06, pale) * smoothstep(.26, .46, light) * smoothstep(.13, .17, at.y) * smoothstep(.78, .72, at.y);
    if (mist > .01) c = mix(c, drift(valley, at, vec2(.030, -.0022), .055, dx, dy), mist);
  }
  float stream = at.y > .75 ? textureLod(movement, vec2(at.x, (at.y - .75) * 4.), 0.).b : 0.;
  if (stream > .01) c = mix(c, drift(valley, at, vec2(.010, .0030), .55, dx, dy) * 1.05, stream);

  // lamps in the villages flicker
  float lamp = smoothstep(.12, .32, c.r - c.b) * smoothstep(.14, .16, at.y) * smoothstep(.31, .28, at.y);
  c += c * lamp * (.5 + .5 * sin(t * 1.7 + hash(floor(at * vec2(300., 900.))) * 40.));

  // the first sun moves over the snow, and wind lifts it off the summit
  float snow = smoothstep(.46, .78, dot(c, vec3(.33))) * smoothstep(.115, .10, at.y) * smoothstep(.075, .085, at.y);
  c *= 1. + snow * vec3(.17, .07, .0) * (.5 + .5 * sin(t * .4 + at.x * 9.));
  vec2 s = vec2(at.x - .7455, (at.y - .0856) / shape);
  if (s.x > -.005 && s.x < .16 && abs(s.y) < .05) {
    float along = s.x / .13, wide = .0016 + s.x * .13;
    float body = fbm(vec2(s.x * 75. - t * 1.5, s.y * 260. + sin(t * .7 + s.x * 40.) * .6));
    float line = (s.y + s.x * .14) / wide;
    c = mix(c, vec3(1., .90, .87), smoothstep(.36, .78, body) * exp(-line * line) * smoothstep(1., .1, along) * smoothstep(-.004, .003, s.x) * .75);
  }
  // thin high cloud
  if (at.y > .092) return c;
  float high = fbm(vec2(at.x * 6. + t * .024, at.y * 62. + .6 * fbm(at * vec2(8., 22.) - t * .014)));
  return mix(c, vec3(.99, .80, .82), smoothstep(.52, .84, high) * smoothstep(.092, .05, at.y) * .40);
}

vec3 theRiver(vec2 q) {
  vec2 at = vec2(bank.x + (q.x - .5) * bank.z, bank.y + q.y * bank.w);
  at.x += lean.x * (q.y * q.y - .25) * .014 * bank.z;
  vec2 dx = dFdx(at), dy = dFdy(at);
  vec3 moves = textureLod(movement, at, 0.).rgb;
  float gust = noise(vec2(at.x * 3.2 - t * .55, at.y * 7. + t * .1)), blade = sin(t * 2.3 + at.x * 260. + at.y * 90.);
  at += moves.g * vec2(.0007 * blade + .0022 * (gust - .5), .0004 * sin(t * 1.9 + at.x * 170.)) * smoothstep(.2, .7, at.y);
  vec3 c = crisp(river, at, dx, dy);
  c *= 1. + moves.g * smoothstep(.45, .7, at.y) * (gust - .5) * .20;               // wind over the grass
  if (moves.r > .01) {
    c = mix(c, drift(river, at, vec2(.017, .0035), .60, dx, dy) * 1.03, moves.r);
    float glint = noise(vec2(at.x * 240. - t * 5., at.y * 420.)) * noise(vec2(at.x * 90. - t * 2.2, at.y * 200.));
    c += moves.r * smoothstep(.42, .7, glint) * .30;
  }
  // mist on the far hills
  if (at.y < .24 || at.y > .50) return c;
  float mist = fbm(vec2(at.x * 4. - t * .022, at.y * 15. + .3 * sin(t * .06)));
  c = mix(c, vec3(.80, .83, .88), smoothstep(.48, .86, mist) * smoothstep(.24, .34, at.y) * smoothstep(.50, .38, at.y) * .55);
  return c;
}

void main() {
  vec2 p = vec2(gl_FragCoord.x / res.x, 1. - gl_FragCoord.y / res.y);
  float wide = res.x / res.y, x = (p.x - .5) * wide;
  // Ground near the bottom of the screen is closer: larger, and it settles back as it moves away.
  float close = p.y * p.y * .15 * fast;
  vec2 q = vec2(.5 + (p.x - .5) * (1. - close), p.y - close * .35 * (1. - p.y));

  // One place seen in two pictures. Mist hides the change between them.
  float there = step(1., arrive);
  if (arrive > 0. && arrive < 1.) {
    float veil = fbm(vec2(x * 1.7 - t * .05, p.y * 3.1 + t * .02));
    there = smoothstep(veil - .22, veil + .22, arrive * 1.5 - .25);
  }
  vec3 c = vec3(0.);
  if (there < 1.) c = theValley(q);
  if (there > 0.) c = mix(c, theRiver(q), there);

  // Mist rushes towards the horizon while the page scrolls, which is what makes it feel like flying.
  float hidden = 4. * arrive * (1. - arrive);
  vec2 m0 = vec2(x, p.y - .30);
  for (int i = 0; i < (EASY ? 2 : 3); i++) {
    if (i > 0 && fast + hidden < .02) break;                                     // one thin layer is enough while the camera rests
    float k = float(i), far = exp(scroll * (1.6 + k * 1.5));
    vec2 m = m0 * far * vec2(1.3, 3.8) / (1. + k * .35) + vec2(-t * (.030 + k * .020), k * 7.3 + .2 * sin(t * .09 + k));
    float body = smoothstep(.48, .86, fbm(m)), band = smoothstep(.10, .42, p.y) * smoothstep(1.12, .62, p.y);
    c = mix(c, mix(vec3(.60, .68, .80), vec3(.76, .82, .83), scroll), body * band * min(.05 + .30 * fast + .42 * hidden, .62) * (1. - k * .16));
  }

  // griffons circling
  float sky = max(smoothstep(.55, .25, scroll), smoothstep(.6, 1., arrive) * .8);
  if (sky > 0. && p.y < .55) for (int i = 0; i < 5; i++) {
    float k = float(i), a = t * (.16 + k * .013) + k * 1.9;
    vec2 b = vec2(x - .34 * sin(a) - .18 * sin(t * .05 + k), p.y - .17 - .03 * k - .03 * cos(a * 1.3)) / (.011 + .002 * k);
    float wing = abs(b.x), flap = .30 * sin(t * (3. + k * .4) + k * 2.) * smoothstep(-.2, .8, sin(t * .5 + k));
    float line = abs(b.y + (.34 + flap) * wing - .42 * wing * wing);
    c = mix(c, vec3(.05, .08, .13), smoothstep(.17, .07, line + wing * .07) * step(wing, 1.) * .8 * sky);
  }

  // rhododendron petals in the wind
  if (arrive > .5) for (int i = 0; i < 9; i++) {
    float k = float(i), life = fract(t * (.045 + .006 * k) + k * .37), turn = t * (1.6 + .3 * k) + k;
    vec2 d = vec2(x - (life * 1.5 - .75) * wide, p.y - .34 - .07 * k - life * .16 - .035 * sin(t * .8 + k * 2.));
    float cs = cos(turn), sn = sin(turn);
    d = vec2(d.x * cs - d.y * sn, (d.x * sn + d.y * cs) / (.35 + .5 * abs(sin(turn * .7))));
    c = mix(c, mix(vec3(.86, .22, .46), vec3(1., .62, .76), .5 + .5 * sn), smoothstep(1., .72, length(d) / (.0038 + .0006 * mod(k, 4.))) * (arrive - .5) * 1.8);
  }

  if (walker.z > 0.) {
    vec2 e = (p - walker.xy) / walker.zw;
    if (e.x > 0. && e.x < 1. && e.y > 0. && e.y < 1.) { vec4 b = texture(beast, e); c = c * (1. - b.a) + b.rgb; }
  }

  c = mix(vec3(dot(c, vec3(.3, .59, .11))), c, 1.08) * mix(1., 1.10, smoothstep(.2, .6, scroll) * (1. - arrive));
  color = vec4(c + (hash(gl_FragCoord.xy + fract(t) * 91.) - .5) * .010, 1.);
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
    vec3 g = soft(p + bend);
    if (!EASY) g = vec3(soft(p + bend * 1.14).r, g.g, soft(p + bend * .86).b);         // and splits into colour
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

  // ---------- the camera ----------
  /* The camera flies backwards. Each stop says how much of the valley picture is in view and where.
     At the end the stone bridge is in both pictures, so the camera lines the two bridges up,
     swaps one picture for the other behind mist, and keeps pulling back without a break. */
  class Flight {
    static VALLEY = 2160 / 6467;                       // width / height of the valley picture
    static RIVER = 16 / 9;
    static SUMMIT = { x: 0.7455, y: 0.0856 };
    static BRIDGE = { valley: { x: 0.34, y: 0.83 }, river: { x: 0.287, y: 0.628 } };
    static LANDING = 0.76;                             // how far down the page the pictures start to swap

    constructor(aspect) {
      const V = Flight.VALLEY;
      this.aspect = aspect;
      this.full = Math.min(1, aspect / Flight.RIVER);
      const start = 0.27, open = Math.min(1, 0.42 * aspect / V), landing = this.over(0);
      const height = (w) => w * V / aspect, middle = (top, w) => top + height(w) / 2;
      const right = Math.min(0.19, 0.11 * aspect);     // the summit rises to the right of the headline, above the card
      this.stops = [
        { at: 0, w: start, x: Flight.SUMMIT.x - right * start, y: middle(Math.max(0, Flight.SUMMIT.y - (aspect > 1 ? 0.21 : 0.30) * height(start)), start) },
        { at: 0.30, w: open, x: 0.5 + (1 - open) * 0.35, y: middle(0.035, open) },
        { at: Flight.LANDING, w: landing.valley.w, x: landing.valley.x, y: landing.valley.y + landing.valley.h / 2 },
      ];
    }

    static smooth(x) { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); }

    /** A path through the stops with no corners in it. */
    path(key, s) {
      const p = this.stops, i = s < p[1].at ? 0 : 1, a = p[i], b = p[i + 1], gap = b.at - a.at;
      const value = (stop) => (key === "w" ? Math.log(stop.w) : stop[key]);
      const before = (value(p[1]) - value(p[0])) / (p[1].at - p[0].at), after = (value(p[2]) - value(p[1])) / (p[2].at - p[1].at);
      const turn = before * after > 0 ? 2 * before * after / (before + after) : 0;
      const from = i ? turn : before * 0.7, to = i ? after * 0.25 : turn;
      const u = Math.min(1, (s - a.at) / gap), u2 = u * u, u3 = u2 * u;
      const v = (2 * u3 - 3 * u2 + 1) * value(a) + (u3 - 2 * u2 + u) * gap * from + (3 * u2 - 2 * u3) * value(b) + (u3 - u2) * gap * to;
      return key === "w" ? Math.exp(v) : v;
    }

    /** Both pictures, lined up on the bridge. pull: 0 when the swap starts, 1 at the end of the page. */
    over(pull) {
      const { valley, river } = Flight.BRIDGE, keep = (v, w) => Math.min(1 - w / 2, Math.max(w / 2, v));
      const w = this.full * (0.84 + 0.16 * pull), h = w * Flight.RIVER / this.aspect;
      const x = keep(0.42 + 0.08 * pull, w), top = (1 - h) * (this.aspect > Flight.RIVER ? 1 : 0.92);
      const sx = (river.x - x) / w + 0.5, sy = (river.y - top) / h;
      const vw = Math.min(1, Math.max(0.5, w * 0.945)), vh = vw * Flight.VALLEY / this.aspect;
      return { river: { x, y: top, w, h }, valley: { x: keep(valley.x - (sx - 0.5) * vw, vw), y: Math.min(1 - vh, valley.y - sy * vh), w: vw, h: vh } };
    }

    /** Everything the picture needs to know for a place on the page, 0 (top) to 1 (end). */
    look(s) {
      const { LANDING, smooth } = Flight;
      const pull = smooth((s - LANDING) / (1 - LANDING)), both = this.over(pull);
      const land = both.valley;
      if (s < LANDING) {
        land.w = Math.min(1, this.path("w", s));
        land.h = land.w * Flight.VALLEY / this.aspect;
        land.x = Math.min(1 - land.w / 2, Math.max(land.w / 2, this.path("x", s)));
        land.y = Math.min(1 - land.h, Math.max(0, this.path("y", s) - land.h / 2));
      }
      return { land, bank: both.river, arrive: smooth((s - LANDING) / 0.13), fast: smooth((s - 0.12) / 0.22) * smooth((0.93 - s) / 0.2) };
    }
  }

  class Backdrop {
    constructor(canvas) {
      this.canvas = canvas;
      const gl = this.gl = canvas.getContext("webgl2", { antialias: false, alpha: false, powerPreference: "high-performance" });
      if (!gl) throw new Error("WebGL 2 is not available");
      this.prepare();
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      Backdrop.PICTURES.forEach((name) => this.show(name));
      this.makeGrain();
      this.texture = gl.createTexture();
      this.target = gl.createFramebuffer();
      this.quality = 1;
      this.painted = -1;
      this.boxes = new Float32Array(MAX_CARDS * 4);
      this.looks = new Float32Array(MAX_CARDS * 2);
      this.resize();
    }

    /** Writes the two drawing programs. The easy ones look nearly the same for about half the work. */
    prepare() {
      this.easy = window.Power.level !== "full";
      this.scene = this.program(SCENE, ["valley", "peak", "river", "movement", "beast", "grain",
        "land", "bank", "walker", "res", "lean", "t", "scroll", "fast", "arrive", "shape"]);
      this.glass = this.program(GLASS, ["scene", "size", "light", "ratio", "count", "box", "look"]);
    }

    simplify() {
      [this.scene, this.glass].forEach(({ program }) => this.gl.deleteProgram(program));
      this.prepare();
      this.resize();
    }

    /** Gives all graphics memory back. */
    close() {
      const release = this.gl.getExtension("WEBGL_lose_context");
      if (release) release.loseContext();
      this.canvas.remove();
    }

    static PICTURES = ["valley", "peak", "river", "movement", "beast"];   // texture 1, 2, 3...

    /** Hands a picture to the graphics card. Until it has arrived, one see-through dot stands in for it. */
    show(name, picture = null) {
      const gl = this.gl, slot = 1 + Backdrop.PICTURES.indexOf(name), detailed = picture && name !== "beast";
      this.textures = this.textures || {};
      gl.activeTexture(gl.TEXTURE0 + slot);
      gl.bindTexture(gl.TEXTURE_2D, this.textures[name] || (this.textures[name] = gl.createTexture()));
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, name === "beast");
      if (picture) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, this.fit(picture));
      else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, detailed ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
      if (detailed) gl.generateMipmap(gl.TEXTURE_2D);
      gl.activeTexture(gl.TEXTURE0);
      this.painted = -1;
    }

    /** A sheet of random dots. All the mist, cloud and wind in the scene is made from it. */
    makeGrain() {
      const gl = this.gl, dots = new Uint8Array(256 * 256).map(() => Math.random() * 256);
      gl.activeTexture(gl.TEXTURE0 + Backdrop.PICTURES.length + 1);
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, 256, 256, 0, gl.RED, gl.UNSIGNED_BYTE, dots);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.activeTexture(gl.TEXTURE0);
    }

    /** Phones get a smaller copy of very large pictures. */
    fit(picture) {
      const most = Math.min(this.gl.getParameter(this.gl.MAX_TEXTURE_SIZE), TOUCH ? 4096 : 8192);
      const scale = most / Math.max(picture.width, picture.height);
      if (scale >= 1) return picture;
      const copy = document.createElement("canvas");
      copy.width = Math.round(picture.width * scale);
      copy.height = Math.round(picture.height * scale);
      copy.getContext("2d").drawImage(picture, 0, 0, copy.width, copy.height);
      return copy;
    }

    program(fragment, names) {
      const gl = this.gl, program = gl.createProgram();
      const level = `#define EASY ${this.easy}\n#define WAVES ${this.easy ? 2 : 4}\n`;
      fragment = fragment.replace("precision highp", `${level}precision highp`);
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
      this.ratio = (this.easy ? 0.85 : Math.min(devicePixelRatio || 1, TOUCH ? 1.5 : 2)) * this.quality;
      this.canvas.width = Math.round(this.width * this.ratio);
      this.canvas.height = Math.round(this.height * this.ratio);
      const scale = Math.min(1, (this.easy ? 1280 : TOUCH ? 1400 : 2560) / Math.max(this.canvas.width, this.canvas.height));
      this.sceneWidth = Math.max(2, Math.round(this.canvas.width * scale));
      this.sceneHeight = Math.max(2, Math.round(this.canvas.height * scale));
      gl.bindTexture(gl.TEXTURE_2D, this.texture);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, this.sceneWidth, this.sceneHeight, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.MIRRORED_REPEAT);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.MIRRORED_REPEAT);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.target);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, this.texture, 0);
      this.flight = new Flight(this.width / this.height);
      this.painted = -1;
    }

    // The scenery moves slowly, so about 40 pictures a second are plenty, or every frame while the page moves.
    paintScene(seconds, scroll, lean, walker) {
      const gl = this.gl, { program, at } = this.scene;
      if (this.painted >= 0 && seconds - this.painted < 0.024 && Math.abs(scroll - this.paintedScroll) < 0.0002) return;
      this.paintedScroll = scroll;
      this.painted = seconds;
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.target);
      gl.viewport(0, 0, this.sceneWidth, this.sceneHeight);
      gl.useProgram(program);
      gl.uniform2f(at.res, this.sceneWidth, this.sceneHeight);
      Backdrop.PICTURES.forEach((name, i) => gl.uniform1i(at[name], i + 1));
      gl.uniform1i(at.grain, Backdrop.PICTURES.length + 1);
      const { land, bank, arrive, fast } = this.flight.look(this.landed ? scroll : Math.min(scroll, Flight.LANDING));
      if (walker) this.show("beast", walker.picture);
      gl.uniform4f(at.land, land.x, land.y, land.w, land.h);
      gl.uniform4f(at.bank, bank.x, bank.y, bank.w, bank.h);
      gl.uniform4f(at.walker, ...(walker ? walker.box : [0, 0, 0, 0]));
      gl.uniform2f(at.lean, lean.x, lean.y);
      gl.uniform1f(at.t, seconds + 40);
      gl.uniform1f(at.scroll, scroll);
      gl.uniform1f(at.fast, fast);
      gl.uniform1f(at.arrive, arrive);
      gl.uniform1f(at.shape, Flight.VALLEY);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      gl.generateMipmap(gl.TEXTURE_2D);
    }

    draw(seconds, scroll, cards, light, lean, walker) {
      const gl = this.gl, { program, at } = this.glass;
      this.paintScene(seconds, scroll, lean, walker);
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
  }

  // ---------- the light scene ----------
  /* The same flight for computers without a good graphics card. The browser only has to move and
     stretch three pictures, and it does not have to do even that while the page rests. */
  class LightScene {
    static PEAK = { x: 0.5202, y: 0.055, w: 0.4798, h: 0.09 };   // where the summit close-up sits inside the valley picture
    static ORDER = ["valley", "peak", "river"];

    constructor() {
      this.light = true;
      this.place = document.createElement("div");
      this.place.id = "scenery";
      this.place.setAttribute("aria-hidden", "true");
      document.body.prepend(this.place);
      this.pictures = {};
      this.resize();
    }

    show(name, picture) {
      if (!LightScene.ORDER.includes(name)) return;
      picture.alt = "";
      this.pictures[name] = picture;
      this.place.append(...LightScene.ORDER.map((n) => this.pictures[n]).filter(Boolean));
      this.drawn = null;
    }

    resize() {
      this.width = document.documentElement.clientWidth;
      this.height = innerHeight;
      this.flight = new Flight(this.width / this.height);
      this.drawn = null;
    }

    /** Puts a picture on the screen. view: the part of it that fills the screen. inside: a smaller part of the scene. */
    put(name, view, opacity, inside = { x: 0, y: 0, w: 1, h: 1 }) {
      const picture = this.pictures[name];
      if (!picture) return;
      picture.style.visibility = opacity > 0.004 ? "visible" : "hidden";
      if (opacity <= 0.004) return;
      const wide = this.width / view.w, tall = this.height / view.h;
      const left = (inside.x - view.x + view.w / 2) * wide, top = (inside.y - view.y) * tall;
      picture.style.opacity = opacity.toFixed(3);
      picture.style.transform = `translate3d(${left.toFixed(2)}px, ${top.toFixed(2)}px, 0) ` +
        `scale(${(wide * inside.w / picture.naturalWidth).toFixed(5)}, ${(tall * inside.h / picture.naturalHeight).toFixed(5)})`;
    }

    draw(seconds, scroll, cards, light, lean, walker) {
      const place = this.landed ? scroll : Math.min(scroll, Flight.LANDING);
      if (place !== this.drawn) {
        this.drawn = place;
        const { land, bank, arrive } = this.flight.look(place);
        this.put("valley", land, arrive < 1 ? 1 : 0);
        this.put("peak", land, arrive < 1 ? clamp((1 - land.w) * 4) : 0, LightScene.PEAK);
        this.put("river", bank, arrive);
      }
      this.placeWalker(walker);
    }

    placeWalker(walker) {
      if (!walker) {
        if (this.walker) this.walker.style.visibility = "hidden";
        return;
      }
      const { picture, box: [left, top, width] } = walker;
      if (this.walker !== picture) this.place.append(this.walker = picture);
      picture.style.visibility = "visible";
      picture.style.width = `${(width * this.width).toFixed(1)}px`;
      picture.style.transform = `translate3d(${(left * this.width).toFixed(1)}px, ${(top * this.height).toFixed(1)}px, 0)`;
    }
  }

  /* Watches the time between two pictures. A single slow moment (loading, another program) does not
     count: the computer has to be too slow for two rounds in a row. */
  class Pace {
    static SLOW = { full: 30, medium: 45 };            // milliseconds for one picture

    constructor() { this.restart(); }

    restart() {
      this.quietUntil = performance.now() + 1500;      // starting up is always slow
      this.rounds = 0;
      this.times = [];
    }

    /** Notes one time and says whether this level is too much for the computer. */
    tooSlow(ms) {
      if (performance.now() < this.quietUntil || ms > 2000) return false;
      this.times.push(ms);
      const total = this.times.reduce((sum, time) => sum + time, 0);
      if (this.times.length < 45 && (total < 1500 || this.times.length < 4)) return false;
      const middle = this.times.sort((a, b) => a - b)[this.times.length >> 1];
      this.times = [];
      this.rounds = middle > Pace.SLOW[window.Power.level] ? this.rounds + 1 : 0;
      return this.rounds > 1;
    }
  }

  class GlassCards {
    static SELECTOR = ".val-hero, .chart-card, .tip-card, .mini-stat, .panel, .stat, .listing-card, " +
      ".filter-bar, .auth-card, .audience__item, .audience-card, .empty, .sidebar, " +
      ".fig, .rail, .big, .rows article, .q, .facts, .phone, .folds article, .ledger, .plans article, .methods";

    constructor(changed) {
      this.states = new WeakMap();
      this.find();
      new MutationObserver(() => { this.find(true); changed(); }).observe(document.body, { childList: true, subtree: true });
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
      this.moving = false;
      this.cards.forEach((el, i) => {
        const s = this.states.get(el), r = places[i], shift = s.shift || 0;
        const y = r.top - shift;
        if (!s.still) {
          if (y > innerHeight + 60) { s.shown = false; s.seen = 0; }       // below the screen: ready to glide in again
          else if (!s.shown && y < innerHeight * 0.96) { s.shown = true; s.wait = 70 * turn++; }
          if (s.shown && s.seen < 1) {
            if (s.wait > 0) s.wait -= ms;
            else s.seen = Math.min(1, s.seen + ms / 850);
            this.moving = true;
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
    constructor(canvas) {
      this.canvas = canvas;
      this.cards = new GlassCards(() => this.request());
      this.light = { x: innerWidth * 0.25, y: -80 };
      this.pointer = null;
      this.lean = { x: 0, y: 0 };                      // the view leans a little with the mouse
      this.scroll = 0;
      this.pace = new Pace();
      this.choosePainter();
      addEventListener("resize", () => { this.backdrop.resize(); this.request(); });
      addEventListener("scroll", () => this.request(), { passive: true });
      addEventListener("pointermove", (e) => { if (e.pointerType === "mouse") this.pointer = e; }, { passive: true });
      document.addEventListener("visibilitychange", () => { this.last = 0; this.pace.restart(); this.request(); });
      new ResizeObserver(() => this.request()).observe(document.body);
    }

    /** The graphics card if the computer has a good one, plain pictures if not. */
    choosePainter() {
      if (window.Power.level !== "light") {
        try {
          this.backdrop = new Backdrop(this.canvas);
          this.canvas.addEventListener("webglcontextlost", () => { if (!this.backdrop.light) this.goLight(); });
          return;
        } catch (error) {
          console.warn("Light scene used:", error.message);
        }
      }
      this.goLight();
    }

    goLight() {
      while (window.Power.level !== "light") window.Power.lower();
      document.documentElement.classList.remove("has-glass");
      const old = this.backdrop;
      this.backdrop = new LightScene();
      if (old) {
        old.close();
        this.fill();
      } else this.canvas.remove();
    }

    /** Loads the pictures: first what the top of the page needs, then the place where the flight ends. */
    async fill() {
      const { backdrop } = this, bring = (names) => Promise.all(names.map(async (name) => {
        const picture = await load(name);
        if (backdrop === this.backdrop) backdrop.show(name, picture);
      }));
      await bring(["valley", "peak"]);
      if (backdrop !== this.backdrop) return;
      (backdrop.place || this.canvas).classList.add("ready");
      document.documentElement.classList.add("scene-ready");
      document.documentElement.classList.toggle("has-glass", !backdrop.light);
      this.request();
      await bring(backdrop.light ? ["river"] : ["river", "movement"]);
      backdrop.landed = true;
      this.pace.restart();
      this.request();
    }

    slowDown() {
      if (window.Power.level === "full") {
        window.Power.lower();
        this.backdrop.simplify();
      } else if (this.backdrop.quality === 1) {
        this.backdrop.quality = 0.7;                   // a softer picture is the last step before the light scene
        this.backdrop.resize();
      } else this.goLight();
      this.pace.restart();
    }

    /** Asks for the next picture. With a wait, the computer rests until then; a scroll still gets through at once. */
    request(wait = 0) {
      clearTimeout(this.timer);
      if (wait > 10) {
        this.timer = setTimeout(() => this.request(), wait - 8);
        return;
      }
      if (this.waiting || document.hidden) return;
      this.waiting = true;
      requestAnimationFrame((now) => this.frame(now));
    }

    /** On pages without the parade the elephant is part of the scenery, so the glass bends it too. */
    walkElephant(seconds) {
      if (!window.Elephant || document.querySelector(".parade") || this.scroll < 0.8 || !this.backdrop.landed) return null;
      if (!this.elephant) {
        if (!this.calling) {
          this.calling = true;
          window.Elephant.load()
            .then((elephant) => { this.elephant = elephant; this.request(); }, (err) => console.warn(err.message));
        }
        return null;
      }
      const { Elephant } = window, wide = innerWidth / innerHeight;
      const tall = Math.min(0.42, 0.5 * wide), width = tall * Elephant.WIDTH / Elephant.HEIGHT / wide;
      if (!CALM) this.elephant.walk(seconds);
      const left = CALM ? 0.4 : (this.elephant.distance(width) + width * 0.6) % (1 + width * 1.2) - width;
      const rise = Math.max(0, 1 - this.scroll) * 1.6; // it is still further down while the camera arrives
      return { picture: this.elephant.draw(), box: [left, 0.93 - tall * Elephant.FEET + rise, width, tall] };
    }

    /** How long the scene may wait for its next picture. Clouds need fewer pictures than scrolling. */
    rest(scrolled) {
      if (Math.abs(scrolled - this.scroll) > 0.0002 || this.cards.moving) return 0;
      if (this.walking) return 20;
      return this.backdrop.easy ? 40 : 30;
    }

    frame(now) {
      this.waiting = false;
      const { backdrop } = this;
      const room = Math.max(document.documentElement.scrollHeight - innerHeight, 1);
      const scrolled = clamp(scrollY / room), rest = this.rest(scrolled), gap = now - this.last;
      if (this.last && !backdrop.light) {
        if (gap < rest - 9) { this.request(rest - gap); return; }
        if (this.pace.tooSlow(rest ? gap - rest + 6 : gap)) this.slowDown();
      }
      const ms = this.last ? Math.min(gap, 200) : 16, ease = 1 - Math.exp(-ms / 160), glide = 1 - Math.exp(-ms / 260);
      this.last = now;
      this.scroll = CALM || Math.abs(scrolled - this.scroll) < 0.0002 ? scrolled : this.scroll + (scrolled - this.scroll) * glide;
      // the light drifts by itself, follows the mouse, and slides as the page scrolls
      const seconds = CALM ? 0 : now / 1000;
      const x = this.pointer ? this.pointer.clientX : innerWidth * (0.35 + 0.25 * Math.sin(seconds * 0.23) + 0.35 * this.scroll);
      const y = this.pointer ? this.pointer.clientY - 120 : -80;
      this.light.x += (x - this.light.x) * ease * 0.6;
      this.light.y += (y - this.light.y) * ease * 0.6;
      if (CALM) this.backdrop.painted = -1;
      if (this.pointer && !CALM) {
        this.lean.x += (this.pointer.clientX / innerWidth - 0.5 - this.lean.x) * ease * 0.35;
      }
      const cards = this.cards.step(ms), walker = this.walkElephant(ms / 1000);
      this.walking = Boolean(walker) && !CALM;
      this.backdrop.draw(seconds, this.scroll, cards, this.light, this.lean, walker);
      const resting = CALM || this.backdrop.light;     // these only draw when something moves
      if (!resting || this.cards.moving || this.walking || this.scroll !== scrolled) this.request(this.backdrop.light ? 0 : this.rest(scrolled));
      else this.last = 0;
    }
  }

  const canvas = document.getElementById("backdrop");

  const load = (name) => new Promise((done, fail) => {
    const picture = new Image();
    picture.onload = () => done(picture);
    picture.onerror = () => fail(new Error(`${name} did not load`));
    picture.src = window.Power.picture(name);
  });
  if (canvas) {
    window.stage = new Stage(canvas);
    window.stage.fill().catch((err) => console.warn("Plain background used:", err.message));
  }
})();
