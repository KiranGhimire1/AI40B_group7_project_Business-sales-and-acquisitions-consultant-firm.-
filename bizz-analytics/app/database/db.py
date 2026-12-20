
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
    """Run a write statement and commit. Returns the cursor."""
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
    """Return the column names of an existing table."""
    return {
        row["name"]
        for row in db.execute(f"PRAGMA table_info({table})")
    }


def _migrate_consultant_profile_columns(db):
    """Safely add fields required for US-17 to existing users tables."""
    columns = _table_columns(db, "users")

    migrations = {
        "specialization": (
            "ALTER TABLE users ADD COLUMN "
            "specialization TEXT NOT NULL DEFAULT ''"
        ),
        "experience_years": (
            "ALTER TABLE users ADD COLUMN "
            "experience_years INTEGER NOT NULL DEFAULT 0 "
            "CHECK (experience_years >= 0)"
        ),
        "availability": (
            "ALTER TABLE users ADD COLUMN "
            "availability TEXT NOT NULL DEFAULT 'Available' "
            "CHECK (availability IN ('Available', 'Busy', 'Unavailable'))"
        ),
    }

    for column, sql in migrations.items():
        if column not in columns:
            db.execute(sql)

    db.execute(
        """CREATE INDEX IF NOT EXISTS idx_users_consultants
           ON users (role, industry, specialization)"""
    )
    db.commit()


def _prepare_valuations_migration(db):
    """Move an old business_valuations table aside if it lacks currency."""
    cols = _table_columns(db, "business_valuations")

    if cols and "currency" not in cols:
        db.execute("DROP TABLE IF EXISTS business_valuations_old")
        db.execute("DROP INDEX IF EXISTS idx_valuations_user")
        db.execute(
            "ALTER TABLE business_valuations "
            "RENAME TO business_valuations_old"
        )
        db.commit()
        return True

    return False


def _finish_valuations_migration(db):
    """Copy old valuation rows into the new table, then drop the old table."""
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


def init_db():
    schema = os.path.join(os.path.dirname(__file__), "schema.sql")
    db = get_db()

    migrating = _prepare_valuations_migration(db)

    with open(schema, encoding="utf-8") as f:
        db.executescript(f.read())

    db.commit()

    if migrating:
        _finish_valuations_migration(db)

    # Add consultant profile fields to existing databases.
    _migrate_consultant_profile_columns(db)

    if (
        current_app.config.get("SEED_DEMO_USER")
        and not query_one("SELECT id FROM users LIMIT 1")
    ):
        ts = now_iso()

        execute(
            """INSERT INTO users
                   (name, email, password_hash, role, email_verified,
                    company, phone, location, industry, bio,
                    created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                "Sanjay Sharma",
                "demo@bizzanalytics.com",
                generate_password_hash("Demo@1234"),
                "seller",
                1,
                "Himalayan Trading Pvt. Ltd.",
                "+977 9800000000",
                "Kathmandu, Nepal",
                "Retail",
                "Family-owned retail business exploring a sale.",
                ts,
                ts,
            ),
        )


def init_app(app):
    app.teardown_appcontext(close_db)

    with app.app_context():
        db_dir = os.path.dirname(app.config["DATABASE"])

        if db_dir:
            os.makedirs(db_dir, exist_ok=True)

        init_db()
