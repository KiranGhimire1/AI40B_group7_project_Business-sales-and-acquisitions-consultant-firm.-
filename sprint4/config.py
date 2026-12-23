"""Central configuration for Bizz Analytics (Sprint 1: US-03 Profile, US-30 Logout)."""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # CHANGE THIS in production (use an environment variable).
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")

    DATABASE = os.path.join(BASE_DIR, "database", "bizz.db")

    # Profile photo uploads
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads", "avatars")
    MAX_CONTENT_LENGTH = 3 * 1024 * 1024          # hard request limit (3 MB)
    MAX_AVATAR_BYTES = 2 * 1024 * 1024            # allowed avatar size (2 MB)
    ALLOWED_IMAGE_TYPES = {"png", "jpg", "jpeg", "webp"}

    # Session handling (token stored server-side so logout can invalidate it)
    # NOTE: not "SESSION_COOKIE_NAME" - that is a built-in Flask key used for its own flash cookie.
    AUTH_COOKIE_NAME = "bizz_session"
    SESSION_HOURS = 8
    COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "0") == "1"   # set 1 behind HTTPS

    # Email re-verification (US-03: "Email changes require re-verification")
    EMAIL_TOKEN_HOURS = 24
    # There is no mail server in development, so the verification link is
    # shown on screen and printed in the terminal. Set to False in production
    # and plug in a real email service.
    DEV_SHOW_VERIFY_LINK = True

    # Demo account created on first run
    SEED_DEMO_USER = True
# Sprint 4 - MySQL Database Settings
SECRET_KEY = Config.SECRET_KEY

MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
MYSQL_USER = os.environ.get("MYSQL_USER", "root")
MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "flask_crud")