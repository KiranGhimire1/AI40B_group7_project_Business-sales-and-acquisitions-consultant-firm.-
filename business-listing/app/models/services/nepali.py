"""Everything the assistant needs to understand questions in Nepali and to answer in it."""
import re
from difflib import get_close_matches

from app.models import Sale
from app.models.services.stock_advisor import StockAdvisor
from app.models.utils.formatting import Money

_rs = Money.short


class NepaliReader:
    """Turns the words that matter in a Nepali question into the English ones that Question knows.

    "खल्तीबाट गत हप्ता" becomes "khalti week". The topic itself is found by TopicClassifier.
    """

    WORDS = {
        # ways to pay
        "इसेवा": "esewa", "ईसेवा": "esewa", "इसेबा": "esewa", "खल्ती": "khalti", "खल्टी": "khalti", "नगद": "cash", "क्यास": "cash",
        "कार्ड": "card", "बैंक": "bank", "बैङ्क": "bank", "फोनपे": "fonepay", "फोनपेइ": "fonepay", "क्युआर": "qr",
        # places
        "वेबसाइट": "website", "अनलाइन": "online", "पसल": "store", "इमेल": "email", "फेसबुक": "facebook", "गुगल": "google",
        "टिकटक": "tiktok", "विज्ञापन": "ads", "बिज्ञापन": "ads", "मार्केटिङ": "marketing",
        # figures
        "नाफा": "profit", "फाइदा": "profit", "कमाइ": "earned", "कमाई": "earned", "वटा": "units", "ओटा": "units", "थान": "units",
        # time
        "आज": "today", "दिन": "day", "हप्ता": "week", "साता": "week", "महिना": "month", "महीना": "month", "वर्ष": "year",
        "बर्ष": "year", "साल": "year", "अर्को": "next", "आउने": "next", "आगामी": "next",
        "जनवरी": "january", "फेब्रुअरी": "february", "मार्च": "march", "अप्रिल": "april", "जुन": "june", "जुलाई": "july",
        "अगस्ट": "august", "सेप्टेम्बर": "september", "अक्टोबर": "october", "नोभेम्बर": "november", "डिसेम्बर": "december",
        "दुई": "2", "तीन": "3", "चार": "4", "पाँच": "5", "छ": "", "सात": "7", "दस": "10",
        # comparing
        "तुलना": "compare", "र": "and", "कि": "or", "वा": "or", "अथवा": "or", "भन्दा": "",
        # products
        "प्रिन्टर": "printer", "राउटर": "router", "ल्यापटप": "laptop", "स्क्यानर": "scanner", "क्यामेरा": "camera",
        "सीसीटीभी": "cctv", "सिसिटिभी": "cctv", "ड्रयर": "drawer", "दराज": "drawer", "फोन": "phone", "टर्मिनल": "terminal",
        "पोस": "pos", "बारकोड": "barcode", "रसिद": "receipt", "लेबल": "label", "वाइफाइ": "wifi", "हाजिरी": "attendance",
        "डेस्क": "desk",
    }
    LETTERS = {  # the same in English letters
        "nagad": "cash", "bigyapan": "ads", "pasal": "store", "nafa": "profit", "naafa": "profit", "munafa": "profit", "faida": "profit",
        "wota": "units", "ota": "units", "than": "units", "aaja": "today", "din": "day", "hapta": "week", "mahina": "month",
        "barsa": "year", "sal": "year", "arko": "next", "aaune": "next", "tulana": "compare", "ra": "and", "ki": "or",
        "dui": "2", "tin": "3", "char": "4",
    }
    HINTS = set(LETTERS) - {"than", "sal", "tin", "char", "din"} | {
        "mero", "kati", "kun", "ko", "bata", "ke", "kasto", "kasari", "kina", "kaha", "cha", "chha", "bhayo", "aayo", "bikyo",
        "bikri", "saman", "grahak", "le", "lai", "ma", "maile", "hola", "huncha", "parcha", "dekhau", "dinus", "byapar", "paisa",
        "sabai", "dherai", "kam", "ani", "yo", "gata", "kharcha", "baki", "garnu", "ho", "chan", "bhanda", "kamai", "namaste"}
    ENDINGS = ("हरूको", "हरूले", "हरू", "बाट", "लाई", "सँग", "भन्दा", "को", "का", "की", "ले", "मा")
    DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

    @classmethod
    def is_nepali(cls, text):
        if re.search(r"[\u0900-\u097f]", text):
            return True
        words = re.findall(r"[a-z]+", text.lower())
        return bool(words) and sum(w in cls.HINTS for w in words) >= max(len(words) / 2, 1)

    @classmethod
    def __word(cls, word):
        if word.isascii():
            return cls.LETTERS.get(word, word)
        if word == "सेवाबाट":  # what "इसेवाबाट" often sounds like. "सेवा" alone means service.
            return "esewa"
        stem = word
        for _ in range(2):
            if stem in cls.WORDS:
                return cls.WORDS[stem]
            ending = next((e for e in cls.ENDINGS if stem.endswith(e) and len(stem) > len(e) + 1), "")
            stem = stem.removesuffix(ending)
        if stem in cls.WORDS:
            return cls.WORDS[stem]
        close = get_close_matches(stem, [w for w in cls.WORDS if len(w) > 3], n=1, cutoff=0.78) if len(stem) > 3 else []
        return cls.WORDS[close[0]] if close else ""

    @classmethod
    def to_english(cls, text):
        text = text.replace("फोन पे", "फोनपे")
        words = re.findall(r"[\u0900-\u0963\u0966-\u097f]+|[a-z0-9]+", text.lower())
        return " ".join(filter(None, (cls.__word(w.translate(cls.DIGITS)) for w in words)))


class NepaliWriter:
    """Writes answers in Nepali. The figures come from the same SalesReport as the English ones."""

    MONTHS = ("जनवरी", "फेब्रुअरी", "मार्च", "अप्रिल", "मे", "जुन", "जुलाई", "अगस्ट", "सेप्टेम्बर", "अक्टोबर", "नोभेम्बर", "डिसेम्बर")
    NAMES = {"Cash": "नगद", "eSewa": "इसेवा", "Khalti": "खल्ती", "Fonepay QR": "फोनपे", "Card": "कार्ड", "Bank transfer": "बैंक ट्रान्सफर",
             "Physical store": "पसल", "Website": "वेबसाइट", "Email": "इमेल", "Facebook ads": "फेसबुक विज्ञापन",
             "Google ads": "गुगल विज्ञापन", "TikTok ads": "टिकटक विज्ञापन", "Adverts": "विज्ञापन", "Advert spending": "विज्ञापन खर्च"}
    # Labels and short texts beside the figures and charts, the longest first
    LABELS = sorted({
        **NAMES, "Profit before adverts": "विज्ञापनअघिको नाफा", "Profit on these goods": "यी सामानको नाफा", "Profit margin": "नाफाको दर",
        "Profit for each product": "हरेक सामानको नाफा", "Profit": "नाफा", "Sales from adverts": "विज्ञापनबाट बिक्री", "Sales from emails": "इमेलबाट बिक्री",
        "Sales for each rupee of adverts": "विज्ञापनको एक रुपैयाँबाट बिक्री", "Sales by payment method": "भुक्तानी अनुसार बिक्री",
        "Sales by source": "स्रोत अनुसार बिक्री", "Sales over time": "समयसँगै बिक्री",
        "Sales each week, and what comes next": "हरेक हप्ताको बिक्री र अबको अनुमान", "Share of all sales": "कुल बिक्रीको हिस्सा",
        "Sales": "बिक्री", "Units sold": "बिकेको संख्या", "Units left": "बाँकी संख्या", "Units to order": "अर्डर गर्ने संख्या",
        "Units too many": "बढी भएको संख्या", "Cost of goods": "सामानको लागत", "Money spent": "खर्च", "Revenue": "आम्दानी",
        "Emails that arrived": "पुगेका इमेल", "Emails": "इमेल", "Sent": "पठाइएको", "Arrived": "पुगेको", "Opened": "खोलिएको",
        "Clicked": "क्लिक गरिएको", "Store reviews": "ग्राहकको समीक्षा", "Store rating": "पसलको रेटिङ", "Selling most": "धेरै बिकेको",
        "Selling least": "कम बिकेको", "Selling per day": "दिनको बिक्री", "Supplier takes": "सप्लायरलाई लाग्ने समय",
        "Left in stock": "स्टकमा बाँकी", "Left after goods and adverts": "सामान र विज्ञापनपछि बाँकी", "Left": "बाँकी", "Spent": "खर्च",
        "At a glance": "एक नजरमा", "Total revenue": "कुल आम्दानी", "Ad success": "विज्ञापनको सफलता", "Email delivery rate": "इमेल पुग्ने दर",
        "Return on adverts": "विज्ञापनको प्रतिफल", "Expected": "अनुमान", "Last week": "पछिल्लो हप्ता", "Change in profit": "नाफामा फेरबदल",
        "protects": "जोगिने नाफा", "of profit": "", "is tied up": "अड्किएको छ", "Stop ordering": "मगाउन रोक्नुहोस्:",
        "Move some advert money to": "विज्ञापनको केही पैसा यता सार्नुहोस्:", "Remove email addresses that fail": "नपुग्ने इमेल ठेगाना हटाउनुहोस्",
        "arrive now": "अहिले पुग्छ", "per rupee": "प्रति रुपैयाँ", "Order": "अर्डर गर्नुहोस्:", "order": "अर्डर", " of ": " ", "too many": "बढी",
        "sold": "बिक्यो", "left": "बाँकी", "sales": "बिक्री", "profit": "नाफा", "units": "वटा", "days": "दिन", "stars": "तारा", "star": "तारा",
        "Last": "पछिल्लो", "weeks": "हप्ता", "out of 5": "/ 5"}.items(), key=lambda pair: -len(pair[0]))
    FOLLOW_UPS = {
        "What are my profits?": "मेरो नाफा कति भयो?", "What are my profits this year?": "यो वर्षको नाफा कति भयो?",
        "What did I spend?": "मेरो खर्च कति भयो?", "What did I spend on ads?": "विज्ञापनमा कति खर्च भयो?",
        "Which payment method earns the most?": "कुन भुक्तानी माध्यम धेरै चल्छ?", "How did customers pay?": "ग्राहकले कसरी पैसा तिरे?",
        "Where do my sales come from?": "बिक्री कहाँबाट आउँछ?", "Which products sell the most?": "कुन सामान धेरै बिक्यो?",
        "Which products are losing money?": "कुन सामानमा घाटा भयो?", "Which products sell the least?": "कुन सामान कम बिक्यो?", "How much stock is left?": "कति सामान बाँकी छ?",
        "Are my ads working?": "मेरो विज्ञापनले काम गरिरहेको छ?", "How much came from eSewa?": "इसेवाबाट कति पैसा आयो?",
        "How much cash did I receive?": "नगद कति आयो?", "How much came from emails?": "इमेलबाट कति आम्दानी भयो?",
        "How much came from Facebook?": "फेसबुकबाट कति पैसा आयो?", "What is my email delivery rate?": "इमेल पुग्ने दर कति छ?",
        "How much revenue came from emails?": "इमेलबाट कति आम्दानी भयो?", "How much did the store sell?": "पसलबाट कति बिक्री भयो?",
        "What should I restock?": "मैले कुन सामान थप्नुपर्छ?", "Which stock should I reduce?": "कुन सामान घटाउनुपर्छ?",
        "Why did my profit change?": "नाफा किन फेरियो?", "What will I sell next month?": "अर्को महिना कति बिक्री होला?",
        "How can I make more profit?": "नाफा कसरी बढाउने?", "Compare eSewa and Khalti": "इसेवा र खल्तीको तुलना गर्नुहोस्"}
    SAID = {"pos": "पिओएस", "terminal": "टर्मिनल", "barcode": "बारकोड", "scanner": "स्क्यानर", "receipt": "रिसिट", "printer": "प्रिन्टर",
            "label": "लेबल", "cash": "क्यास", "drawer": "ड्रअर", "business": "बिजनेस", "laptop": "ल्यापटप", "desk": "डेस्क", "phone": "फोन",
            "wi-fi": "वाइफाइ", "wifi": "वाइफाइ", "router": "राउटर", "cctv": "सीसीटीभी", "camera": "क्यामेरा", "kit": "किट",
            "fingerprint": "फिंगरप्रिन्ट", "attendance": "अटेन्डेन्स", "device": "डिभाइस", "sales": "सेल्स", "stock": "स्टक"}
    ONES = ("शून्य एक दुई तीन चार पाँच छ सात आठ नौ दस एघार बाह्र तेह्र चौध पन्ध्र सोह्र सत्र अठार उन्नाइस बीस एक्काइस बाइस तेइस चौबीस "
            "पच्चीस छब्बीस सत्ताइस अट्ठाइस उनन्तीस तीस एकतीस बत्तीस तेत्तीस चौंतीस पैंतीस छत्तीस सैंतीस अठतीस उनन्चालीस चालीस एकचालीस "
            "बयालीस त्रिचालीस चवालीस पैंतालीस छयालीस सतचालीस अठचालीस उनन्चास पचास एकाउन्न बाउन्न त्रिपन्न चवन्न पचपन्न छपन्न सन्ताउन्न "
            "अन्ठाउन्न उनन्साठी साठी एकसट्ठी बयसट्ठी त्रिसट्ठी चौंसट्ठी पैंसट्ठी छयसट्ठी सतसट्ठी अठसट्ठी उनन्सत्तरी सत्तरी एकहत्तर बहत्तर त्रिहत्तर "
            "चौहत्तर पचहत्तर छयहत्तर सतहत्तर अठहत्तर उनासी असी एकासी बयासी त्रियासी चौरासी पचासी छयासी सतासी अठासी उनानब्बे नब्बे एकानब्बे "
            "बयानब्बे त्रियानब्बे चौरानब्बे पञ्चानब्बे छयानब्बे सन्तानब्बे अन्ठानब्बे उनान्सय").split()

    # ---------- small parts ----------
    @staticmethod
    def money(text):
        """'Rs 99.3 L' becomes 'रु 99.3 लाख', anywhere in a text."""
        return re.sub(r"Rs ([\d,.]*\d)(?: (L|Cr)\b)?", lambda m: f"रु {m[1]}" + {"L": " लाख", "Cr": " करोड", None: ""}[m[2]], text)

    @classmethod
    def label(cls, text, products=()):
        """A label in Nepali. Product names stay as the owner wrote them."""
        name = next((p.name for p in products if p.name in text), None)
        if name:
            before, _, after = text.partition(name)
            return f"{cls.label(before)} {name} {cls.label(after)}".strip()
        for english, nepali in cls.LABELS:
            text = re.sub(rf"(?<![A-Za-z]){re.escape(english)}(?![A-Za-z])", nepali, text) if english.strip() == english else text.replace(english, nepali)
        return cls.money(text).strip(" ,")

    @classmethod
    def period(cls, report):
        if report.is_month:
            return f"{cls.MONTHS[report.end.month - 1]} {report.end.year} मा"
        return {1: "बिक्री भएको पछिल्लो दिनमा", 365: "पछिल्लो 12 महिनामा"}.get(report.days, f"पछिल्लो {report.days} दिनमा")

    @classmethod
    def dates(cls, report):
        def day(value):
            return f"{value.day} {cls.MONTHS[value.month - 1]} {value.year}"
        return day(report.end) if report.days == 1 else f"{day(report.start)} देखि {day(report.end)}"

    @classmethod
    def number(cls, value):
        """A whole number in words: 451 is चार सय एकाउन्न."""
        words = []
        for size, name in ((10_000_000, "करोड"), (100_000, "लाख"), (1000, "हजार"), (100, "सय")):
            if value >= size:
                words += [cls.number(value // size), name]
                value %= size
        if value or not words:
            words.append(cls.ONES[value])
        return " ".join(words)

    @classmethod
    def spoken(cls, text):
        """The text as it should be read out: figures in words, the currency after them, and English names in
        Nepali letters, which the Nepali voice reads far better."""
        text = re.sub(r"[A-Za-z][A-Za-z-]*", lambda m: cls.SAID.get(m[0].lower(), m[0]), text)
        text = re.sub(r"रु ([\d,.]*\d)( लाख| करोड)?", r"\1\2 रुपैयाँ", text)
        text = re.sub(r"(?<=\d),(?=\d)", "", text)
        text = re.sub(r"(\d+)\.(\d+)", lambda m: f"{cls.number(int(m[1]))} दशमलव {' '.join(cls.ONES[int(d)] for d in m[2])}", text)
        return re.sub(r"\d+", lambda m: cls.number(int(m[0])), text)


class NepaliAnswers(NepaliWriter):
    """The sentence for each topic. The figures and charts beside it are shared with English and only relabelled."""

    HELLO = "नमस्ते! आफ्नो व्यापारबारे जे पनि सोध्नुहोस्।"
    WELCOME = "स्वागत छ। अरू केही जान्न चाहनुहुन्छ?"
    NO_SALES = "मैले अहिलेसम्म कुनै बिक्री देखिनँ। Sales & Stock पृष्ठमा सामान र बिक्री थप्नुहोस्, अनि फेरि सोध्नुहोस्।"
    ONLY_BUSINESS = ("म तपाईंको व्यापारबारे मात्र जवाफ दिन सक्छु: नाफा, बिक्री, भुक्तानी, विज्ञापन, इमेल, समीक्षा, सामान र स्टक। "
                     "यीमध्ये एउटा सोधेर हेर्नुहोस्।")

    def __init__(self, question, report, english):
        """english is the (sentence, facts) of the same answer. Its facts hold the figures that are already worked out."""
        self.__question = question
        self.__report = report
        self.__facts = [value for _, value in english[1]]

    def write(self, topic):
        """The Nepali sentence, or None when there is nothing to tell for this topic."""
        method = getattr(self, f"_{topic}", None)
        if method is None:
            return None
        text = self.money(method(self.__question, self.__report))
        return re.sub(r"(?<=[\u0900-\u097f\d]) (को|ले)(?= )", r"\1", text)  # these endings join the word before them

    @staticmethod
    def __change(value):
        if value is None:
            return ""
        if abs(value) < 0.5:
            return " यो अघिल्लो अवधि जत्तिकै हो।"
        return f" यो अघिल्लो अवधिभन्दा {abs(value):g} प्रतिशतले {'बढी' if value > 0 else 'कम'} हो।"

    def __part(self, question):
        """'खल्तीबाट ', 'Business Laptop बाट ' or nothing."""
        only = question.filters
        names = [p.name + " " for p in question.products]
        if "channels" in only:
            names.append("विज्ञापन" if len(only["channels"]) > 1 else self.NAMES[Sale.CHANNELS[only["channels"][0]]])
        if "payment" in only:
            names.append(self.NAMES[Sale.PAYMENTS[only["payment"]]])
        return "".join(f"{name}बाट " for name in names)

    def _Profit(self, q, r):
        if q.filters:
            total = r.total(**q.filters)
            return (f"{self.period(r)} {self.__part(q)}{_rs(total['profit'])} नाफा भयो। बिक्री {_rs(total['revenue'])} थियो, "
                    "सामानको लागत घटाइसकिएको छ।" + self.__change(r.change("profit", **q.filters)))
        return (f"{self.period(r)} तपाईंलाई {_rs(abs(r.profit))} {'नाफा' if r.profit >= 0 else 'घाटा'} भयो।"
                f"{self.__change(r.profit_change)} भाडा र तलब यसमा घटाइएको छैन, किनभने त्यो यहाँ राखिएको छैन।")

    def _Revenue(self, q, r):
        return (f"{self.period(r)} {self.__part(q)}{_rs(r.total(**q.filters)['revenue'])} को बिक्री भयो।"
                + self.__change(r.change("revenue", **q.filters)))

    def _Units(self, q, r):
        return (f"{self.period(r)} {self.__part(q)}{r.total(**q.filters)['units']:,} वटा बिक्यो।".replace(" बाट ", " ")
                + self.__change(r.change("units", **q.filters)))

    def _Cost(self, q, r):
        goods, ads = r.cost_of_goods, r.ads["spend"]
        return (f"{self.period(r)} तपाईंको {_rs(goods + ads)} खर्च भयो। सामानमा {_rs(goods)} र विज्ञापनमा {_rs(ads)} गयो। "
                "भाडा र तलब यहाँ राखिएको छैन।")

    def _Payments(self, q, r):
        if q.filters.get("payment"):
            return self._Revenue(q, r)
        if not r.payments:
            return "यो अवधिमा कुनै भुक्तानी छैन।"
        first = r.payments[0]
        return (f"{self.period(r)} सबैभन्दा धेरै पैसा {self.NAMES[first['name']]}बाट आयो: {_rs(first['revenue'])}, "
                f"जुन कुल बिक्रीको {first['share']:.0f} प्रतिशत हो।")

    def _Channels(self, q, r):
        if not r.channels:
            return "यो अवधिमा कुनै बिक्री छैन।"
        first = r.channels[0]
        return (f"{self.period(r)} सबैभन्दा धेरै बिक्री {self.NAMES[first['name']]}बाट भयो: {_rs(first['revenue'])}, "
                f"जुन कुल बिक्रीको {first['share']:.0f} प्रतिशत हो।")

    def _Ads(self, q, r):
        rows = r.ad_platforms
        if not rows:
            return "यो अवधिमा विज्ञापनको खर्च राखिएको छैन।"
        text = (f"{self.period(r)} विज्ञापनमा लगाएको हरेक एक रुपैयाँले {r.ads['roas']:g} रुपैयाँको बिक्री ल्यायो। "
                f"{r.ads['weeks']} मध्ये {r.ads['weeks_won']} विज्ञापन हप्ताले नाफा दिए।")
        if len(rows) > 1:
            text += f" {self.NAMES[rows[0]['name']]} सबैभन्दा राम्रो र {self.NAMES[rows[-1]['name']]} सबैभन्दा कमजोर रह्यो।"
        return text

    def _Email(self, q, r):
        emails = r.emails
        if not emails["sent"]:
            return "यो अवधिमा कुनै इमेल राखिएको छैन।"
        view = "यो राम्रो हो।" if emails["delivery_rate"] >= 95 else "नपुग्ने ठेगाना हटाउनुहोस्, लक्ष्य 95 प्रतिशत राख्नुहोस्।"
        return f"{self.period(r)} {emails['delivery_rate']:g} प्रतिशत इमेल पुगे। {view} पुगेकामध्ये {emails['open_rate']:g} प्रतिशत खोलिए।"

    def _Reviews(self, q, r):
        reviews = r.reviews
        if not reviews["count"]:
            return "यो अवधिमा कुनै समीक्षा छैन।"
        return f"{self.period(r)} {reviews['count']} जना ग्राहकले तपाईंको पसललाई 5 मध्ये औसत {reviews['average']:g} दिए।"

    def _Stock(self, q, r):
        rows = q.products or r.products
        if len(rows) == 1:
            return f"{rows[0].name} {rows[0].stock:,} वटा बाँकी छ। दिनमा करिब {self.__facts[1]} वटा बिक्दैछ।"
        return (f"{len(rows)} किसिमका सामान गरी जम्मा {sum(p.stock for p in rows):,} वटा बाँकी छ। "
                f"यसको किनेको मूल्य {_rs(sum(p.stock_value for p in rows))} हो।")

    def _BestSellers(self, q, r):
        if not r.product_sales:
            return "पहिला आफ्ना सामान थप्नुहोस्।"
        first, earner = r.product_sales[0], max(r.product_sales, key=lambda row: row["profit"])
        return (f"{self.period(r)} सबैभन्दा धेरै {first['product'].name} बिक्यो, {first['units']:,} वटा। "
                f"सबैभन्दा धेरै नाफा {earner['product'].name} ले दियो, {_rs(earner['profit'])}।")

    def _ProductProfit(self, q, r):
        rows = r.product_profits(q.filters.get("channels"))
        wanted = {p.id for p in q.products}
        rows = [row for row in rows if not wanted or row["product"].id in wanted]
        if not rows:
            return "यो अवधिमा हिसाब गर्न पुग्ने बिक्री छैन।"
        channels = q.filters.get("channels", ())
        source = "" if not channels else "विज्ञापनबाट भएको बिक्रीमा " if len(channels) > 1 else f"{self.NAMES[Sale.CHANNELS[channels[0]]]}बाट भएको बिक्रीमा "
        losses, worst, best = [row for row in rows if row["profit"] < 0], rows[0], rows[-1]
        if losses:
            text = (f"{self.period(r)} {source}{len(losses)} वटा सामानमा घाटा भयो। सबैभन्दा धेरै घाटा {worst['product'].name} मा भयो, "
                    f"{_rs(-worst['profit'])}।")
        else:
            text = (f"{self.period(r)} {source}कुनै सामानमा घाटा भएन। सबैभन्दा कम नाफा {worst['product'].name} ले दियो, {_rs(worst['profit'])}, "
                    f"र सबैभन्दा धेरै {best['product'].name} ले, {_rs(best['profit'])}।")
        if any(row["adverts"] for row in rows):
            text += " विज्ञापनको खर्च सामान अनुसार राखिएको छैन, त्यसैले बिक्रीको हिसाबले बाँडेको हुँ। यो अनुमान मात्र हो।"
        return text

    def _SlowSellers(self, q, r):
        if not r.product_sales:
            return "पहिला आफ्ना सामान थप्नुहोस्।"
        last = r.product_sales[-1]
        return (f"{self.period(r)} सबैभन्दा कम {last['product'].name} बिक्यो, {last['units']:,} वटा मात्र। "
                f"अझै {last['product'].stock:,} वटा बाँकी छ।")

    def _Restock(self, q, r):
        rows = _advice(q, r, "increase")
        if not rows:
            return "अहिले केही अर्डर गर्नु पर्दैन। नयाँ सामान आउन्जेल पुग्छ।"
        first = rows[0]
        return (f"पहिला {first['product'].name} {first['quantity']:,} वटा अर्डर गर्नुहोस्। अहिले {first['product'].stock:,} वटा बाँकी छ, "
                f"जुन {first['lasts_days']} दिन पुग्छ, तर सप्लायरलाई {first['product'].lead_days} दिन लाग्छ। "
                f"ढिलो गरे अर्को महिना करिब {_rs(first['amount'])} नाफा गुम्न सक्छ।")

    def _Reduce(self, q, r):
        rows = _advice(q, r, "reduce")
        if not rows:
            return "कुनै पनि सामान चाहिनेभन्दा बढी छैन।"
        first = rows[0]
        return (f"अहिलेलाई {first['product'].name} मगाउन रोक्नुहोस्। {first['product'].stock:,} वटा छ, जसमध्ये {first['quantity']:,} वटा बढी हो। "
                f"त्यो बेचे {_rs(first['amount'])} फुक्छ।")

    def _Growth(self, q, r):
        return (f"{self.period(r)} {_rs(r.total()['revenue'])} को बिक्री भयो र सामान अनि विज्ञापनको खर्चपछि {_rs(r.profit)} बच्यो।"
                + self.__change(r.change("revenue")).replace("यो", "बिक्री", 1))

    def _Trend(self, q, r):
        return f"{self.period(r)} {self.__part(q)}भएको बिक्रीको चार्ट यहाँ छ।" + self.__change(r.change("revenue", **q.filters))

    def _Compare(self, q, r):
        metric = q.metric
        rows = sorted(((name, r.total(**only)[metric]) for name, only in q.sides), key=lambda row: -row[1])

        def show(value):
            return f"{value:,} वटा" if metric == "units" else _rs(value)
        (first, ahead), (last, behind) = rows[0], rows[-1]
        text = (f"{self.period(r)} {self.NAMES.get(first, first)} अगाडि छ: {show(ahead)}। "
                f"{self.NAMES.get(last, last)} को {show(behind)} छ।")
        return text + (f" यो {ahead / behind:.1f} गुणा हो।" if behind > 0 and ahead / behind >= 1.1 else "")

    def _Forecast(self, q, r):
        return (f"मेरो अनुमानमा अबको {q.weeks_ahead} हप्तामा {self.__part(q)}करिब {self.__facts[0]} को बिक्री हुनेछ। "
                "यो पुरानो बिक्रीबाट निकालिएको अनुमान हो, चाडपर्वले यसलाई फेर्न सक्छ।")

    def _Why(self, q, r):
        moves = r.movers
        change = sum(value for _, value in moves)
        text = f"{self.period(r)} नाफा अघिल्लो अवधिभन्दा {_rs(abs(change))} ले {'बढ्यो' if change >= 0 else 'घट्यो'}।"
        if moves and moves[0][1] > 0:
            text += f" सबैभन्दा धेरै {self.NAMES.get(moves[0][0], moves[0][0])} ले बढायो, {_rs(moves[0][1])}।"
        if moves and moves[-1][1] < 0:
            text += f" सबैभन्दा धेरै {self.NAMES.get(moves[-1][0], moves[-1][0])} ले घटायो, {_rs(-moves[-1][1])}।"
        return text

    def _Advice(self, q, r):
        return ("तपाईंकै आँकडा हेर्दा यी कदमले सबैभन्दा धेरै मद्दत गर्छन्।" if self.__facts
                else "अहिले केही सुधार्नु पर्दैन। स्टक, विज्ञापन र इमेल सबै ठीक छन्।")


class NepaliSmallTalk:
    """Everyday Nepali replies that we wrote ourselves: the first line with one of its words in the message fits.
    reply() gives None when nothing does."""

    LINES = (
        (("चुट्किला", "हँसाऊ", "हँसाउ"), "एक जना ग्राहकले सोधे: यो छाता कति दिन टिक्छ? पसलेले भने: पानीबाट जोगाए जिन्दगीभर!"),
        (("कसले बनायो", "को हौ", "को हो तिमी", "तिम्रो नाम", "तपाईंको नाम"), "म Bizznalatics को सहायक हुँ। म एआई हुँ, मान्छे होइन। तपाईंको व्यापारको हिसाब हेर्न मद्दत गर्छु।"),
        (("के के गर्न", "के गर्न सक्छौ", "के गर्न सक्नुहुन्छ"), "म तपाईंको नाफा, बिक्री, स्टक, विज्ञापन र इमेलबारे जवाफ दिन्छु, चार्ट देखाउँछु र सुझाव दिन्छु।"),
        (("खबर", "सन्चै", "कस्तो छ", "कस्तो हुनुहुन्छ", "हालचाल"), "म सन्चै छु, सोध्नुभएकोमा धन्यवाद! तपाईंलाई कस्तो छ? व्यापार कस्तो चल्दैछ, सँगै हेरौं?"),
        (("शुभ प्रभात",), "शुभ प्रभात! आजको दिन राम्रो जाओस्। हिजोको बिक्री हेरौं?"),
        (("शुभ रात्री", "शुभ रात्रि"), "शुभ रात्री! राम्रोसँग आराम गर्नुहोस्।"),
        (("थाक", "थकाइ", "दिक्क", "दुःखी", "अल्छी"), "आज धेरै भएछ जस्तो छ। एकछिन आराम गर्नुहोस्, एक कप चिया खानुहोस्। हिसाब म हेर्छु।"),
        (("रमाइलो", "राम्रो", "ठीक छ", "वाह"), "खुसी लाग्यो! अरू केही हेरौं?"))
    # The same things typed in English letters: what they start with, and the word above that they stand for.
    ROMAN = ((r"k (?:cha|chha)|(?:k|ke) (?:cha |chha )?khabar|khabar|sanchai|kasto (?:cha|chha)|hal ?khabar", "खबर"), (r"thak\w+|alchi|dikka", "थाक"),
             (r"chutkila", "चुट्किला"), (r"subha? (?:prabhat|bihani)", "शुभ प्रभात"), (r"subha? ratri", "शुभ रात्री"))
    WEATHER = ("मौसम", "पानी पर्", "समाचार")
    LIVE = "म इन्टरनेट हेर्न सक्दिनँ, त्यसैले मौसम र समाचार थाहा हुँदैन। तर तपाईंको व्यापारको हिसाब भने तुरुन्तै भन्न सक्छु।"
    OTHER = ("नेपालीमा म अहिले व्यापार र सामान्य कुराकानी मात्र बुझ्छु। अरू विषयमा अंग्रेजीमा सोध्नुभयो भने कुरा गर्न सक्छु। "
             "व्यापारबारे भने नेपालीमै सोध्नुहोस्।")

    @classmethod
    def from_roman(cls, text):
        """The Nepali word for "k cha khabar" and the like, or None."""
        return next((word for pattern, word in cls.ROMAN if re.search(rf"\b(?:{pattern})\b", text.lower())), None)

    @classmethod
    def reply(cls, text):
        if any(word in text for word in cls.WEATHER):
            return cls.LIVE
        return next((line for words, line in cls.LINES if any(word in text for word in words)), None)


def _advice(question, report, action):
    return StockAdvisor(question.products or report.products, report.weekly_units()).only(action)
