# Bizznalatics – Business Listing Platform

Python + Flask, **MVC**, **OOP** (classes, objects, encapsulation, inheritance, abstraction, polymorphism)
and **plain MySQL 8.0** (MySQL Workbench 8.0 CE). **No ORM** (no Sequelize, Prisma, SQLAlchemy), **no SQLite**.
Every query is hand-written SQL through one `Database` class.

## Pages
| Page | URL | What it does |
|---|---|---|
| Home (landing) | `/` | Animated landing page, sample dashboard, plans, payment methods, English / Nepali switch |
| About | `/about` | Find/Evaluate/Connect/Close, live marketplace stats, featured listings, contact form |
| Dashboard | `/dashboard` | Enterprise valuation, health score, EBITDA margin donut, revenue breakdown, YoY trend, multiple & benchmarks, automated deal fixes |
| Business Listings | `/listings` | Live search, industry filter, sort, price range, pagination, watchlist hearts |
| Listing detail | `/listings/<id>` | Metrics, seller card, send inquiry, similar listings |
| List / edit a business | `/listings/new`, `/listings/<id>/edit` | "Prepare Exit Plan" pre-fills it from your business data |
| My Listings, Watchlist, Inquiries | `/my-listings`, `/watchlist`, `/inquiries` | Manage your own deals |
| My Business | `/business` | Company details, yearly financials, revenue streams (feeds the dashboard) |
| Profile, Activity | `/profile`, `/activity` | Account details, password, history |

## Structure (MVC)
```
app.py                  Application class (builds the Flask app)
config.py               Config class (MySQL connection details)
database/
  schema.sql            MySQL 8 tables, CHECK constraints, generated column, VIEW
  seed.sql              Demo data (4 users, 10 industries, 13 listings, financials)
  convert_to_rupees.sql Updates a database made before the change to rupees
  connection.py         Database class (singleton, connection pool, plain SQL)
models/       (M)       BaseModel (abstract) -> User, Listing, Category, Business,
                        FinancialRecord, RevenueStream, Benchmark, Inquiry,
                        WatchlistItem, TipAction, ActivityLog, ContactMessage
services/               ValuationEngine; DealTip (abstract) -> 8 tip subclasses; TipEngine;
                        LandingContent, Plan, PaymentMethod (abstract) -> WalletPayment,
                        QrPayment, BankTransfer
controllers/  (C)       BaseController (abstract) -> Home, Auth, Dashboard, Listing, Business, Profile
templates/    (V)       Jinja HTML pages + partials
static/                 css/, js/ (ES6 classes: Toast, Api, AjaxForm, charts, search), img/
utils/                  Validator, PasswordHasher, Money (rupees)
tests/                  Landing page tests: python -m unittest
```

**Where the OOP is**
- *Inheritance*: every model extends `BaseModel`; every controller extends `BaseController`; every tip extends `DealTip`; every payment method extends `PaymentMethod`; JS charts extend `Chart`.
- *Abstraction*: `BaseModel.from_row/to_dict`, `BaseController._register_routes`, `DealTip.applies/impact/description`, `PaymentMethod.instructions` are abstract methods.
- *Encapsulation*: private attributes such as `User.__password_hash`, `Database.__pool`, `ValuationEngine.__history`; read-only `@property` access.
- *Polymorphism*: `TipEngine` calls `applies()` / `impact()` on 8 different tip classes the same way; `landing.html` calls `instructions()` on 3 payment classes the same way.

## 1. Create the database in MySQL Workbench 8.0 CE
1. Open MySQL Workbench and double-click **Local instance MySQL80**. Enter your root password.
2. **File > Open SQL Script…** and pick `database/schema.sql`.
3. Click the **lightning bolt** (Execute) or press **Ctrl+Shift+Enter**.
4. Do the same for `database/seed.sql` (demo data).
5. In the Navigator, click the refresh icon under **Schemas**. You will see `business_listing` with 12 tables and the view `v_listing_cards`.

Test it in a new query tab:
```sql
USE business_listing;
SHOW TABLES;
SELECT title, asking_price, ebitda_margin, status FROM listings;
SELECT * FROM v_listing_cards WHERE status = 'active' ORDER BY views DESC;
```
`schema.sql` starts with `DROP DATABASE IF EXISTS`, so running it again resets everything.

**Already have the database from before the change to rupees?** Run `database/convert_to_rupees.sql` once. It keeps your data.

## 2. Set your MySQL password
Copy `.env.example` to `.env` and put your MySQL root password in `DB_PASSWORD`. Git ignores `.env`.

## 3. Run (Windows, VS Code terminal)
```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

## Demo accounts (password `Demo@1234`)
| Email | Role |
|---|---|
| jonathan@bizznalatics.com | Seller, full dashboard data |
| sarah@bizznalatics.com | Seller |
| michael@bizznalatics.com | Buyer |
| priya@bizznalatics.com | Consultant |

## Landing page
How one request to `/` moves through the MVC layers:
1. `HomeController.index()` (controller) handles the URL.
2. It creates a `LandingContent` object (service), which builds the `Plan`, `PaymentMethod` and sample `Listing` objects.
3. `templates/landing.html` (view) loops over those objects to make the page.
4. `static/js/landing/` adds behaviour: `i18n.js` (languages), `scene.js` (moving scenery), `main.js` (everything else).

- **Prices:** set `PLAN_PRICES` in `config.py`.
- **Text:** English is in `landing.html` and `landing_content.py`. Nepali is in `i18n.js` under the same key.
- **Photos:** save them in `static/img/landing/` as `valley-storm.jpg`, `valley-sunrise.jpg`, `terraces.jpg`,
  `notebook.jpg`, `shop.jpg`, `restaurant.jpg` and `factory.jpg`. Until then the page draws a stand-in.

## Your own photos
The About page uses SVG illustrations in `static/img/`. To use real photos, add `hero.jpg`, `sellers.jpg`,
`buyers.jpg` or `consultants.jpg` (or .png/.webp) to `static/img/`. They are picked up automatically.

## Troubleshooting
| Message | Fix |
|---|---|
| "Database problem" page | MySQL service not running, or wrong `DB_PASSWORD` in `.env` |
| `Unknown database 'business_listing'` | Run `schema.sql` in Workbench first |
| `Access denied for user 'root'` | Wrong password in `.env` |
| `ModuleNotFoundError: mysql` | Activate the venv and run `pip install -r requirements.txt` |
