"""Application settings. Put DB_PASSWORD in a .env file next to this one (see .env.example)."""
import os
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


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-long-random-string")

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

    # Monthly plan prices in rupees, e.g. "starter": 1500. None shows "Price at launch".
    PLAN_PRICES = {"starter": None, "growth": None, "enterprise": None}
