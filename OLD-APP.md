# The team's first version: Bizz Analytics

This is the earlier app in the main folder. **The final app is in [`business-listing`](business-listing).**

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
old_app.py                  Application class (builds the Flask app)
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
python old_app.py
```

Open http://127.0.0.1:5000, click **Create an account**, then sign in.

## Troubleshooting

| Message | Fix |
|---|---|
| "Database problem" page | MySQL service not running, or wrong `DB_PASSWORD` in `config.py` |
| `Unknown database 'bizz_analytics'` | Run `schema.sql` in Workbench first |
| `Access denied for user 'root'` | Wrong password in `config.py` |
| `ModuleNotFoundError: mysql` | Activate the venv and run `pip install -r requirements.txt` |
