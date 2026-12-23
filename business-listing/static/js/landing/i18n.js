/* English / Nepali switch.
   English text is in templates/landing.html, plus ENGLISH_EXTRA for text made by JavaScript.
   Elements with data-t swap their text; elements with data-n only swap digits and "Rs". */
const ENGLISH_EXTRA = {
  'title': 'Bizznalatics: know where every rupee goes',
  'live.sales': 'Your best month|was October.',
  'live.profit': 'You kept the most|in October.',
  'live.ads': 'Ads worked hardest|in October.',
  'live.emails': 'Emails sold the most|in October.',
  'mo.0': 'Jul', 'mo.1': 'Aug', 'mo.2': 'Sep', 'mo.3': 'Oct', 'mo.4': 'Nov', 'mo.5': 'Dec',
  'mf.0': 'July', 'mf.1': 'August', 'mf.2': 'September', 'mf.3': 'October', 'mf.4': 'November', 'mf.5': 'December',
  'tag.3': 'Festivals', 'tag.5': 'Forecast',
  'big.sales': 'sales in {m}', 'big.profit': 'profit in {m}', 'big.ads': 'sales per rupee of ads in {m}',
  'big.emails': 'sales from emails in {m}',
  'mail.0': 'Festival offers', 'mail.1': 'Cart reminders', 'mail.2': 'New arrivals',
  'loc.0': 'Online', 'loc.1': 'New Road', 'loc.2': 'Pokhara',
  'pr.soon': 'Price at launch', 'pr.month': 'a month'
};

const NEPALI = {
  'title': 'Bizznalatics: हरेक रुपैयाँको हिसाब',
  'skip': 'मुख्य सामग्रीमा जानुहोस्',
  'nav.product': 'सुविधा', 'nav.payments': 'भुक्तानी', 'nav.listings': 'व्यवसाय बिक्री', 'nav.pricing': 'मूल्य',
  'nav.about': 'हाम्रो बारेमा', 'nav.contact': 'सम्पर्क', 'nav.dash': 'ड्यासबोर्ड',
  'nav.login': 'लगइन', 'nav.start': 'सुरु गर्नुहोस्',
  'cta.create': 'खाता खोल्नुहोस्', 'cta.sample': 'नमुना ड्यासबोर्ड हेर्नुहोस्',
  'hero.title': 'हरेक रुपैयाँ कहाँ|जान्छ, थाहा पाउनुहोस्।',
  'hero.lead': 'नेपालका बढ्दो व्यवसायका लागि बिक्री, स्टक, नाफा र विज्ञापनको नतिजा, एउटै ड्यासबोर्डमा।',
  'hero.card': 'मंसिरको बिक्री', 'hero.vs': 'गत मंसिर (रु ३६,१०,०००) भन्दा बढी',
  'pay.title': 'ग्राहकले जसरी तिरे पनि, हरेक भुक्तानीको हिसाब।', 'pay.bank': 'बैंक ट्रान्सफर', 'pay.cash': 'नगद',
  'gather.a': 'तपाईंको हिसाब पाँच ठाउँमा छरिएको छ।', 'gather.b': 'अब सबै एकै ठाउँमा।',
  'doc.book': 'खाता', 'doc.sheet': 'स्टकको एक्सेल', 'doc.wallet': 'वालेट स्टेटमेन्ट', 'doc.in': 'प्राप्त',
  'doc.ads': 'विज्ञापन रिपोर्ट', 'doc.spent': 'मंसिरमा खर्च', 'doc.bill': 'सप्लायरको बिल', 'doc.goods': 'सामान', 'doc.vat': 'भ्याट १३%', 'doc.total': 'जम्मा',
  'one.title': 'मंसिरको पूरा हिसाब', 'one.profit': 'नाफा', 'one.sales': 'बिक्री', 'one.ads': 'विज्ञापन खर्च', 'one.owed': 'ग्राहकबाट लिनुपर्ने',
  'm.sales': 'बिक्री', 'm.profit': 'नाफा', 'm.ads': 'विज्ञापन', 'm.emails': 'इमेल',
  'live.emails': 'इमेलबाट सबैभन्दा धेरै बिक्री|कात्तिकमा भयो।', 'big.emails': '{m}मा इमेलबाट भएको बिक्री',
  'mail.0': 'चाडपर्व अफर', 'mail.1': 'कार्ट सम्झना', 'mail.2': 'नयाँ सामान',
  'live.sales': 'सबैभन्दा राम्रो महिना|कात्तिक रह्यो।', 'live.profit': 'सबैभन्दा धेरै नाफा|कात्तिकमा भयो।', 'live.ads': 'विज्ञापनले राम्रो काम|कात्तिकमा गर्‍यो।',
  'live.lead': 'महिना वा विषय छान्नुहोस्। हरेक शाखा र अनलाइन अर्डर जोडिसकिएको छ।',
  'live.all': 'सबै ठाउँ', 'live.note': 'नमुना तथ्याङ्क। चार्टमा L भनेको १,००,००० रुपैयाँ हो।',
  'mo.0': 'साउन', 'mo.1': 'भदौ', 'mo.2': 'असोज', 'mo.3': 'कात्तिक', 'mo.4': 'मंसिर', 'mo.5': 'पुस',
  'mf.0': 'साउन', 'mf.1': 'भदौ', 'mf.2': 'असोज', 'mf.3': 'कात्तिक', 'mf.4': 'मंसिर', 'mf.5': 'पुस',
  'tag.3': 'चाडपर्व', 'tag.5': 'अनुमान',
  'big.sales': '{m} महिनाको बिक्री', 'big.profit': '{m} महिनाको नाफा', 'big.ads': '{m}मा विज्ञापनको प्रति रुपैयाँ बिक्री',
  'loc.0': 'अनलाइन', 'loc.1': 'न्यूरोड', 'loc.2': 'पोखरा',
  'ask.title': 'हरेक साहुले सोध्ने चार प्रश्न।',
  'q1.t': 'साँच्चै नाफा भइरहेको छ?', 'q1.p': 'मंसिरमा रु ४२,६०,००० को बिक्री भयो। हातमा रु ६,८१,६०० बच्यो।',
  'q1.a': 'बिक्री', 'q1.b': 'सामानको लागत', 'q1.c': 'विज्ञापन', 'q1.d': 'भाडा, तलब, अन्य', 'q1.e': 'नाफा, १६%',
  'q2.t': 'अब कुन सामान सकिन्छ?', 'q2.d': 'दिन बाँकी', 'q2.i': 'पश्मिना सल, मरुन', 'q2.p': 'स्टकमा १८, दिनको ४ देखि ५ वटा बिक्री',
  'q3.t': 'कसले तिर्न बाँकी छ?', 'q3.a': 'रु ६,३५,००० समयमै', 'q3.b': 'रु २,४०,००० तीस दिनभन्दा ढिलो',
  'q4.t': 'विज्ञापनले काम गरिरहेको छ?', 'q4.p': 'विज्ञापनमा खर्च गरेको हरेक रुपैयाँले रु ४.२० को बिक्री ल्यायो। यसलाई ROAS भनिन्छ।',
  'q4.a': '१,००० पटक देखाउन (CPM)', 'q4.b': 'प्रति अर्डर खर्च', 'q4.c': 'विज्ञापनबाट अर्डर',
  'np.title': 'नेपालमा व्यापार गर्ने तरिकाअनुसार बनेको।',
  'np.1t': 'नेपाली पात्रो', 'np.1': 'रिपोर्ट नेपाली महिना र आर्थिक वर्षअनुसार, वा अंग्रेजी पात्रोमा।',
  'np.2t': 'नेपाली अंक ढाँचा', 'np.2': 'रु ४२,६०,०००, बिलमा लेखेजस्तै।',
  'np.3t': '१३% भ्याटको अनुमान', 'np.3': 'महिना सकिनुअघि नै कति तिर्नुपर्ला, थाहा पाउनुहोस्।',
  'np.4t': 'दुई भाषा', 'np.4': 'हरेक कर्मचारीले नेपाली वा अंग्रेजी छान्न सक्छन्।', 'np.try': 'यही पेजमा हेर्नुहोस्',
  'ph.t': 'आज', 'ph.date': 'शुक्रबार, मंसिर १८', 'ph.sales': 'आजको बिक्री', 'ph.up': 'हिजोभन्दा १४% बढी',
  'ph.a': 'QR र वालेट', 'ph.b': 'नगद', 'ph.c': 'उधारो', 'ph.tip': 'मरुन पश्मिना सल ४ दिनमा सकिन्छ। आजै अर्डर गर्ने?',
  'who.title': 'हरेक बिहान पसल खोल्नेहरूका लागि।',
  'who.1t': 'पसल र होलसेल', 'who.1': 'कुन सामान चल्छ, कुन शाखाले कमाउँछ र कसले तिरेको छैन, थाहा पाउनुहोस्।',
  'who.2t': 'रेस्टुरेन्ट र होटल', 'who.2': 'बन्द गर्नुअघि भान्साको खर्च र दिनको बिक्री तुलना गर्नुहोस्।',
  'who.3t': 'कारखाना र उत्पादक', 'who.3': 'मूल्य बताउनुअघि एउटा सामान बनाउन कति लाग्छ, थाहा पाउनुहोस्।',
  'li.title': 'व्यवसाय बेच्ने वा लगानी जुटाउने सोच छ? तपाईंको हिसाब तयार छ।', 'li.more': 'बिक्रीमा रहेका व्यवसाय हेर्नुहोस्',
  'li.1': 'लेकसाइड क्याफे', 'li.1c': 'पोखरा', 'li.2': 'गार्मेन्ट कारखाना', 'li.2c': 'भक्तपुर', 'li.3': 'हिल होटल', 'li.3c': 'बन्दीपुर',
  'li.ask': 'माग मूल्य', 'li.sales': 'वार्षिक बिक्री', 'li.profit': 'वार्षिक नाफा', 'li.note': 'नमुना सूची।',
  'pr.title': 'प्लान छान्नुहोस्। सधैंजस्तै तिर्नुहोस्।',
  'pr.1': 'स्टार्टर', 'pr.1p': 'एउटा पसल वा क्याफे', 'pr.1a': '१ शाखा', 'pr.1b': 'बिक्री, स्टक र उधारो', 'pr.1c': 'फोनमा दैनिक सारांश', 'pr.go1': 'स्टार्टर सुरु गर्नुहोस्',
  'pr.2': 'ग्रोथ', 'pr.2p': 'धेरै शाखा र अनलाइन बिक्री', 'pr.2a': '५ शाखासम्म', 'pr.2b': 'नाफा, भ्याट अनुमान र विज्ञापन नतिजा', 'pr.2c': 'चाहेको बेला व्यवसायको सूची', 'pr.go2': 'ग्रोथ सुरु गर्नुहोस्',
  'pr.3': 'इन्टरप्राइज', 'pr.3p': 'होलसेल र कारखाना', 'pr.3a': 'असीमित शाखा र गोदाम', 'pr.3b': 'प्रति वस्तु उत्पादन लागत', 'pr.3c': 'पुराना हिसाब सार्न सहयोग', 'pr.go3': 'इन्टरप्राइज सुरु गर्नुहोस्',
  'pr.soon': 'मूल्य सुरुवातमा', 'pr.month': 'प्रति महिना',
  'pm.t': 'प्लानको भुक्तानी',
  'pm.esewa': 'आफ्नो eSewa खाताबाट भुक्तानी स्वीकृत गर्नुहोस्, अनि सिधै फर्कनुहोस्।',
  'pm.khalti': 'आफ्नो Khalti खाताबाट भुक्तानी स्वीकृत गर्नुहोस्, अनि सिधै फर्कनुहोस्।',
  'pm.fonepay': 'मोबाइल बैंकिङ एपबाट एउटा QR स्क्यान गर्नुहोस्।',
  'pm.bank': 'हाम्रो खातामा ट्रान्सफर गरी रसिद पठाउनुहोस्। रकम आएपछि प्लान सुरु हुन्छ।',
  'end.a': 'हरेक हजारको', 'end.b': 'हिसाब।',
  'end.p': 'हजारको नोटको हात्ती धेरै ठाउँ घुम्छ। कुन शाखाले कमायो, केमा खर्च भयो र कति बच्यो, हेर्नुहोस्।'
};

class Translator {
  static STORAGE_KEY = 'bizz-lang';
  static NEPALI_DIGITS = '०१२३४५६७८९';

  #lang = 'en';
  #english = { ...ENGLISH_EXTRA };
  #numbers = new Map(); // element -> its original English text

  constructor() {
    document.querySelectorAll('[data-t]').forEach((e) => { this.#english[e.dataset.t] = e.textContent.trim(); });
    document.querySelectorAll('[data-n]').forEach((e) => this.#numbers.set(e, e.textContent));
  }

  get lang() { return this.#lang; }

  /** The text for a key in the current language. */
  t(key) {
    return (this.#lang === 'ne' && NEPALI[key]) || this.#english[key] || key;
  }

  /** A number or amount in the current language. */
  n(text) {
    if (this.#lang !== 'ne') return String(text);
    return String(text).replace(/\d/g, (digit) => Translator.NEPALI_DIGITS[digit]).replace(/Rs/g, 'रु');
  }

  /** Writes "first line|second line" as separate lines that can slide in. */
  lines(element, text) {
    element.replaceChildren(...text.split('|').flatMap((line, i) => {
      const outer = document.createElement('span');
      const inner = document.createElement('span');
      outer.className = 'ln';
      inner.textContent = line;
      inner.style.setProperty('--i', i);
      outer.append(inner);
      return i ? [' ', outer] : [outer];
    }));
  }

  set(language, remember = true) {
    this.#lang = language === 'ne' ? 'ne' : 'en';
    document.documentElement.lang = this.#lang;
    document.title = this.t('title');
    document.querySelectorAll('[data-t]').forEach((e) => {
      const text = this.t(e.dataset.t);
      if (e.classList.contains('lines')) this.lines(e, text); else e.textContent = text;
    });
    this.#numbers.forEach((original, e) => { e.textContent = this.n(original); });
    document.querySelectorAll('[data-lang]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.lang === this.#lang));
    if (remember) this.#save();
    dispatchEvent(new Event('langchange'));
  }

  /** English first, unless this visitor chose Nepali before or the link says ?lang=ne */
  start() {
    this.set(new URLSearchParams(location.search).get('lang') || this.#saved() || 'en', false);
  }

  /** Keys that still need a Nepali translation (used when testing). */
  missing() { return Object.keys(this.#english).filter((key) => !NEPALI[key]); }

  #save() { try { localStorage.setItem(Translator.STORAGE_KEY, this.#lang); } catch { /* private window */ } }

  #saved() { try { return localStorage.getItem(Translator.STORAGE_KEY); } catch { return null; } }
}

window.I18N = new Translator();
