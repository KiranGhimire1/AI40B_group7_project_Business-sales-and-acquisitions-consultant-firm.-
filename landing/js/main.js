/* Page behaviour: language, hero sequence, scroll scenes, sample dashboard, menu, payment picker. */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const { t, n } = I18N, root = document.documentElement;
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const rupees = v => { let s = String(Math.round(v)), a = s.slice(-3), b = s.slice(0, -3); return 'Rs ' + (b ? b.replace(/\B(?=(\d\d)+$)/g, ',') + ',' : '') + a; };
  const tween = (ms, f, ease = x => 1 - (1 - x) ** 4) => { if (calm || document.hidden) return f(1); const s = performance.now(); (function k(now) { const p = clamp((now - s) / ms); f(ease(p)); if (p < 1) requestAnimationFrame(k); })(s); };

  // Links into the Flask app
  $$('[data-app]').forEach(a => { a.href = BIZZ.app + a.getAttribute('href'); });

  /* ---- hero ---- */
  const DAILY = [52, 58, 61, 55, 66, 78, 84, 96, 100, 92, 81, 60, 54, 49, 57, 62, 58, 51, 47, 55, 63, 60, 52, 49, 58, 66, 61, 55, 63, 70];
  $('.bars').innerHTML = DAILY.map((h, i) => `<i style="height:${h}%;--i:${i}"></i>`).join('');
  function roll() { const e = $('[data-roll]'); if (I18N.lang === 'en') e.innerHTML = [...e.textContent].map((c, i) => c === ' ' ? '&nbsp;' : `<span class="ch" style="--i:${i}">${c}</span>`).join(''); }
  function thread() {
    const hero = $('.hero'), svg = $('.thread'), w = hero.clientWidth, h = hero.clientHeight, card = $('.fig');
    if (w <= 980) return;
    const p = placePhoto('hero', w, h), x2 = card.offsetLeft, y2 = card.offsetTop + card.offsetHeight * .8;
    const d = `M${p.footX},${p.footY} C${p.footX + 20},${p.footY + 90} ${x2 - 110},${y2 + 40} ${x2},${y2}`;
    svg.setAttribute('viewBox', `0 0 ${w} ${h}`); $$('path', svg).forEach(e => { e.setAttribute('d', d); e.setAttribute('pathLength', 1); });
  }
  const S = window.SCENES;
  S.hero?.ready.then(() => { if (!calm) tween(1500, v => { S.hero.beam = v; }, x => x * x * (3 - 2 * x)); });

  /* ---- sample dashboard (November figures match the rest of the page) ---- */
  const DATA = {
    sales:  { v: [2680000, 2910000, 3840000, 6150000, 4260000, 4400000], rows: [['loc.0', .40], ['loc.1', .36], ['loc.2', .24]] },
    profit: { v: [350000, 410000, 630000, 1170000, 681600, 710000], rows: [['loc.0', .44], ['loc.1', .34], ['loc.2', .22]] },
    ads:    { v: [3.1, 3.3, 3.8, 4.6, 4.2, 4.3], rows: [['Facebook', 1.05], ['Instagram', .98], ['TikTok', .88]] }
  };
  let m = 'sales', mo = 4, ys = null, shown = 0, big = 0;
  const wave = $('.wave'), months = $('.months');
  months.innerHTML = [0, 1, 2, 3, 4, 5].map(i => `<button type="button" data-i="${i}" aria-pressed="${i === mo}"><span class="mv"></span><span class="ml"></span></button>`).join('');
  const goal = () => { const v = DATA[m].v, lo = Math.min(...v), hi = Math.max(...v); return v.map(x => 1 - (x - lo) / (hi - lo)); };
  const curve = p => p.slice(1).reduce((s, [x, y], i) => { const [a, b] = p[i], c = (x - a) * .45; return s + `C${a + c},${b} ${x - c},${y} ${x},${y}`; }, `M${p[0]}`);
  function paint() {
    const w = wave.clientWidth, h = wave.clientHeight, top = 82, bot = h - 88, P = ys.map((y, i) => [w * (i + .5) / 6, top + y * (bot - top)]);
    const real = curve(P.slice(0, 5)), next = curve(P.slice(4));
    $('.w-line').setAttribute('d', real); $('.w-glow').setAttribute('d', real); $('.w-next').setAttribute('d', next);
    $('.w-fill').setAttribute('d', real + next.replace(/^M[^C]*/, '') + `L${P[5][0]},${h - 40}L${P[0][0]},${h - 40}Z`);
    $('.w-dot').setAttribute('cx', P[mo][0]); $('.w-dot').setAttribute('cy', P[mo][1]);
    $$('.mv').forEach((e, i) => { e.style.top = P[i][1] - 50 + 'px'; });
    for (const e of [$('.w-line'), $('.w-glow')]) { e.setAttribute('pathLength', 1); e.style.strokeDasharray = shown < 1 ? '1 1' : 'none'; e.style.strokeDashoffset = 1 - shown; }
    $('.w-next').style.opacity = $('.w-dot').style.opacity = clamp((shown - .9) * 10);
    $('#wc rect').setAttribute('width', (w + 40) * clamp(shown * 1.1 - .08));
  }
  const show = v => m === 'ads' ? 'Rs ' + v.toFixed(2) : rupees(v);
  function write(count) {
    const D = DATA[m], v = D.v[mo];
    $$('.months button').forEach((b, i) => {
      b.setAttribute('aria-pressed', i === mo); const x = D.v[i];
      $('.mv', b).innerHTML = `${i === 3 || i === 5 ? `<em>${t('tag.' + i)}</em>` : ''}${n(m === 'ads' ? x.toFixed(1) : (x / 1e5).toFixed(1))}<small>${m === 'ads' ? '×' : 'L'}</small>`;
      $('.ml', b).textContent = t('mo.' + i); b.setAttribute('aria-label', `${t('mf.' + i)}: ${n(show(x))}`);
    });
    $('#big-s').textContent = t('big.' + m).replace('{m}', t('mf.' + mo));
    const from = big; big = v; const el = $('#big-n');
    if (count) tween(600, p => { if (big === v) el.textContent = n(show(from + (v - from) * p)); }); else el.textContent = n(show(v));
    const max = Math.max(...D.rows.map(r => r[1]));
    const rows = $('.rows'); if (rows.children.length !== 3) rows.innerHTML = '<article class="glass"><p><span></span></p><b></b><u><i></i></u></article>'.repeat(3);
    D.rows.forEach(([k, s], i) => { const a = rows.children[i]; $('span', a).textContent = t(k); $('b', a).textContent = n(show(v * s)); $('i', a).style.width = s / max * 100 + '%'; });
  }
  const title = () => I18N.lines($('#live-title'), t('live.' + m));
  $$('.rail button').forEach((b, i, all) => {
    b.tabIndex = i ? -1 : 0;
    b.onclick = () => { m = b.dataset.m; all.forEach(x => { x.setAttribute('aria-selected', x === b); x.tabIndex = x === b ? 0 : -1; }); title(); write(false); const a = ys, g = goal(); tween(800, p => { ys = a.map((y, j) => y + (g[j] - y) * p); paint(); }); };
    b.onkeydown = e => { const d = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key]; if (d) { e.preventDefault(); const x = all[(i + d + all.length) % all.length]; x.focus(); x.click(); } };
  });
  months.onclick = e => { const b = e.target.closest('button'); if (b) { mo = +b.dataset.i; write(true); paint(); } };

  /* ---- things that appear once ---- */
  $$('.bento, .plans').forEach(g => [...g.children].forEach((c, i) => c.style.setProperty('--i', i)));
  $$('.fall, .days').forEach(g => [...g.children].forEach((c, i) => { c.style.setProperty('--i', i); $('i', c)?.style.setProperty('--i', i); $('b', c)?.style.setProperty('--i', i); }));
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return; io.unobserve(e.target); e.target.classList.add('seen');
    if (e.target.classList.contains('live')) tween(1700, p => { shown = p; paint(); }, x => x * x * (3 - 2 * x));
  }), { threshold: .18 });
  $$('.rise, .live').forEach(e => io.observe(e));

  /* ---- scroll-tied scenes ---- */
  const gather = $('.gather'), dawn = $('.dawn'); let queued = false;
  const prog = e => { const r = e.getBoundingClientRect(); return clamp(-r.top / (r.height - innerHeight)); };
  function scroll() {
    queued = false; root.classList.toggle('scrolled', scrollY > innerHeight * .7);
    gather.style.setProperty('--p', calm ? 1 : prog(gather).toFixed(4));
    const s = S.dawn; if (s) { const p = calm ? 1 : clamp((prog(dawn) - .06) / .72); if (p !== s.dawn) { s.dawn = p; if (!s.busy) s.draw(); } }
  }
  addEventListener('scroll', () => { if (!queued) { queued = true; requestAnimationFrame(scroll); } }, { passive: true });

  /* ---- photos that open ---- */
  const folds = $$('.folds article'), open = a => folds.forEach(x => x.classList.toggle('open', x === a));
  folds.forEach(a => { a.onmouseenter = a.onfocus = a.onclick = () => open(a); });

  /* ---- payment picker ---- */
  let pm = 'esewa'; const radios = $$('[data-pm]'); const how = () => { $('.how').textContent = t('pm.' + pm); };
  radios.forEach((b, i) => {
    b.tabIndex = i ? -1 : 0;
    b.onclick = () => { pm = b.dataset.pm; radios.forEach(x => { x.setAttribute('aria-checked', x === b); x.tabIndex = x === b ? 0 : -1; }); how(); };
    b.onkeydown = e => { const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (d) { e.preventDefault(); const x = radios[(i + d + radios.length) % radios.length]; x.focus(); x.click(); } };
  });
  const prices = () => $$('[data-price]').forEach(e => { const p = BIZZ.prices[e.dataset.price]; e.textContent = p == null ? t('pr.soon') : `${n(rupees(p))} ${t('pr.month')}`; });

  /* ---- menu ---- */
  const menu = $('#menu'), burger = $('.burger');
  const toggle = on => { menu.classList.toggle('on', on); menu.inert = !on; burger.setAttribute('aria-expanded', on); document.body.style.overflow = on ? 'hidden' : ''; };
  burger.onclick = () => toggle(!menu.classList.contains('on'));
  menu.onclick = e => { if (e.target.closest('a')) toggle(false); };
  addEventListener('keydown', e => { if (e.key === 'Escape' && menu.classList.contains('on')) { toggle(false); burger.focus(); } });

  /* ---- language ---- */
  const setLang = l => { document.body.classList.remove('swap'); void document.body.offsetWidth; document.body.classList.add('swap'); I18N.set(l); };
  $$('[data-lang]').forEach(b => { b.onclick = () => setLang(b.dataset.lang); });
  $('[data-lang-flip]').onclick = () => setLang(I18N.lang === 'en' ? 'ne' : 'en');
  addEventListener('langchange', () => { title(); write(false); how(); prices(); thread(); });

  ys = goal(); if (calm) shown = 1;
  I18N.start(); roll(); paint(); scroll();
  new ResizeObserver(() => { paint(); thread(); scroll(); }).observe(root);
  document.fonts?.ready.then(thread);
})();
