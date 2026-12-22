"""Session-token logic. The cookie holds a random token; the DB holds only its hash.

Logout (US-30) = delete the row, so a stolen/old cookie can never be used again.
"""
import hashlib
import secrets
from datetime import timedelta

from flask import current_app

from app.database.db import execute, now_iso, query_one, utcnow
from datetime import datetime


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(user_id: int):
    token = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(24)
    hours = current_app.config["SESSION_HOURS"]
    expires = utcnow() + timedelta(hours=hours)
    execute(
        "INSERT INTO sessions (token_hash, user_id, csrf_token, created_at, expires_at) VALUES (?,?,?,?,?)",
        (_hash(token), user_id, csrf, now_iso(), expires.isoformat()),
    )
    return token, expires


def get_session(token: str | None):
    """Return (user_row, csrf_token) for a valid token, otherwise None."""
    if not token:
        return None
    row = query_one(
        """SELECT s.id AS sid, s.csrf_token, s.expires_at, u.*
           FROM sessions s JOIN users u ON u.id = s.user_id
           WHERE s.token_hash = ?""",
        (_hash(token),),
    )
    if row is None:
        return None
    if datetime.fromisoformat(row["expires_at"]) <= utcnow():
        execute("DELETE FROM sessions WHERE id = ?", (row["sid"],))
        return None
    return row, row["csrf_token"]


def destroy_session(token: str | None) -> bool:
    if not token:
        return False
    cur = execute("DELETE FROM sessions WHERE token_hash = ?", (_hash(token),))
    return cur.rowcount > 0


def destroy_all_sessions(user_id: int) -> int:
    return execute("DELETE FROM sessions WHERE user_id = ?", (user_id,)).rowcount
