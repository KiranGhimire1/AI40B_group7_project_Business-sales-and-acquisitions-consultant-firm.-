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


def execute(sql, args=()):
    db = get_db()
    cur = db.execute(sql, args)
    db.commit()
    return cur


def init_db():
    schema = os.path.join(os.path.dirname(__file__), "schema.sql")
    db = get_db()
    with open(schema, encoding="utf-8") as f:
        db.executescript(f.read())
    db.commit()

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


def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)
        init_db()
