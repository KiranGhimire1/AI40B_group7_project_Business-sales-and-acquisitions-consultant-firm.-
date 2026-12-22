/* Living photographs. One small WebGL shader moves the clouds, raises the beam,
   adds rain, and turns the storm into sunrise. If a photo is not in static/img/landing yet, the same
   landscape is drawn in code instead. If WebGL is missing, the <img> underneath shows. */
(() => {
  const AR = 1376 / 768;
  const FOOT = [0.668, 0.585];            // foot of the beam inside valley-storm.jpg
  const VS = 'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}';
  const NOISE = `float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
// whole-number hash: neighbouring cells always agree, so clouds have no seams
float pm(float x){return mod((34.*x+1.)*x,289.);}
float hi(vec2 p){p=mod(floor(p+.5),289.);return fract(pm(pm(p.x)+p.y)/41.);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hi(i),hi(i+vec2(1,0)),f.x),mix(hi(i+vec2(0,1)),hi(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<4;i++){s+=a*n(p);p=p*2.03+7.1;a*=.5;}return s;}
`;
  // Landscapes drawn once into a texture, then treated exactly like a photo
  const BAKE = `
precision highp float;
uniform vec2 res,foot; uniform float day;
#define t 6.
${NOISE}// ---- drawn landscapes, used until the photos are in place ----
float ridge(float x,float k,float f){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*(1.-abs(2.*n(vec2(x*f+k*17.3,k*5.1))-1.));f*=2.07;a*=.47;}return s;}
vec3 clouds(vec2 u,vec3 sky,vec3 dark,vec3 lit){
  vec2 q=vec2(u.x*2.6,u.y*4.6+u.x*.5); float w=fbm(q*.8+vec2(t*.018,-t*.006));
  vec2 k=q*1.35+w*2.1+vec2(t*.03,0.); float f=fbm(k), g=fbm(k+vec2(.10,-.20));
  vec3 c=mix(sky,dark,smoothstep(.28,.62,f)); return c+lit*smoothstep(.0,.20,f-g)*(.35+.65*smoothstep(.62,.3,f));}
vec3 land(vec2 u,float day){
  float x=u.x*1.79, fx=foot.x*1.79;
  vec3 night=clouds(u,mix(vec3(.03,.10,.20),vec3(.20,.36,.50),smoothstep(.0,.52,u.y)),vec3(.018,.045,.09),vec3(.20,.33,.45));
  vec3 morn=mix(vec3(.36,.58,.84),vec3(1.,.80,.62),smoothstep(.0,.44,u.y)); morn+=vec3(.9,.5,.25)*exp(-length(vec2(x-.35,(u.y-.44)*1.6))/.35)*.45;
  morn=mix(morn,vec3(1.,.88,.80),smoothstep(.56,.8,fbm(vec2(x*2.2+t*.01,u.y*13.)))*.35);
  vec3 c=mix(night,morn,day);
  float pk=.47-.17*ridge(x,1.,1.7); if(u.y>pk){float sn=smoothstep(.12,.02,u.y-pk+.05*n(vec2(x*26.,u.y*40.)));float side=smoothstep(.42,.6,n(vec2(x*17.+u.y*22.,u.y*9.)));
    vec3 snow=mix(mix(vec3(.44,.50,.68),vec3(1.,.83,.70),side),vec3(.60,.62,.76),1.-sn);c=mix(c,mix(mix(c,vec3(.17,.29,.42),.55),snow,day),smoothstep(0.,.003,u.y-pk));}
  for(int i=0;i<5;i++){float k=float(i),v=abs(x-fx);
    float y=.50+k*.055+(i>2?.13-.34*min(v,.75)*(k-2.)*.5:0.)-(.15-.012*k)*ridge(x,k+3.,1.5+k*.35);
    float m=smoothstep(0.,.0025,u.y-y); float d=k/4.;
    vec3 nc=mix(vec3(.075,.15,.235),vec3(.008,.016,.03),pow(d,.7)); vec3 dc=mix(vec3(.56,.62,.76),vec3(.10,.16,.13),pow(d,.8));
    float tex=fbm(vec2(x*30.,u.y*46.)+k*9.); nc*=.72+.6*tex; dc*=.75+.5*tex; dc+=vec3(.35,.20,.08)*smoothstep(.5,.75,tex)*smoothstep(1.1,.0,x)*d;
    float mist=exp(-(u.y-y)*mix(26.,13.,day))*0.; mist=smoothstep(.0,.16,u.y-y)*(1.-d)*.55;
    vec3 l=mix(mix(nc,vec3(.11,.20,.30),mist),mix(dc,vec3(.86,.84,.86),mist*1.2),day); c=mix(c,l,m);}
  // the town
  vec2 tp=vec2(x-fx,(u.y-.645)*1.25); float den=exp(-dot(tp*vec2(1.,2.7),tp*vec2(1.,2.7))/.045);
  for(int i=0;i<2;i++){float g=i==0?95.:170.;vec2 q=vec2(x,u.y*1.12)*g+vec2(0.,x*7.),id=floor(q),f=fract(q)-.5;f-=(vec2(h(id),h(id+3.7))-.5)*.6;
    float on=step(1.-den*.62,h(id+9.1))*step(.575,u.y); float b=.5+.7*h(id+5.);
    vec3 wl=mix(vec3(1.,.55,.20),vec3(1.,.82,.55),h(id+2.));
    c+=wl*on*b*(exp(-dot(f,f)*38.)*1.25+exp(-dot(f,f)*7.)*.20)*(1.-day)*(.86+.14*sin(t*1.5+h(id)*40.));
    float hs=on*step(abs(f.x),.26)*step(abs(f.y),.20); c=mix(c,mix(vec3(.80,.72,.64),vec3(.62,.40,.30),h(id+4.)),hs*day*.75);}
  c+=vec3(.55,.24,.07)*den*.20*(1.-day)*step(.55,u.y);
  return c;}
vec3 fields(vec2 u){
  float x=u.x*1.79; vec3 c=clouds(u,mix(vec3(.10,.19,.27),vec3(.55,.66,.70),smoothstep(0.,.46,u.y)),vec3(.07,.12,.17),vec3(.36,.44,.48));
  for(int i=0;i<3;i++){float k=float(i),y=.42+k*.045-.12*ridge(x,k+8.,1.6);float m=smoothstep(0.,.004,u.y-y);vec3 l=mix(vec3(.21,.33,.37),vec3(.05,.15,.11),k/2.)*(.75+.5*fbm(vec2(x*24.,u.y*40.)));c=mix(c,mix(l,vec3(.5,.6,.63),smoothstep(0.,.14,u.y-y)*.4*(1.-k*.4)),m);}
  float y=.60-.10*sin(x*1.55-.7)-.05*n(vec2(x*2.2,3.)); 
  if(u.y>y){float dep=(u.y-y)/(1.02-y); float wob=.10*fbm(vec2(x*3.2,dep*2.4))+.035*sin(x*5.+dep*5.); float z=pow(dep+wob*(.3+dep),.72)*17.; float id=floor(z),f=fract(z);
    vec3 g=mix(vec3(.12,.30,.10),vec3(.33,.52,.16),h(vec2(id,2.)))*(.70+.55*n(vec2(x*160./(1.+dep*2.),z*26.))); g=mix(g,vec3(.44,.58,.60),step(.76,h(vec2(id,7.)))*.55*smoothstep(.2,.5,f));
    float wall=smoothstep(.80,.88,f); g=mix(g,vec3(.045,.10,.045),wall); g+=vec3(.20,.26,.09)*smoothstep(.10,.0,f); g*=.55+.6*fbm(vec2(x*1.3+1.,dep*2.)); c=mix(c,g,smoothstep(0.,.004,u.y-y));}
  return c;}
void main(){vec2 u=gl_FragCoord.xy/res;gl_FragColor=vec4(day<-.5?fields(u):land(u,day),1.);}`;
  const FS = `
precision highp float;
//DEFS
uniform sampler2D A,B; uniform vec2 res,foot; uniform vec4 fit;
uniform float t,beam,dawn,rain,horizon;
${NOISE}// the photo has a thin beam painted in; fill it from its neighbours so we can draw a live one
vec3 S(vec2 u){vec3 c=texture2D(A,u).rgb;if(hasBeam>.5&&drawn<.5){float d=abs(u.x-foot.x);float m=(1.-smoothstep(.007,.016,d))*smoothstep(.17,.22,u.y)*(1.-smoothstep(.59,.62,u.y));if(m>0.){vec3 k=.5*(texture2D(A,u-vec2(.024,0.)).rgb+texture2D(A,u+vec2(.024,0.)).rgb);c=mix(c,k,m);}}return c;}
void main(){
  vec2 px=vec2(gl_FragCoord.x,res.y-gl_FragCoord.y), u=(px+fit.xy)/fit.zw;
  float sky=1.-smoothstep(horizon-.17,horizon,u.y);
  vec2 fl=(vec2(.055,.0)+(vec2(fbm(u*vec2(5.,8.)+t*.015),fbm(u*vec2(5.,8.)+31.-t*.012))-.47)*.12)*sky;
  float a=fract(t*.045),b=fract(a+.5);
  vec3 c=mix(S(u-fl*(a-.5)),S(u-fl*(b-.5)),abs(1.-2.*a));
  float lum=dot(c,vec3(.3,.55,.15));
  float win=smoothstep(.45,.85,c.r)*step(c.b,c.r*.72)*(1.-sky);
  c*=1.+win*.4*sin(t*1.7+h(floor(u*110.))*50.);
  float fz=pow(max(0.,sin(t*.43+1.)),260.);
  c+=c*fz*.8*sky*fbm(u*3.+4.)*hasBeam;
  if(beam>0.){
    float dx=(u.x-foot.x)*1.79, ad=abs(dx), up=foot.y-u.y;
    float reach=smoothstep(0.,.05,beam*1.15-up)*smoothstep(-.012,.01,up);
    float flow=.78+.34*n(vec2(dx*30.,u.y*5.+t*1.1));
    vec3 col=vec3(1.,.17,.12)*(exp(-ad/.010)*.75+exp(-ad/.045)*.26)*flow+vec3(1.,.82,.74)*exp(-dx*dx/.0000075)*.95;
    c+=col*reach;
    float bs=.88+.12*sin(t*.9);
    c+=(lum*2.3+.03)*vec3(1.35,.16,.10)*exp(-ad/.15)*sky*smoothstep(0.,.8,beam)*bs;
    float r=length(vec2(dx,(u.y-foot.y)*1.5));
    c+=vec3(1.,.27,.15)*(exp(-r/.022)*.9+exp(-r/.085)*.32)*min(beam*3.,1.)*bs;
    c+=lum*vec3(2.2,.35,.2)*exp(-r/.17)*(1.-sky)*beam;
  }
  if(rain>0.){
    vec2 q=px/res.y; float s=0.;
    for(int i=0;i<2;i++){float k=float(i)+1.;vec2 g=vec2(q.x*85.*k+q.y*9.,q.y*2.6*k+t*(2.6+k));vec2 id=vec2(floor(g.x),0.);g.y+=h(id+k)*9.;float o=h(vec2(id.x,floor(g.y))+k*3.);s+=step(.93,o)*smoothstep(.5,.0,abs(fract(g.x)-.5))*smoothstep(0.,.5,fract(g.y))*smoothstep(1.,.75,fract(g.y));}
    c+=s*vec3(.55,.68,.85)*.13*rain;
  }
#if hasDawn
  if(dawn>0.){
    vec3 m=texture2D(B,u).rgb;
    float e=dawn*1.7-.35+(fbm(u*4.)-.5)*.5-(u.y-.4)*.3;
    c=mix(c,m,max(smoothstep(.2,.7,e),smoothstep(.92,1.,dawn)));
  }
#endif
  c+=(h(px+fract(t)*91.)-.5)*.028;
  gl_FragColor=vec4(c,1.);
}`;

  const KIND = {
    hero:     { hasBeam: 1, horizon: .5,  rain: 1,  foot: FOOT },
    terraces: {     hasBeam: 0, horizon: .44, rain: .8, foot: [.5, .5] },
    dawn:     { hasBeam: 1, horizon: .5, rain: 1, foot: FOOT }
  };
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const coarse = matchMedia('(pointer: coarse)').matches;
  const load = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; });

  // Where the photo sits, so the beam always lands in the gap we leave for it
  function place(kind, w, h) {
    const [fx, fy] = KIND[kind].foot;
    const tx = kind === 'hero' ? w * (w > 980 ? .565 : .7) : kind === 'dawn' ? w * (w > 980 ? .66 : .6) : w * .5;
    const W = Math.max(w, h * AR, tx / fx, (w - tx) / (1 - fx)), H = W / AR;
    const x = Math.min(Math.max(fx * W - tx, 0), W - w), y = (H - h) * .5;
    return { x, y, W, H, footX: fx * W - x, footY: fy * H - y };
  }

  class Scene {
    constructor(cv) {
      this.cv = cv; this.kind = cv.dataset.scene; this.k = KIND[this.kind];
      this.photo = cv.dataset.photo; this.endPhoto = cv.dataset.photoEnd; this.hasDawn = this.kind === 'dawn';
      this.beam = this.kind === 'hero' && !calm ? 0 : this.k.hasBeam; this.dawn = 0; this.on = false; this.q = 1; this.t0 = performance.now();
      // the hero starts now, the others when the visitor gets near them
      this.ready = new Promise(go => {
        if (this.kind === 'hero') return go();
        const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { io.disconnect(); go(); } }, { rootMargin: '150% 0px' });
        io.observe(cv);
      }).then(() => this.init()).catch(() => cv.remove());
    }
    async init() {
      const gl = this.gl = this.cv.getContext('webgl', { antialias: false, alpha: true, powerPreference: 'low-power' });
      if (!gl) throw 0;
      const urls = this.hasDawn ? [this.photo, this.endPhoto] : [this.photo, this.photo];
      const imgs = urls.every(Boolean) ? await Promise.all(urls.map(load)).catch(() => []) : [];
      this.drawn = !imgs.length;
      const build = fs => {
        const pr = gl.createProgram();
        for (const [ty, src] of [[gl.VERTEX_SHADER, VS], [gl.FRAGMENT_SHADER, fs]]) {
          const s = gl.createShader(ty); gl.shaderSource(s, src); gl.compileShader(s);
          if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) { console.warn(gl.getShaderInfoLog(s)); throw 0; }
          gl.attachShader(pr, s);
        }
        gl.bindAttribLocation(pr, 0, 'p'); gl.linkProgram(pr); gl.useProgram(pr); return pr;
      };
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      const texture = (slot, fill) => {
        gl.activeTexture(gl.TEXTURE0 + slot); const x = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x); fill();
        for (const [a, b] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, a, b);
        return x;
      };
      if (this.drawn) {
        const bp = build(BAKE), w = coarse ? 1280 : 1920, h = Math.round(w / AR), at = n => gl.getUniformLocation(bp, n), fb = gl.createFramebuffer();
        gl.uniform2f(at('res'), w, h); gl.uniform2fv(at('foot'), this.k.foot); gl.viewport(0, 0, w, h);
        const days = this.kind === 'terraces' ? [-1] : this.hasDawn ? [0, 1] : [0];
        // draw into textures that are not being read (slot 2), then hand them to slots 0 and 1
        const made = days.map(d => {
          const x = texture(2, () => gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null));
          gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, x, 0);
          gl.uniform1f(at('day'), d); gl.drawArrays(gl.TRIANGLES, 0, 3); return x;
        });
        gl.bindFramebuffer(gl.FRAMEBUFFER, null);
        [0, 1].forEach(i => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, made[i] || made[0]); });
      } else imgs.forEach((im, i) => texture(i, () => gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, im)));
      const pr = build(FS.replace('//DEFS', `#define hasBeam ${this.k.hasBeam}.\n#define drawn ${this.drawn ? 1 : 0}.\n#define hasDawn ${this.hasDawn ? 1 : 0}`));
      this.u = {}; for (const n of ['A', 'B', 'res', 'foot', 'fit', 't', 'beam', 'dawn', 'rain', 'horizon']) this.u[n] = gl.getUniformLocation(pr, n);
      gl.uniform1i(this.u.A, 0); gl.uniform1i(this.u.B, 1); gl.uniform2fv(this.u.foot, this.k.foot);
      gl.uniform1f(this.u.horizon, this.drawn ? .35 : this.k.horizon);
      this.ok = true;
      new ResizeObserver(() => this.size()).observe(this.cv); this.size();
      new IntersectionObserver(([e]) => { this.on = e.isIntersecting; if (this.on) this.tick(); }).observe(this.cv);
      this.cv.classList.add('lit');
    }
    size() {
      const w = this.cv.clientWidth, h = this.cv.clientHeight; if (!w || !h) return;
      const d = (coarse ? .8 : Math.min(devicePixelRatio, 1.25)) * this.q;
      this.cv.width = w * d; this.cv.height = h * d; this.p = place(this.kind, w, h); this.d = d;
      this.gl.viewport(0, 0, this.cv.width, this.cv.height); this.draw();
    }
    draw() {
      if (!this.ok || !this.p) return;
      const { gl, u, p, d } = this;
      gl.uniform2f(u.res, this.cv.width, this.cv.height);
      gl.uniform4f(u.fit, p.x * d, p.y * d, p.W * d, p.H * d);
      gl.uniform1f(u.t, calm ? 6 : (performance.now() - this.t0) / 1000 + 6);
      gl.uniform1f(u.beam, this.beam * (1 - Math.min(this.dawn * 1.6, 1))); gl.uniform1f(u.dawn, this.dawn);
      gl.uniform1f(u.rain, calm ? 0 : this.k.rain * (1 - Math.min(this.dawn * 2, 1)));
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
    // if frames come slowly, draw a slightly softer picture instead of stuttering
    pace(ms) {
      if (ms > 400) return;
      this.sum = (this.sum || 0) + ms; this.cnt = (this.cnt || 0) + 1;
      if (this.cnt < 12) return;
      const avg = this.sum / this.cnt; this.sum = this.cnt = 0;
      if (avg > (coarse ? 55 : 26) && this.q > .45) { this.q *= .8; this.size(); }
    }
    tick() {
      if (this.busy || calm) return this.draw(); this.busy = true; let last = 0;
      const gap = coarse ? 40 : 15;       // about 25 frames a second on phones
      const f = now => { if (!this.on || document.hidden) { this.busy = false; return; } if (now - last > gap) { if (last) this.pace(now - last); last = now; this.draw(); } requestAnimationFrame(f); };
      requestAnimationFrame(f);
    }
  }
  window.SCENES = {}; window.placePhoto = place;
  document.querySelectorAll('canvas[data-scene]').forEach(c => { SCENES[c.dataset.scene] = new Scene(c); });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) Object.values(SCENES).forEach(s => s.on && s.tick()); });
})();
