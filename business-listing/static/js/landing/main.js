/* Landing page behaviour. Each class looks after one part of the page;
   LandingPage at the bottom creates them all. Needs i18n.js and scene.js first. */

/** Small helpers shared by the classes below. */
class Page {
  static REDUCED_MOTION = matchMedia('(prefers-reduced-motion: reduce)').matches;

  static find(selector, root = document) { return root.querySelector(selector); }

  static findAll(selector, root = document) { return [...root.querySelectorAll(selector)]; }

  static clamp(value, low = 0, high = 1) { return Math.min(high, Math.max(low, value)); }

  static easeOut(x) { return 1 - (1 - x) ** 4; }

  static easeInOut(x) { return x * x * (3 - 2 * x); }

  /** Nepali digit grouping: 4260000 -> "Rs 42,60,000". Same rule as Rupees.full() in Python. */
  static rupees(value) {
    const digits = String(Math.round(value));
    const lastThree = digits.slice(-3);
    const rest = digits.slice(0, -3).replace(/\B(?=(\d\d)+$)/g, ',');
    return `Rs ${rest ? `${rest},` : ''}${lastThree}`;
  }

  /** Calls step(0..1) on every frame for `duration` ms. */
  static animate(duration, step, ease = Page.easeOut) {
    if (Page.REDUCED_MOTION || document.hidden) { step(1); return; }
    const start = performance.now();
    const frame = (now) => {
      const progress = Page.clamp((now - start) / duration);
      step(ease(progress));
      if (progress < 1) requestAnimationFrame(frame);
    };
    frame(start);
  }

  /** Arrow keys move between buttons in a tab list or radio group. */
  static arrowKeys(buttons) {
    const moves = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 };
    buttons.forEach((button, i) => button.addEventListener('keydown', (event) => {
      const move = moves[event.key];
      if (!move) return;
      event.preventDefault();
      const next = buttons[(i + move + buttons.length) % buttons.length];
      next.focus();
      next.click();
    }));
  }

  /** Marks one button as chosen and makes it the only one Tab can reach. */
  static choose(buttons, chosen, attribute) {
    buttons.forEach((button) => {
      button.setAttribute(attribute, button === chosen);
      button.tabIndex = button === chosen ? 0 : -1;
    });
  }
}


/** Hero: the beam lands, a line runs into the card, and the bars grow. */
class Hero {
  static DAILY_SALES = [52, 58, 61, 55, 66, 78, 84, 96, 100, 92, 81, 60, 54, 49, 57,
                        62, 58, 51, 47, 55, 63, 60, 52, 49, 58, 66, 61, 55, 63, 70];

  constructor() {
    this.section = Page.find('.hero');
    this.card = Page.find('.fig');
    this.line = Page.find('.thread');
    Page.find('.bars').innerHTML = Hero.DAILY_SALES
      .map((height, i) => `<i style="height:${height}%;--i:${i}"></i>`).join('');
    this.dropBeam();
  }

  dropBeam() {
    const scene = window.SCENES.hero;
    if (!scene || Page.REDUCED_MOTION) return;
    scene.ready.then(() => Page.animate(1500, (p) => { scene.beam = p; }, Page.easeInOut));
  }

  /** Splits the big number into characters so they can appear one by one. */
  splitNumber() {
    if (I18N.lang !== 'en') return;
    const number = Page.find('[data-roll]');
    number.innerHTML = [...number.textContent]
      .map((char, i) => (char === ' ' ? '&nbsp;' : `<span class="ch" style="--i:${i}">${char}</span>`))
      .join('');
  }

  /** The curve from the foot of the beam to the card. Hidden on small screens. */
  drawLine() {
    const { clientWidth: width, clientHeight: height } = this.section;
    if (width <= 980) return;
    const { footX, footY } = placePhoto('hero', width, height);
    const endX = this.card.offsetLeft;
    const endY = this.card.offsetTop + this.card.offsetHeight * 0.8;
    const curve = `M${footX},${footY} C${footX + 20},${footY + 90} ${endX - 110},${endY + 40} ${endX},${endY}`;
    this.line.setAttribute('viewBox', `0 0 ${width} ${height}`);
    Page.findAll('path', this.line).forEach((path) => {
      path.setAttribute('d', curve);
      path.setAttribute('pathLength', 1);
    });
  }
}


/** The interactive sample dashboard: pick a measure or a month. */
class SampleDashboard {
  // November matches the figures used on the rest of the page.
  static DATA = {
    sales: {
      months: [2680000, 2910000, 3840000, 6150000, 4260000, 4400000],
      shares: [['loc.0', 0.40], ['loc.1', 0.36], ['loc.2', 0.24]],
    },
    profit: {
      months: [350000, 410000, 630000, 1170000, 681600, 710000],
      shares: [['loc.0', 0.44], ['loc.1', 0.34], ['loc.2', 0.22]],
    },
    ads: {
      months: [3.1, 3.3, 3.8, 4.6, 4.2, 4.3],
      shares: [['Facebook', 1.05], ['Instagram', 0.98], ['TikTok', 0.88]],
    },
  };

  static TAGGED_MONTHS = [3, 5]; // October: festivals. December: forecast.

  constructor() {
    this.measure = 'sales';
    this.month = 4;
    this.drawn = Page.REDUCED_MOTION ? 1 : 0; // how much of the line is visible, 0 to 1
    this.shownTotal = 0;
    this.wave = Page.find('.wave');
    this.monthBar = Page.find('.months');
    this.tabs = Page.findAll('.rail button');
    this.buildHtml();
    this.heights = this.targetHeights();
    this.listen();
  }

  buildHtml() {
    this.monthBar.innerHTML = [0, 1, 2, 3, 4, 5]
      .map((i) => `<button type="button" data-i="${i}"><span class="mv"></span><span class="ml"></span></button>`)
      .join('');
    Page.find('.rows').innerHTML =
      '<article class="glass"><p><span></span></p><b></b><u><i></i></u></article>'.repeat(3);
  }

  listen() {
    Page.arrowKeys(this.tabs);
    this.tabs.forEach((tab) => tab.addEventListener('click', () => this.showMeasure(tab)));
    this.monthBar.addEventListener('click', (event) => {
      const button = event.target.closest('button');
      if (button) this.showMonth(Number(button.dataset.i));
    });
  }

  showMeasure(tab) {
    this.measure = tab.dataset.m;
    Page.choose(this.tabs, tab, 'aria-selected');
    this.writeText();
    const from = this.heights;
    const to = this.targetHeights();
    Page.animate(800, (p) => {
      this.heights = from.map((y, i) => y + (to[i] - y) * p);
      this.drawChart();
    });
  }

  showMonth(month) {
    this.month = month;
    this.writeText(true);
    this.drawChart();
  }

  /** Draws the line from left to right, once, when the section is first seen. */
  reveal() {
    Page.animate(1700, (p) => { this.drawn = p; this.drawChart(); }, Page.easeInOut);
  }

  /** Each month as a height: 0 is the best month, 1 is the lowest. */
  targetHeights() {
    const { months } = SampleDashboard.DATA[this.measure];
    const low = Math.min(...months);
    const high = Math.max(...months);
    return months.map((value) => 1 - (value - low) / (high - low));
  }

  static curve(points) {
    return points.slice(1).reduce((path, [x, y], i) => {
      const [lastX, lastY] = points[i];
      const bend = (x - lastX) * 0.45;
      return `${path}C${lastX + bend},${lastY} ${x - bend},${y} ${x},${y}`;
    }, `M${points[0]}`);
  }

  drawChart() {
    const width = this.wave.clientWidth;
    const height = this.wave.clientHeight;
    const top = 82;
    const bottom = height - 88;
    const points = this.heights.map((y, i) => [width * (i + 0.5) / 6, top + y * (bottom - top)]);
    const actual = SampleDashboard.curve(points.slice(0, 5));
    const forecast = SampleDashboard.curve(points.slice(4));

    [Page.find('.w-line'), Page.find('.w-glow')].forEach((line) => {
      line.setAttribute('d', actual);
      line.setAttribute('pathLength', 1);
      line.style.strokeDasharray = this.drawn < 1 ? '1 1' : 'none';
      line.style.strokeDashoffset = 1 - this.drawn;
    });
    Page.find('.w-next').setAttribute('d', forecast);
    Page.find('.w-fill').setAttribute('d',
      `${actual}${forecast.replace(/^M[^C]*/, '')}L${points[5][0]},${height - 40}L${points[0][0]},${height - 40}Z`);
    Page.find('#wc rect').setAttribute('width', (width + 40) * Page.clamp(this.drawn * 1.1 - 0.08));

    const dot = Page.find('.w-dot');
    dot.setAttribute('cx', points[this.month][0]);
    dot.setAttribute('cy', points[this.month][1]);
    dot.style.opacity = Page.clamp((this.drawn - 0.9) * 10);
    Page.find('.w-next').style.opacity = dot.style.opacity;
    Page.findAll('.mv').forEach((label, i) => { label.style.top = `${points[i][1] - 50}px`; });
  }

  format(value) {
    return this.measure === 'ads' ? `Rs ${value.toFixed(2)}` : Page.rupees(value);
  }

  writeText(countUp = false) {
    I18N.lines(Page.find('#live-title'), I18N.t(`live.${this.measure}`));
    this.writeMonths();
    this.writeTotal(countUp);
    this.writeShares();
  }

  writeMonths() {
    const isAds = this.measure === 'ads';
    const { months } = SampleDashboard.DATA[this.measure];
    Page.findAll('button', this.monthBar).forEach((button, i) => {
      const value = isAds ? months[i].toFixed(1) : (months[i] / 100000).toFixed(1);
      const tag = SampleDashboard.TAGGED_MONTHS.includes(i) ? `<em>${I18N.t(`tag.${i}`)}</em>` : '';
      Page.find('.mv', button).innerHTML = `${tag}${I18N.n(value)}<small>${isAds ? '×' : 'L'}</small>`;
      Page.find('.ml', button).textContent = I18N.t(`mo.${i}`);
      button.setAttribute('aria-pressed', i === this.month);
      button.setAttribute('aria-label', `${I18N.t(`mf.${i}`)}: ${I18N.n(this.format(months[i]))}`);
    });
  }

  writeTotal(countUp) {
    const total = SampleDashboard.DATA[this.measure].months[this.month];
    const from = this.shownTotal;
    const label = Page.find('#big-n');
    this.shownTotal = total;
    Page.find('#big-s').textContent =
      I18N.t(`big.${this.measure}`).replace('{m}', I18N.t(`mf.${this.month}`));
    if (!countUp) { label.textContent = I18N.n(this.format(total)); return; }
    Page.animate(600, (p) => {
      if (this.shownTotal === total) label.textContent = I18N.n(this.format(from + (total - from) * p));
    });
  }

  writeShares() {
    const { months, shares } = SampleDashboard.DATA[this.measure];
    const largest = Math.max(...shares.map(([, share]) => share));
    Page.findAll('.rows article').forEach((row, i) => {
      const [name, share] = shares[i];
      Page.find('span', row).textContent = I18N.t(name);
      Page.find('b', row).textContent = I18N.n(this.format(months[this.month] * share));
      Page.find('i', row).style.width = `${share / largest * 100}%`;
    });
  }
}


/** Scenes tied to the scroll position: papers gathering, and storm turning to sunrise. */
class ScrollScenes {
  constructor() {
    this.gather = Page.find('.gather');
    this.dawn = Page.find('.dawn');
    this.waiting = false;
    addEventListener('scroll', () => this.requestUpdate(), { passive: true });
  }

  requestUpdate() {
    if (this.waiting) return;
    this.waiting = true;
    requestAnimationFrame(() => { this.waiting = false; this.update(); });
  }

  /** 0 when the section reaches the top of the screen, 1 when it is about to leave. */
  static progress(section) {
    if (Page.REDUCED_MOTION) return 1;
    const box = section.getBoundingClientRect();
    return Page.clamp(-box.top / (box.height - innerHeight));
  }

  update() {
    document.documentElement.classList.toggle('scrolled', scrollY > innerHeight * 0.7);
    this.gather.style.setProperty('--p', ScrollScenes.progress(this.gather).toFixed(4));
    const scene = window.SCENES.dawn;
    if (!scene) return;
    const amount = Page.REDUCED_MOTION ? 1 : Page.clamp((ScrollScenes.progress(this.dawn) - 0.06) / 0.72);
    if (amount === scene.dawn) return;
    scene.dawn = amount;
    if (!scene.busy) scene.draw();
  }
}


/** Fades sections in the first time they are seen. */
class Reveal {
  constructor(dashboard) {
    Reveal.number('.bento, .plans');
    Reveal.number('.fall, .days');
    const observer = new IntersectionObserver((entries) => entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      observer.unobserve(entry.target);
      entry.target.classList.add('seen');
      if (entry.target.id === 'product') dashboard.reveal();
    }), { threshold: 0.18 });
    Page.findAll('.rise, #product').forEach((element) => observer.observe(element));
  }

  /** Gives each child its position, which the CSS uses to stagger the animation. */
  static number(selector) {
    Page.findAll(selector).forEach((group) => [...group.children].forEach((child, i) => {
      child.style.setProperty('--i', i);
    }));
  }
}


/** The three photo panels: the one you point at opens. */
class PhotoPanels {
  constructor() {
    this.panels = Page.findAll('.folds article');
    this.panels.forEach((panel) => ['mouseenter', 'focus', 'click']
      .forEach((type) => panel.addEventListener(type, () => this.open(panel))));
  }

  open(chosen) {
    this.panels.forEach((panel) => panel.classList.toggle('open', panel === chosen));
  }
}


/** Shows the steps for the chosen payment method (written by PaymentMethod in Python). */
class PaymentPicker {
  constructor() {
    this.buttons = Page.findAll('[data-pm]');
    this.steps = Page.findAll('[data-steps]');
    Page.arrowKeys(this.buttons);
    this.buttons.forEach((button) => button.addEventListener('click', () => this.show(button)));
    this.show(this.buttons[0]);
  }

  show(chosen) {
    Page.choose(this.buttons, chosen, 'aria-checked');
    this.steps.forEach((step) => { step.hidden = step.dataset.steps !== chosen.dataset.pm; });
  }
}


/** Full-screen menu for phones and tablets. */
class MobileMenu {
  constructor() {
    this.menu = Page.find('#menu');
    this.button = Page.find('.burger');
    this.button.addEventListener('click', () => this.toggle(!this.isOpen));
    this.menu.addEventListener('click', (event) => { if (event.target.closest('a')) this.toggle(false); });
    addEventListener('keydown', (event) => {
      if (event.key !== 'Escape' || !this.isOpen) return;
      this.toggle(false);
      this.button.focus();
    });
  }

  get isOpen() { return this.menu.classList.contains('on'); }

  toggle(open) {
    this.menu.classList.toggle('on', open);
    this.menu.inert = !open;
    this.button.setAttribute('aria-expanded', open);
    document.body.style.overflow = open ? 'hidden' : '';
  }
}


/** Creates every part of the page and keeps them in step with the language. */
class LandingPage {
  constructor() {
    this.hero = new Hero();
    this.dashboard = new SampleDashboard();
    this.scroll = new ScrollScenes();
    this.reveal = new Reveal(this.dashboard);
    this.panels = new PhotoPanels();
    this.payments = new PaymentPicker();
    this.menu = new MobileMenu();
  }

  start() {
    Page.findAll('[data-lang]').forEach((button) =>
      button.addEventListener('click', () => LandingPage.changeLanguage(button.dataset.lang)));
    Page.find('[data-lang-flip]').addEventListener('click', () =>
      LandingPage.changeLanguage(I18N.lang === 'en' ? 'ne' : 'en'));
    addEventListener('langchange', () => this.onLanguageChange());

    I18N.start();
    this.hero.splitNumber();
    new ResizeObserver(() => this.onResize()).observe(document.documentElement);
    document.fonts?.ready.then(() => this.hero.drawLine());
    this.onResize();
  }

  static changeLanguage(language) {
    document.body.classList.remove('swap');
    void document.body.offsetWidth; // restarts the swap animation
    document.body.classList.add('swap');
    I18N.set(language);
  }

  onLanguageChange() {
    this.dashboard.writeText();
    LandingPage.writePrices();
    this.hero.drawLine();
  }

  onResize() {
    this.dashboard.drawChart();
    this.hero.drawLine();
    this.scroll.update();
  }

  static writePrices() {
    Page.findAll('[data-price]').forEach((label) => {
      const price = label.dataset.price;
      label.textContent = price
        ? `${I18N.n(Page.rupees(Number(price)))} ${I18N.t('pr.month')}`
        : I18N.t('pr.soon');
    });
  }
}

new LandingPage().start();
