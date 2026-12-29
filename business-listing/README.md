# Bizznalatics – Business Listing Platform

Python + Flask, **MVC**, **OOP** (classes, objects, encapsulation, inheritance, abstraction, polymorphism)
and **plain MySQL 8.0** (MySQL Workbench 8.0 CE). **No ORM** (no Sequelize, Prisma, SQLAlchemy), **no SQLite**.
Every query is hand-written SQL through one `Database` class.

## Pages
| Page | URL | What it does |
|---|---|---|
| Home (landing) | `/` | Animated landing page, sample dashboard, plans, payment methods, English / Nepali switch |
| About | `/about` | Find/Evaluate/Connect/Close, live marketplace stats, featured listings, contact form |
| Home (signed in) | `/home` | Ask the assistant about your business by typing or speaking, in English or Nepali, and get answers with charts, or just chat; 8 round charts: revenue, email, adverts, website, delivery rate, ad success, ROAS, store reviews |
| Dashboard | `/dashboard` | Revenue and profit, payment methods, sales sources, best and slowest products, stock advice, inventory, adverts, emails; then enterprise valuation, health score, EBITDA margin donut, revenue breakdown, YoY trend, multiple & benchmarks, automated deal fixes |
| Business Listings | `/listings` | Live search, industry filter, sort, price range, pagination, watchlist hearts |
| Listing detail | `/listings/<id>` | Metrics, seller card, send inquiry, similar listings |
| List / edit a business | `/listings/new`, `/listings/<id>/edit` | "Prepare Exit Plan" pre-fills it from your business data |
| My Listings, Watchlist | `/my-listings`, `/watchlist` | Businesses you sell, and businesses you follow |
| Share link | `/share/<id>` | A public page to send to anybody, without revenue and profit |
| Matches | `/matches` | Buyers say what they want and see how well each business fits; sellers see fitting buyers |
| My deals | `/deals`, `/deals/<id>` | From the first offer through negotiation, due diligence and agreement to the sale |
| Due diligence | `/deals/<id>/checklist` | What the buyer checks, with extra points for each industry, and notes |
| NDAs, Documents | `/listings/<id>/nda`, `/ndas`, `/documents` | Sign the NDA, then open the seller's encrypted files; the seller sees who opened what |
| Messages, Notifications | `/messages`, `/notifications` | Conversations about a listing, and a bell with news |
| Calendar | `/calendar`, `/meetings/new` | Month, week and day; invitations, answers and reminders in Nepal time |
| Consultants | `/consultants`, `/consultants/me` | Profiles, skills, price, and reviews by people who had a meeting |
| Payments | `/payments` | **Test** payments with eSewa or Khalti. No real money moves |
| Reports | `/reports` | Sales, profit and value for any days, to print or as a CSV file |
| Support | `/support` | Questions to the team, with answers |
| Admin | `/admin` | Check listings, suspend accounts, answer questions, hide reported reviews |
| Forgot password | `/forgot-password` | A link that works once, for 30 minutes. There is no email server, so the link appears in the window where the app runs |
| Sales & Stock | `/records` | Enter products, sales, deliveries, advert spending, emails and store reviews |
| My Business | `/business` | Company details, yearly financials, revenue streams (feeds the dashboard) |
| Dark or light, English or Nepali | the two buttons at the top | On every page, remembered in a cookie |
| Profile, Activity | `/profile`, `/activity` | Account details, password, history |

## Structure (MVC)
```
business-listing/
├── app/
│   ├── controllers/    (C)  BaseController -> one class for each group of pages: Listing, Deal, Document, Calendar, Payment, Admin …
│   ├── models/         (M)  BaseModel (abstract) -> User, Listing, Category, Business, FinancialRecord, RevenueStream,
│   │   │                    Benchmark, Inquiry, WatchlistItem, TipAction, ActivityLog, ContactMessage, Product, Sale,
│   │   │                    AdSpend, EmailCampaign, StoreReview, PasswordReset; Record (base of the newer ones) -> Deal, DiligenceItem,
│   │   │                    NdaSignature, Document, DocumentLog, Meeting, MessageThread, Notification, BuyerPreference,
│   │   │                    Consultant, ConsultantReview, SupportTicket, Payment
│   │   ├── services/        ValuationEngine; DealTip (abstract) -> 8 tip subclasses; TipEngine; RateLimiter; LandingContent,
│   │   │                    Plan, PaymentMethod (abstract) -> WalletPayment, QrPayment, BankTransfer; SalesReport;
│   │   │                    StockAdvisor, DemandForecaster -> ChronosForecaster; ChronosModel; Assistant, Question,
│   │   │                    Topic (abstract) -> 20 topic subclasses, Chart; MeaningModel, TopicClassifier;
│   │   │                    NepaliReader, NepaliWriter -> NepaliAnswers; Voice;
│   │   │                    BuyerMatcher, BusinessReport, FileVault (encryption), PageTranslator
│   │   ├── database/        connection.py: Database class (singleton, connection pool, plain SQL)
│   │   │                    setup.py: creates the database when it is missing
│   │   ├── ai/              download.py: fetches the Hugging Face models once and checks they are the genuine files
│   │   │                    training_questions.py and train.py: train the assistant, result in topics.npz
│   │   └── utils/           Validator, PasswordHasher, Money (rupees)
│   ├── routes/              BaseRoutes (abstract) -> one class for each controller: which address calls which method,
│   │                        and which addresses need a login
│   ├── templates/      (V)  Jinja pages, base.html, partials/
│   ├── static/
│   │   ├── CSS/
│   │   ├── JS/              ES6 classes: Toast, Api, AjaxForm, charts, search
│   │   ├── lang/ne.json     Every English sentence of the app with its Nepali
│   │   └── images/
│   └── __init__.py          Application class and create_app()
├── tests/                   Automatic tests: python -m unittest
├── sql/
│   ├── schema.sql           MySQL 8 tables, CHECK constraints, generated column, VIEW
│   ├── features/            One file for each newer feature, 01 to 13
│   ├── seed.sql             Demo data (4 users, 10 industries, 13 listings, financials)
│   ├── analytics.sql        Tables for products, sales, adverts, emails and store reviews
│   ├── analytics_seed.sql   Two years of invented sales for the demo account
│   ├── convert_to_rupees.sql   Updates a database made before the change to rupees
│   └── move_demo_to_nepal.sql  Moves the first demo businesses to Nepal
├── config.py                Config class (MySQL connection details)
├── run.py                   Starts the app
├── run.bat                  Sets up everything that is missing on Windows, then starts run.py
├── requirements.txt
└── README.md
```

**Where the OOP is**
- *Inheritance*: every model extends `BaseModel`; every controller extends `BaseController`; every routes class extends `BaseRoutes`; every tip extends `DealTip`; every payment method extends `PaymentMethod`; JS charts extend `Chart`.
- *Abstraction*: `BaseModel.from_row/to_dict`, `BaseRoutes._register`, `DealTip.applies/impact/description`, `PaymentMethod.instructions` are abstract methods.
- *Encapsulation*: private attributes such as `User.__password_hash`, `Database.__pool`, `ValuationEngine.__history`; read-only `@property` access.
- *Polymorphism*: `TipEngine` calls `applies()` / `impact()` on 8 different tip classes the same way; `Assistant` calls `score()` / `answer()` on 20 topic classes the same way; `landing.html` calls `instructions()` on 3 payment classes the same way.

## Quick start (Windows)
You need [Python 3.10+](https://www.python.org/downloads/) and MySQL 8.0 running. In the VS Code terminal, from this folder:
```powershell
.\run.bat
```
The first run installs the packages, asks for your MySQL root password and creates the database with demo data.
Then it offers to download the AI models (about 3.7 GB, once). Press Enter to get the full assistant with chat, voice and Nepali. If you answer `n`, the app starts without them and asks again next time. If the internet stops, run it again and it goes on where it stopped.
It never deletes an existing database. Then open http://127.0.0.1:5000 and log in:

**Full demo account:** `jonathan@bizznalatics.com` / `Demo@1234`

It has a valuation dashboard, listings, a watchlist and an inquiry already filled in. For the admin pages, use the admin account below.

**Updating from an older version?** Start it once with `.\run.bat`. It adds the missing tables and keeps your data.

To do the same steps by hand, follow parts 1 to 3.

## 1. Create the database in MySQL Workbench 8.0 CE
1. Open MySQL Workbench and double-click **Local instance MySQL80**. Enter your root password.
2. **File > Open SQL Script…** and pick `sql/schema.sql`.
3. Click the **lightning bolt** (Execute) or press **Ctrl+Shift+Enter**.
4. Do the same for `sql/seed.sql` (demo data), then `sql/analytics.sql` and `sql/analytics_seed.sql`, then every file in `sql/features`, 01 to 13 in order.
5. In the Navigator, click the refresh icon under **Schemas**. You will see `business_listing` with 38 tables and the view `v_listing_cards`.

Test it in a new query tab:
```sql
USE business_listing;
SHOW TABLES;
SELECT title, asking_price, ebitda_margin, status FROM listings;
SELECT * FROM v_listing_cards WHERE status = 'active' ORDER BY views DESC;
```
`schema.sql` starts with `DROP DATABASE IF EXISTS`, so running it again resets everything.

**Already have the database from before the change to rupees?** Run `sql/convert_to_rupees.sql` once. It keeps your data.

## 2. Set your MySQL password
Copy `.env.example` to `.env` and put your MySQL root password in `DB_PASSWORD`. Git ignores `.env`.

## 3. Run (Windows, VS Code terminal)
```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python run.py
```
Open http://127.0.0.1:5000

## Demo accounts (password `Demo@1234`)
| Email | Role |
|---|---|
| jonathan@bizznalatics.com | Seller, full dashboard data |
| sarah@bizznalatics.com | Seller |
| michael@bizznalatics.com | Buyer |
| priya@bizznalatics.com | Consultant |
| admin@bizznalatics.com | Administrator |

## Security
| Risk | What the app does | Where |
|---|---|---|
| SQL injection | Every value goes through `%s` placeholders | `app/models/`, `app/models/database/connection.py` |
| Stolen passwords | Stored only as scrypt hashes | `app/models/utils/security.py` |
| Password guessing | 5 wrong tries for an account blocks that address for 15 minutes | `app/models/services/rate_limiter.py` |
| Finding out who has an account | Same message and same work for unknown emails | `AuthController.login` |
| Forged login cookies | Random signing key, made on first run and kept out of Git | `config.py` |
| Someone else still signed in | Changing the password signs out other devices | `User.login_stamp` |
| Walking straight into an open account | Everybody logs in again after the browser is closed, the app is restarted or 8 hours have passed | `AuthController.login`, `load_session_user` |
| Injected scripts | Jinja escapes text, and a content security policy blocks unknown scripts | `app/__init__.py` |
| Forged forms (CSRF) | Every POST needs a secret token | `BaseController._verify_csrf` |
| Reading or editing others' data | Owner checks; drafts are private; a listing is public only after an admin approved it | `ListingController`, `Listing` |
| Reading confidential documents | Encrypted with AES-256 in the database, opened only after the NDA, every opening is recorded | `FileVault`, `Document` |
| Stolen reset links | Only a hash is stored; a link works once, for 30 minutes | `PasswordReset` |

**Keep `.document_key`.** The app makes this file on its first run, and without it nobody can open the encrypted documents. Git ignores it, so copy it yourself when you move the app to another computer.

Attempt counts are kept in memory, so they reset when the app restarts. Before putting the site online, use https
with `HTTPS_ONLY=1`, a proper web server instead of `python run.py`, one process (the login check belongs to one start of the app), and remove the demo accounts.

## Assistant and stock advice
- **Assistant** (`app/models/services/assistant.py`): `Question` finds the days and the product, sales channel or payment method in what the owner asked. `TopicClassifier` says what the question is about, and that `Topic` answers with a sentence, figures and a `Chart`. It remembers the last questions, so "and Khalti?" works. Every figure comes from `SalesReport`, so an answer always matches the dashboard. The AI only helps to understand the question and never writes a figure.
- **Everyday conversation** (`app/models/services/conversation.py`): a message that is not about the business goes to a language model on this computer. It never sees the sales, and a reply with an amount of money that nobody mentioned is thrown away. Every computer with 8 GB of memory or more runs the 4B version of Qwen. On our laptop (i7-11800H, RTX 3050 Ti) a reply took 1 to 3 seconds on the graphics card and about 4 seconds without it. A card needs 3.1 GB free to be used. Slower processors take longer. NVIDIA, AMD and Intel cards work through Vulkan, which is part of the normal graphics driver, so CUDA is not needed. A reply that repeats an earlier one is written again. It can be wrong about facts, and it has no internet. It writes poor Nepali itself, so `Translator` (`app/models/services/translator.py`) turns a Nepali message into English for it and its reply into Nepali. That works for Nepali letters, for Nepali typed in English letters ("malai bhok lagyo") and for "roast my friend, in Nepali". Translated jokes can lose their point. Without the translator, small talk in Nepali is a set of replies we wrote (`NepaliSmallTalk`). The 4B version needs about 3 GB of memory. A computer with less than 8 GB gets the smaller 2B version. Without either, the assistant answers business questions only.
- **Profit for each product**: advert spending is recorded for a platform, not for a product. Each product carries the part of a platform's cost that matches its part of the sales there, and the answer says that this is an estimate.
- **What we trained** (`app/models/ai/train.py`): the classifier that picks the topic, on questions we wrote ourselves (393 in English, 385 in Nepali). For English it works on the numbers that `all-MiniLM-L6-v2` makes of a sentence, for Nepali on pieces of words. On questions that were kept out of the training it found the right topic for 42 of 46 in English and 21 of 25 in Nepali. For 50 spoken Nepali questions, read by computer voices, it was 42. Real people in a noisy shop will be harder.
- **Voice** (`app/models/services/voice.py`): press the microphone, choose English or Nepali beside it, and speak. The recording is turned into text on this computer and is not saved. A spoken question gets a spoken reply: Nepali from the Piper voice, English from the voice built into the computer.
- **Profit** is sales minus the cost of the goods sold and the adverts. Rent and wages are not recorded.
- **Ad success** is the share of ad weeks (one platform, one week) whose sales left more profit than the adverts cost.
- **Stock advice** (`app/models/services/stock_advisor.py`): `ChronosForecaster` predicts sales with the Hugging Face model below, `DemandForecaster` with simple maths. A product that would run out before a delivery plus 7 spare days gets an order that lasts 30 days after it arrives. Stock for more than 90 days is too much. `StockAdvisor` calls `per_day()` on either one the same way.
- **Ready-made models**: we did not train these, and all of them run on this computer without sending data anywhere. `run.bat` offers them on the first start. To get them yourself, run `venv\Scripts\python.exe -m app.models.ai.download` (about 3.7 GB, too big for Git) and restart the app. Without them the app still works: stock advice uses simple maths, English questions go by their words, there is no microphone and no everyday chat.

  | Model on Hugging Face | Made by | Used for | Runs with |
  |---|---|---|---|
  | `amazon/chronos-bolt-tiny` | Amazon | Predicting sales | Our numpy code, `app/models/services/chronos_model.py` |
  | `sentence-transformers/all-MiniLM-L6-v2` | Sentence Transformers | The meaning of an English question | Our numpy code, `app/models/services/meaning_model.py` |
  | `OpenVoiceOS-Model-Exports/ai4bharat-indicconformer-ne-onnx` | AI4Bharat | Writing down spoken Nepali | sherpa-onnx |
  | `zaidwhys/indictrans2-en-indic-dist-200M-ct2-int8` | AI4Bharat (IndicTrans2), MIT | Translating English into Nepali | ctranslate2 |
  | `manasdutta04/indictrans2-indic-en-dist-200M-ct2` | AI4Bharat (IndicTrans2), MIT | Translating Nepali into English | ctranslate2 |
  | `unsloth/Qwen3.5-2B-GGUF` | Alibaba (Qwen), Apache 2.0 | Everyday conversation on a computer with less than 8 GB of memory | llama-cpp-python |
  | `unsloth/Qwen3.5-4B-GGUF` | Alibaba (Qwen), Apache 2.0 | Everyday conversation in English | llama-cpp-python (Vulkan) |
  | `csukuangfj/sherpa-onnx-whisper-base.en` | OpenAI (Whisper) | Writing down spoken English | sherpa-onnx |
  | `csukuangfj/vits-piper-ne_NP-google-medium` | Piper | Speaking Nepali | sherpa-onnx |
- **Is the sales forecast better than simple maths?** On 120 past forecasts of 37 days (10 demo products, 12 dates) its total error was 7.3%, against 9.5% for the simple maths. The demo sales are invented, so real shops will differ.
- **Already have the database?** `run.bat` adds the new tables, moves the demo businesses to Nepal and keeps your own data.

## Theme and language
- **Theme:** the colours are variables at the top of `app/static/CSS/style.css`. The light theme changes those variables and nothing else.
- **Nepali:** templates stay in English. `PageTranslator` replaces each sentence with the one in `app/static/lang/ne.json`, and `nepali.js` does the same for text that JavaScript writes. `#` in that file stands for a number or a date. A sentence that is missing there is shown in English. Text inside `translate="no"` was written by people and is never changed. The CSV report stays in English.

## Landing page
How one request to `/` moves through the MVC layers:
1. `HomeRoutes` sends the URL to `HomeController.index()` (controller).
2. It creates a `LandingContent` object (service), which builds the `Plan`, `PaymentMethod` and sample `Listing` objects.
3. `app/templates/landing.html` (view) loops over those objects to make the page.
4. `app/static/JS/landing/` adds behaviour: `i18n.js` (languages) and `main.js` (everything else).
5. `app/static/JS/backdrop.js` draws the background and the glass cards, here and on every page of the app. `Flight` moves the camera: it starts close on the summit, flies backwards down the valley and lands on a meadow by the river. The pictures are in `app/static/images/scene/`.
6. `app/static/JS/elephant.js` walks the elephant from the Rs 1,000 note through that meadow. `elephant-steps.webp` says how far each part of its body moves between two pictures, so the walk stays smooth.
7. `app/static/JS/power.js` picks one of three graphics levels, so the site also runs on weak computers:

   | Level | For | What it does |
   |---|---|---|
   | full | a good graphics card | the whole moving scene behind glass cards |
   | medium | small laptops and phones | the same scene with smaller pictures and simpler sums |
   | light | no graphics card, 2 GB of memory or 2 cores | plain pictures that only move while you scroll, flat cards |

   The site measures its own speed and goes down a level if the computer cannot keep up. To choose one yourself, add `?graphics=light` (or `medium`, `full`, `auto`) to any address.

- **Prices:** set `PLAN_PRICES` in `config.py`.
- **Text:** English is in `landing.html` and `landing_content.py`. Nepali is in `i18n.js` under the same key.
- **Payment logos:** `app/static/images/payments/`. They come from each company's own brand pack, so keep their colours and shape. A method without a logo shows a line icon.
- **Photos:** the customer cards use `shop.jpg`, `restaurant.jpg` and `factory.jpg` in `app/static/images/landing/`. Save a new picture under the same name to change one. Without a photo the page draws a stand-in.

## Your own photos
The About page uses SVG illustrations in `app/static/images/`. To use real photos, add `hero.jpg`, `sellers.jpg`,
`buyers.jpg` or `consultants.jpg` (or .png/.webp) to `app/static/images/`. They are picked up automatically.

## Troubleshooting
| Message | Fix |
|---|---|
| "Database problem" page | MySQL service not running, or wrong `DB_PASSWORD` in `.env` |
| `Unknown database 'business_listing'` | Run `schema.sql` in Workbench first |
| `Access denied for user 'root'` | Wrong password in `.env` |
| The chat is slow, or still uses the small model | Run `run.bat` once, which replaces the old llama-cpp-python, then `venv\Scripts\python.exe -m app.models.ai.download` for the 4B model |
| `ModuleNotFoundError: mysql` | Activate the venv and run `pip install -r requirements.txt` |
