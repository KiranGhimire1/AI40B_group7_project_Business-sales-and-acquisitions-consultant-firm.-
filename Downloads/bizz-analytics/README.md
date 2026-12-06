# Bizz Analytics: Sprint 1, US-03 Profile Management + US-30 Logout

Flask + SQLite + plain HTML/CSS/JS. Design follows the Figma (tan palette, right sidebar, Profile / Settings / Login frames).

## Run in VS Code
```bash
cd bizz-analytics
python -m venv venv
venv\Scripts\activate          # Windows   (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000 and log in with **demo@bizzanalytics.com / Demo@1234**
(the database `database/bizz.db` is created automatically on first run).

Run the tests: `pytest -v` (22 tests covering the acceptance criteria).

## Folder structure
```
app.py                 app factory, security headers, no-cache for private pages
config.py              settings (secret key, upload limits, session hours)
database/              schema.sql (users, sessions) + db.py helpers
services/auth_service  create / validate / destroy session tokens
routes/
  auth.py              login, register (stand-in for US-01) + LOGOUT (US-30)
  profile.py           PROFILE pages + JSON API (US-03)
  settings.py          notification preferences
  pages.py             placeholders for other team members' screens
utils/                 validators.py, decorators.py (login_required + CSRF)
templates/             base.html, profile.html, settings.html, login.html, partials/
static/css/            base, layout, profile, settings, auth
static/js/             main, profile, settings, logout, auth
tests/                 test_profile_logout.py
```

## How the acceptance criteria are met
**US-03 Profile Management**
- Fields pre-filled with current data (rendered by the server).
- Email change requires re-verification: the new email is held as `pending_email`; the login email only changes after the verification link is opened (24 h expiry). In development the link is shown on the page and printed in the terminal; plug in a real email service in `routes/profile.py` (`_start_email_verification`).
- Saved and reflected immediately via `PUT /api/profile`; name and avatar update in the sidebar without reload.
- Success toast, plus field-level errors on invalid input.
- Extras from the project doc: profile photo (type checked by file signature, max 2 MB), company details, notification preferences.

**US-30 Logout**
- One click: "Log out" in the sidebar and in Settings (plain POST form, works without JS).
- Message: "You have been logged out successfully." on the login page.
- Token invalidated: the session row is deleted in the database, so a copied cookie stops working.
- Redirects to login; Back button cannot show private pages (`Cache-Control: no-store`).
- Extras: "Log out of all devices", other open tabs log out too, POST-only with CSRF protection.

## Merging with teammates
`/login` and `/register` in `routes/auth.py` are a minimal stand-in so this module runs alone. When US-01/US-02 are merged, keep calling `create_session(user_id)` after a successful login. Replace the placeholder pages in `routes/pages.py` with the real Dashboard, Listings, etc.

## Before production
Set `SECRET_KEY` and `COOKIE_SECURE=1` (HTTPS), set `DEV_SHOW_VERIFY_LINK = False`, send real verification emails, and use a production server (gunicorn / waitress), not `debug=True`.
