"""SQLite helpers (one connection per request)."""
import os
import sqlite3
from datetime import datetime, timezone

from flask import current_app, g
from werkzeug.security import generate_password_hash


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def now_iso() -> str:
    return utcnow().isoformat()


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query_one(sql, args=()):
    return get_db().execute(sql, args).fetchone()


def query_all(sql, args=()):
    return get_db().execute(sql, args).fetchall()


def execute(sql, args=()):
    """Run a write statement and commit. Returns the cursor
    (use cursor.lastrowid for inserts, cursor.rowcount for updates/deletes)."""
    db = get_db()
    try:
        cur = db.execute(sql, args)
        db.commit()
        return cur
    except sqlite3.Error:
        db.rollback()
        raise


def insert(sql, args=()):
    """Run an INSERT and return the new row id."""
    return execute(sql, args).lastrowid


def _table_columns(db, table):
    return {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}


def _prepare_valuations_migration(db):
    """If an old business_valuations table exists (before currency/revenue
    columns were added), move it aside so schema.sql can create the new one."""
    cols = _table_columns(db, "business_valuations")
    if cols and "currency" not in cols:
        db.execute("DROP TABLE IF EXISTS business_valuations_old")
        db.execute("DROP INDEX IF EXISTS idx_valuations_user")
        db.execute("ALTER TABLE business_valuations RENAME TO business_valuations_old")
        db.commit()
        return True
    return False


def _finish_valuations_migration(db):
    """Copy rows from the old table into the new one, then drop the old table."""
    db.execute(
        """INSERT INTO business_valuations
               (id, user_id, business_name, industry, currency,
                annual_revenue, annual_profit, total_assets, total_liabilities,
                profit_multiple, profit_value, asset_value, estimated_value,
                valuation_method, assumptions, created_at, updated_at)
           SELECT id, user_id, business_name, industry, 'NPR',
                  annual_revenue, annual_profit, total_assets, total_liabilities,
                  profit_multiple, profit_value, asset_value,
                  COALESCE(estimated_value, asset_value),
                  CASE WHEN valuation_method IN ('profit_based', 'asset_based')
                       THEN valuation_method ELSE 'asset_based' END,
                  assumptions, created_at, updated_at
           FROM business_valuations_old"""
    )
    db.execute("DROP TABLE business_valuations_old")
    db.commit()

def _ensure_column(db, table, column, ddl):
    """Add a column to an existing table (CREATE TABLE IF NOT EXISTS never changes old tables)."""
    if column not in _table_columns(db, table):
        db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")
        db.commit()

def init_db():
    schema = os.path.join(os.path.dirname(__file__), "schema.sql")
    db = get_db()

    migrating = _prepare_valuations_migration(db)

    with open(schema, encoding="utf-8") as f:
        db.executescript(f.read())
    db.commit()

    if migrating:
        _finish_valuations_migration(db)

    # US-16 Calendar: reminder columns were added after the first version of the meetings table
    _ensure_column(db, "meetings", "reminder_minutes", "INTEGER NOT NULL DEFAULT 0")
    _ensure_column(db, "meetings", "reminder_ack", "INTEGER NOT NULL DEFAULT 0")

    if current_app.config.get("SEED_DEMO_USER") and not query_one("SELECT id FROM users LIMIT 1"):
        ts = now_iso()
        execute(
            """INSERT INTO users (name, email, password_hash, role, email_verified,
                                  company, phone, location, industry, bio, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("Sanjay Sharma", "demo@bizzanalytics.com", generate_password_hash("Demo@1234"),
             "seller", 1, "Himalayan Trading Pvt. Ltd.", "+977 9800000000", "Kathmandu, Nepal",
             "Retail", "Family-owned retail business exploring a sale.", ts, ts),
        )

    if current_app.config.get("SEED_DEMO_USER"):
        _seed_demo_admin()
        _seed_demo_listings()


def _seed_demo_admin():
    """Demo admin so the verification queue (US-28/29) can be tried. Registration cannot create admins."""
    if query_one("SELECT id FROM users WHERE role = 'admin' LIMIT 1"):
        return
    ts = now_iso()
    execute(
        """INSERT INTO users (name, email, password_hash, role, email_verified,
                              company, location, created_at, updated_at)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        ("Bizz Admin", "admin@bizzanalytics.com", generate_password_hash("Admin@1234"),
         "admin", 1, "Bizzanalytics", "Kathmandu, Nepal", ts, ts),
    )


def _seed_demo_listings():
    """Three sample listings (owned by the demo seller) so Browse is not empty on first run."""
    if query_one("SELECT id FROM listings LIMIT 1"):
        return
    seller = query_one("SELECT id FROM users WHERE email = ?", ("demo@bizzanalytics.com",))
    if seller is None:
        return
    ts = now_iso()
    samples = [
        # name, industry, location, price, revenue, profit, assets, description, status, verification
        ("Himalayan Coffee House", "Restaurant & Food", "Kathmandu, Nepal", 8500000, 12000000, 2600000, 4000000,
         "Established neighbourhood cafe with loyal customers and room for expansion.", "published", "approved"),
        ("Everest Digital Studio", "Technology", "Lalitpur, Nepal", 12500000, 17500000, 4200000, 2500000,
         "Creative and digital services studio serving small and medium businesses.", "published", "approved"),
        ("Green Valley Agro", "Other", "Chitwan, Nepal", 6500000, 9000000, 1800000, 3500000,
         "Small agricultural business with stable local distribution.", "pending", "pending"),
    ]
    for name, industry, loc, price, rev, profit, assets, desc, status, ver in samples:
        execute(
            """INSERT INTO listings (user_id, business_name, industry, location, asking_price,
                                     annual_revenue, annual_profit, assets, description,
                                     status, verification_status, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (seller["id"], name, industry, loc, price, rev, profit, assets, desc, status, ver, ts, ts),
        )


def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        db_dir = os.path.dirname(app.config["DATABASE"])
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        init_db()