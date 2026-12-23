# Bizz Analytics (Flask + SQLite)

Business sales & acquisitions platform. One app containing every team member's module.

## Run
```
cd bizz-analytics
python -m pip install -r requirements.txt
python app.py            # http://127.0.0.1:5000
python -m pytest         # 53 tests
```
The SQLite database (`database/bizz.db`) and all tables are created on first start; an existing
database is upgraded in place (new tables only, no data is touched).

## Demo accounts (created on first run while `SEED_DEMO_USER = True` in `config.py`)
| Role   | Email                      | Password   |
|--------|----------------------------|------------|
| Seller | demo@bizzanalytics.com     | Demo@1234  |
| Admin  | admin@bizzanalytics.com    | Admin@1234 |

Register a **buyer** or **consultant** account from the sign-up page. Admins cannot self-register.
Set `SEED_DEMO_USER = False` (and use a real `SECRET_KEY`) before deploying.

## Modules
| Area | Files |
|------|-------|
| Registration / login / logout, profile, settings | `routes/auth.py`, `profile.py`, `settings.py` |
| Dashboard (US-04) | `routes/dashboard.py` |
| Buyer watchlist (US-08) | `routes/watchlist.py` |
| Business valuation (US-09) | `routes/valuation.py` |
| **Listings + marketplace** (seller submits, everyone browses verified businesses) | `routes/listings.py`, `listings_browse / listing_detail / listing_form / my_listings.html` |
| **Admin dashboard + listing verification** (US-28, US-29) | `routes/admin.py`, `admin.html` |

### How listings work
1. Seller / consultant submits a listing at **My Listings -> Add listing** (status `pending`).
2. An admin approves or rejects it at **Admin** (approve = published, reject = draft).
3. Only `published` + `approved` listings appear in **Listings** (Browse). Editing a listing sends it back for verification.
4. A buyer's **+ Watchlist** button on a listing adds it to their existing Watchlist (stage *Interested*, value = asking price).

Permissions are enforced on the server (`login_required`, `role_required` in `utils/decorators.py`); hiding a menu item is never the only check.
