BIZZ ANALYTICS — SPRINT 2
========================

This standalone Flask/SQLite module implements the Sprint 2 allocation from the group message:
1. US-08 Watchlist
2. US-09 Business Valuation
3. US-28 Admin Dashboard
4. US-29 Listing Verification

It also retains the earlier Sprint 2 dashboard/listing/browse prototype screens where useful. It does not implement Sprint 3 features.

REQUIREMENTS
- Python 3.10+
- Flask

RUN
1. Extract this folder.
2. Open a terminal in the bizz_sprint2 folder.
3. Install Flask:  python -m pip install flask
4. Start:          python app.py
5. Open:            http://127.0.0.1:5000

DEMO ROLE SWITCHER
Use the Demo role selector in the top navigation:
- Seller: submit and edit listings; new/edited listings enter verification queue.
- Buyer: browse verified listings and save/remove items from watchlist.
- Admin: open Admin Dashboard, inspect queue, approve or reject listings.

VALUATION
The calculator uses a simple illustrative method: (annual profit × industry multiple) + (assets × 0.8). Multiples are demo assumptions only, not professional valuation advice.

DATABASE
SQLite database bizz_sprint2.db is created automatically beside app.py. Delete it only if you want to reset the demo data.

IMPORTANT LIMITATION
The role switcher is for classroom demonstration, not real authentication or authorization. Before production, connect this module to your Sprint 1 login/users and enforce admin permissions server-side using authenticated user IDs. Set a strong Flask secret key, add CSRF protection, and test database migration/backups.


## Unified dashboard integration

The Sprint 2 Flask application has been combined with the Bizz Analytics dashboard design. The main dashboard now uses the warm brown/beige visual theme while retaining the existing Sprint 2 workflows and routes:

- Dashboard overview with database-derived listing, revenue, profit, asset and watchlist totals.
- Seller listing creation, editing, and publish/unpublish controls (publishing remains gated by admin approval).
- Verified business marketplace and search filters.
- Buyer watchlist.
- Indicative business valuation calculator.
- Admin listing verification queue.
- Seller / Buyer / Admin demo-role selector.

### Run locally

1. Install Python 3.10+.
2. From this project folder, run `python -m pip install -r requirements.txt`.
3. Run `python app.py`.
4. Open `http://127.0.0.1:5000` in your browser.

The application uses SQLite (`bizz_sprint2.db`) and creates/migrates its tables on startup. The included sample database is for demonstration. The valuation shown on the dashboard is calculated from the financial figures stored on listings using the same indicative industry-multiple and asset formula as the valuation module. It is not a professional valuation.

### Integration notes

This is a Flask + Jinja + SQLite demo integration, not a connection to teammates' separately hosted services. To connect those modules, agree on their API endpoints, authentication/session approach, database ownership and field formats, then replace or extend the local database queries. The role selector is a demo role switch, not production authentication. Before deployment, configure a strong secret key, add CSRF protection and proper user accounts/authorization, and run behind a production WSGI server.
