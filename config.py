"""Application settings. Edit DB_PASSWORD to match your MySQL Workbench root password."""
import os
from datetime import timedelta


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-long-random-string")

    # ---- MySQL 8.0 connection (the same details you use in MySQL Workbench) ----
    DB_HOST = os.environ.get("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.environ.get("DB_PORT", "3306"))
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "8068")        # <-- put your password here
    DB_NAME = os.environ.get("DB_NAME", "bizz_analytics")
    DB_POOL_SIZE = 5

    CURRENCY = os.environ.get("CURRENCY", "NPR")  # shown before every price

    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
