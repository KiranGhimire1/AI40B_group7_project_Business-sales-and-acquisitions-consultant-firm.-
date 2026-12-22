# Bizznalatics: Group 7 final app

**The final app for this project is in the [`business-listing`](business-listing) folder.**

You need Python 3.10+ and MySQL 8.0 running. On Windows, run these from the main folder of the project:

```powershell
cd business-listing
.\run.bat
```

Then open http://127.0.0.1:5000 and log in with `jonathan@bizznalatics.com` / `Demo@1234`.
The first run asks for your MySQL root password and creates the database with demo data.

The [app README](business-listing/README.md) explains the structure, security and manual setup.
The rest of this page describes the team's earlier work in the main folder.

---

<!-- <<<<<<< HEAD
# AI40B_group7_project_Business-sales-and-acquisitions-consultant-firm.-
=======
# Bizz Analytics - Sprint 1 (US-03 Profile Management, US-30 Logout)

Python + Flask, **MVC**, **OOP**, and **plain MySQL 8.0** (MySQL Workbench 8.0 CE).
No ORM, no SQLite.

## Search, My Deals, Messaging, Share link

Run `database/schema.sql` again in Workbench to add the `businesses`, `deals` and
`messages` tables (your existing accounts are kept).

| Page | What it does |
|---|---|
| `/listings` | Search by keyword, category, location and price; post a listing |
| `/listings/<id>` | Details, share link, message the seller |
| `/deals` | Deals you are buying or selling, and your listings |
| `/messages` | One chat per deal (refresh to see new messages) |
| `/share/<token>` | Public view of a listing |

## Structure

```
app.py                      Application class (builds the Flask app)
config.py                   Config class (MySQL details)
database/
  schema.sql                MySQL script - run in Workbench
  connection.py             Database class (connection pool, plain SQL)
models/                     M - BaseModel -> User, ActivityLog
controllers/                C - BaseController -> Auth, Dashboard, Profile
templates/  static/         V - HTML, CSS, JS
utils/                      Validator, PasswordHasher
```

## 1. Create the database in MySQL Workbench 8.0 CE

1. Open MySQL Workbench and double-click your local connection (usually `Local instance MySQL80`). Enter the root password.
2. `File > Open SQL Script...` and choose `database/schema.sql`.
3. Click the lightning-bolt button (**Execute**) or press `Ctrl+Shift+Enter`.
4. In the Navigator panel click the refresh icon. Under **Schemas** you will see `bizz_analytics` with tables `users` and `activity_log`.

Check it with:

```sql
USE bizz_analytics;
SHOW TABLES;
SELECT * FROM users;
```

## 2. Set the password in config.py

Open `config.py` and set `DB_PASSWORD` to your MySQL root password
(or set the environment variable `DB_PASSWORD`).

## 3. Run

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000, click **Create an account**, then sign in.

## Troubleshooting

| Message | Fix |
|---|---|
| "Database problem" page | MySQL service not running, or wrong `DB_PASSWORD` in `config.py` |
| `Unknown database 'bizz_analytics'` | Run `schema.sql` in Workbench first |
| `Access denied for user 'root'` | Wrong password in `config.py` |
| `ModuleNotFoundError: mysql` | Activate the venv and run `pip install -r requirements.txt` |
>>>>>>> feature/kiran-bizz-analytics -->

# Bizz Analytics

Business sales and acquisitions consultant firm project.

## Features
- User authentication
- Profile management
- Business listings
- Deals tracking
- Messaging

## How to run
1. Create MySQL database using `database/schema.sql`
2. Set password in `config.py`
3. `pip install -r requirements.txt`
4. `python app.py`