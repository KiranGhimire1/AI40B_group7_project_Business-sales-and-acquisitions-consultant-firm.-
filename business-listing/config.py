"""Application settings. Put DB_PASSWORD in a .env file next to this one (see .env.example)."""
import os
import secrets
from datetime import timedelta
from pathlib import Path


def _load_env_file(path):
    """Read KEY=value lines from .env. Real environment variables take priority."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and not key.lstrip().startswith("#"):
            os.environ.setdefault(key.strip(), value.strip())


_load_env_file(Path(__file__).with_name(".env"))


def load_secret_key(path, name="SECRET_KEY"):
    """The key that signs login cookies. Anyone who knows it can sign in as any user, so it is
    never written in the code: it comes from .env, or is made once and kept in a private file."""
    if os.environ.get(name):
        return os.environ[name]
    if not path.exists():
        path.write_text(secrets.token_hex(32), encoding="utf-8")
    return path.read_text(encoding="utf-8").strip()


def _is_on(name):
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


class Config:
    SECRET_KEY = load_secret_key(Path(__file__).with_name(".secret_key"))
    # Locks the uploaded documents. Without this key they cannot be opened again, so keep a copy of the file.
    DOCUMENT_KEY = load_secret_key(Path(__file__).with_name(".document_key"), "DOCUMENT_KEY")
    DEBUG = _is_on("DEBUG")  # shows code and errors in the browser, so only for your own computer

    # ---- MySQL 8.0 connection (the same details you use in MySQL Workbench 8.0 CE) ----
    DB_HOST = os.environ.get("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.environ.get("DB_PORT", "3306"))
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")  # set this in .env
    DB_NAME = os.environ.get("DB_NAME", "business_listing")
    DB_POOL_SIZE = 5

    LISTINGS_PER_PAGE = 9

    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _is_on("HTTPS_ONLY")  # turn on when the site runs on https
    MAX_CONTENT_LENGTH = 1024 * 1024  # 1 MB: every form in the app is far smaller

    # Monthly plan prices in rupees, e.g. "starter": 1500. None shows "Price at launch".
    PLAN_PRICES = {"starter": None, "growth": None, "enterprise": None}
