"""Tests for Browse Business, Logout, Profile Management and Buyer Matching
(and the login / register they depend on).

They run against a THROW-AWAY database called `flask_crud_test` that they create and drop themselves,
using the MySQL server / user / password from config.py. Your real database is never touched.

Run from the project root (virtual environment active, MySQL running):
    pip install pytest
    python -m pytest tests/test_app.py -v
"""
import io
import pathlib
import re
import sys

import pymysql
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config  # noqa: E402

TEST_DB = "flask_crud_test"
DEMO = ("demo@bizznalatics.com", "Demo@1234")          # buyer
SELLER = ("seller@bizznalatics.com", "Demo@1234")
INVESTOR = ("investor@bizznalatics.com", "Demo@1234")  # buyer
SEED_EMAILS = (DEMO[0], SELLER[0], INVESTOR[0])
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


# ------------------------------------------------------------------ fixtures
def _connect(database=None):
    return pymysql.connect(host=config.MYSQL_HOST, user=config.MYSQL_USER, password=config.MYSQL_PASSWORD,
                           database=database, autocommit=True, cursorclass=pymysql.cursors.DictCursor)


@pytest.fixture(scope="session")
def app():
    server = _connect()
    server.cursor().execute(f"DROP DATABASE IF EXISTS {TEST_DB}")
    server.cursor().execute(f"CREATE DATABASE {TEST_DB} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    original = config.MYSQL_DATABASE
    config.MYSQL_DATABASE = TEST_DB                    # the app's Database class now talks to the scratch database
    from app import create_app
    flask_app = create_app()                           # creates the tables and the starter data
    yield flask_app
    config.MYSQL_DATABASE = original
    server.cursor().execute(f"DROP DATABASE IF EXISTS {TEST_DB}")
    server.close()


@pytest.fixture(scope="session")
def original_hash(app):
    connection = _connect(TEST_DB)
    cursor = connection.cursor()
    cursor.execute("SELECT password FROM users WHERE email = %s", (DEMO[0],))
    value = cursor.fetchone()["password"]
    connection.close()
    return value


@pytest.fixture()
def db(app, original_hash):
    """A connection to the test database. Before every test the demo data is put back as it was."""
    connection = _connect(TEST_DB)
    cursor = connection.cursor()
    cursor.execute("DELETE FROM user_sessions")
    cursor.execute("DELETE FROM business_listing WHERE business_name LIKE 'Bulk %%'")
    cursor.execute("UPDATE users SET name='Demo User', email=%s, password=%s, company='Demo Holdings', phone='', "
                   "location='', industry='', bio='', avatar='', pending_email=NULL, pending_email_token=NULL, "
                   "pending_email_expires=NULL, notify_offers=1, notify_deals=1, notify_marketing=0 WHERE id = 1",
                   (DEMO[0], original_hash))
    cursor.execute("UPDATE users SET company = 'Ivy Capital' WHERE id = 2")      # (the upgrade test empties the company column)
    cursor.execute("UPDATE users SET company = 'Sam Group' WHERE id = 3")
    cursor.execute("DELETE FROM users WHERE id > 3")             # accounts made by a test (the 3 demo users have ids 1 to 3)
    cursor.execute("DELETE FROM buyer_preferences WHERE user_id = 1")
    cursor.execute("INSERT INTO buyer_preferences (user_id, industries, locations, min_price, max_price) "
                   "VALUES (1, 'Restaurant,Retail,Construction', 'TX,CO,AZ', 300000, 1000000)")
    yield connection
    connection.close()


@pytest.fixture()
def client(app, db):
    return app.test_client()


def log_in(client, account=DEMO):
    return client.post("/login", data={"email": account[0], "password": account[1]})


@pytest.fixture()
def me(client):
    log_in(client)
    return client


def csrf(client):
    with client.session_transaction() as session:
        return session["csrf"]


def post(client, url, **data):
    """POST a form with the CSRF token of this browser."""
    return client.post(url, data={"csrf_token": csrf(client), **data})


def names(client, query=""):
    html = client.get(f"/businesses/results{query}").get_data(as_text=True)
    return re.findall(r'class="biz__link"[^>]*>([^<]+)<', html)


def matched(client, query=""):
    """(name, score) of every business on the buyer's matching page."""
    html = client.get(f"/matching{query}").get_data(as_text=True)
    return [(name, int(score)) for score, name in
            re.findall(r'aria-label="(\d+) percent match".*?class="match__top"><span class="tag">[^<]*</span>\s*<h2><a href="[^"]*">([^<]+)</a>', html, re.S)]


def session_rows(db):
    cursor = db.cursor()
    cursor.execute("SELECT COUNT(*) AS total FROM user_sessions")
    return cursor.fetchone()["total"]


def user_row(db, email=DEMO[0]):
    cursor = db.cursor()
    cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
    return cursor.fetchone()


# ------------------------------------------------------------------ database and structure
def test_tables_and_starter_data_exist(db):
    cursor = db.cursor()
    for table, minimum in (("users", 3), ("business_listing", 10), ("valuation", 8), ("user_sessions", 0), ("buyer_preferences", 2)):
        cursor.execute(f"SELECT COUNT(*) AS total FROM {table}")
        assert cursor.fetchone()["total"] >= minimum, table


def test_create_tables_can_run_again_without_duplicates(app, db):
    from app.models.database import Database
    Database.create_tables()
    cursor = db.cursor()
    cursor.execute("SELECT (SELECT COUNT(*) FROM business_listing) AS b, (SELECT COUNT(*) FROM users WHERE email IN (%s,%s,%s)) AS u", SEED_EMAILS)
    row = cursor.fetchone()
    assert row["b"] == 10 and row["u"] == 3


def test_an_old_users_table_is_upgraded(app, db):
    """A database made by the first version (users without the profile columns) must keep working."""
    from app.models.database import Database
    cursor = db.cursor()
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
    for column in ("company", "bio", "avatar", "notify_marketing"):
        cursor.execute(f"ALTER TABLE users DROP COLUMN {column}")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
    Database.create_tables()
    cursor.execute("SELECT company, bio, avatar, notify_marketing FROM users WHERE id = 1")
    assert cursor.fetchone() is not None


def test_all_pages_open(me):
    for url in ("/", "/about", "/contact", "/help", "/login", "/register", "/dashboard", "/profile", "/businesses", "/matching"):
        assert me.get(url, follow_redirects=True).status_code == 200, url


# ------------------------------------------------------------------ register and login
@pytest.mark.parametrize("name,email,password,confirm,role,message", [
    ("A", "a@x.com", "Password1", "Password1", "buyer", "Name must be"),
    ("Ann Lee", "not-an-email", "Password1", "Password1", "buyer", "valid email"),
    ("Ann Lee", "ann@x.com", "short", "short", "buyer", "at least 8 characters"),
    ("Ann Lee", "ann@x.com", "Password1", "Different1", "buyer", "do not match"),
    ("Ann Lee", DEMO[0], "Password1", "Password1", "buyer", "already exists"),
    ("", "ann@x.com", "Password1", "Password1", "buyer", "fill in all the fields"),
    ("Ann Lee", "ann@x.com", "Password1", "Password1", "admin", "Choose an account type"),
])
def test_register_validation(client, name, email, password, confirm, role, message):
    response = client.post("/register", data={"name": name, "email": email, "password": password,
                                              "confirm_password": confirm, "role": role})
    assert response.status_code == 200 and message in response.get_data(as_text=True)


@pytest.mark.parametrize("role", ["buyer", "seller", "consultant"])
def test_register_creates_a_user_with_a_hashed_password_and_the_chosen_role(client, db, role):
    response = client.post("/register", data={"name": "Ann Lee", "email": "ann@x.com", "password": "Password1",
                                              "confirm_password": "Password1", "role": role}, follow_redirects=True)
    assert "Account created" in response.get_data(as_text=True)
    row = user_row(db, "ann@x.com")
    assert "Password1" not in row["password"] and row["role"] == role
    assert log_in(client, ("ann@x.com", "Password1")).status_code == 302


def test_login_wrong_password_and_empty_form(client, db):
    bad = log_in(client, (DEMO[0], "nope"))
    assert bad.status_code == 401 and "incorrect" in bad.get_data(as_text=True)
    assert "enter your email and password" in client.post("/login", data={"email": "", "password": ""}).get_data(as_text=True)
    assert session_rows(db) == 0


def test_login_creates_a_server_side_session_and_goes_to_the_dashboard(client, db):
    response = log_in(client)
    assert response.status_code == 302 and response.headers["Location"].endswith("/dashboard")
    assert session_rows(db) == 1
    with client.session_transaction() as session:
        assert session["user_id"] == 1 and session["role"] == "buyer"
    assert "Welcome back" in client.get("/dashboard").get_data(as_text=True)


def test_login_next_only_allows_this_site(client):
    assert client.post("/login?next=/businesses", data={"email": DEMO[0], "password": DEMO[1]}).headers["Location"].endswith("/businesses")
    other = client.application.test_client()
    assert other.post("/login?next=//evil.example", data={"email": DEMO[0], "password": DEMO[1]}).headers["Location"].endswith("/dashboard")


def test_private_pages_need_login(client):
    for url in ("/dashboard", "/profile", "/businesses", "/businesses/1", "/matching"):
        response = client.get(url)
        assert response.status_code == 302 and "/login" in response.headers["Location"], url
    assert client.get("/businesses/results").status_code == 401
    for url in ("/profile/update", "/profile/photo", "/profile/password", "/matching/preferences"):
        assert client.post(url).status_code == 302, url


# ------------------------------------------------------------------ Logout
def test_logout_ends_the_session_and_shows_the_login_page(me, db):
    assert session_rows(db) == 1
    response = me.post("/logout", data={"csrf_token": csrf(me)}, follow_redirects=True)
    assert "You have been logged out successfully." in response.get_data(as_text=True)
    assert session_rows(db) == 0
    assert me.get("/dashboard").status_code == 302


def test_logout_really_kills_a_copied_cookie(app, me):
    stolen = me.get_cookie("session").value
    me.post("/logout", data={"csrf_token": csrf(me)})
    thief = app.test_client()
    thief.set_cookie("session", stolen)                    # replaying the old browser cookie must not work
    assert thief.get("/dashboard").status_code == 302


def test_logout_needs_the_csrf_token_and_post(me, db):
    assert me.post("/logout").status_code == 403
    assert me.post("/logout", data={"csrf_token": "wrong"}).status_code == 403
    assert me.get("/logout").status_code == 405
    assert session_rows(db) == 1 and me.get("/dashboard").status_code == 200


def test_logout_twice_is_harmless(client):
    response = client.post("/logout", follow_redirects=True)
    assert response.status_code == 200 and "logged out successfully" in response.get_data(as_text=True)


def test_logout_all_devices(app, db):
    laptop, phone, other = app.test_client(), app.test_client(), app.test_client()
    log_in(laptop), log_in(phone), log_in(other, INVESTOR)
    assert session_rows(db) == 3
    response = post(laptop, "/logout/all")
    assert response.status_code == 303
    assert phone.get("/dashboard").status_code == 302          # the phone is logged out too
    assert other.get("/dashboard").status_code == 200          # other people are not affected


def test_logout_all_needs_login_and_csrf(client, me):
    assert me.post("/logout/all").status_code == 403
    assert client.application.test_client().post("/logout/all").status_code == 302


def test_expired_session_is_rejected_and_cleaned_up(me, db):
    db.cursor().execute("UPDATE user_sessions SET expires_at = UTC_TIMESTAMP() - INTERVAL 1 MINUTE")
    db.commit()
    assert me.get("/dashboard").status_code == 302
    assert session_rows(db) == 0


def test_pages_are_not_cached_by_the_browser(me):
    assert "no-store" in me.get("/dashboard").headers["Cache-Control"]


def test_logout_buttons_are_on_the_sidebar_and_profile(me):
    assert 'action="/logout"' in me.get("/dashboard").get_data(as_text=True)
    profile = me.get("/profile").get_data(as_text=True)
    assert 'action="/logout"' in profile and 'action="/logout/all"' in profile and csrf(me) in profile


# ------------------------------------------------------------------ Browse Business
def test_only_verified_businesses_are_listed(me):
    shown = names(me)
    assert len(shown) == 9 and "Green Valley Agro" not in shown


def test_card_shows_industry_location_ask_revenue_profit_and_na(me):
    html = me.get("/businesses").get_data(as_text=True)
    for text in ("Restaurant", "Austin, TX", "$850k", "$1.2M", "$310k"):
        assert text in html
    assert "N/A" in me.get("/businesses/results?q=bakery").get_data(as_text=True)


def test_filters_search_and_sort(me):
    assert set(names(me, "?industry=Restaurant")) == {"Riverside Bistro", "Corner Bakery"}
    assert names(me, "?location=austin") == ["Riverside Bistro"]
    assert set(names(me, "?price_min=600000&price_max=900000")) == {"Riverside Bistro", "PeakGear Outfitters", "Summit Roofing Co"}
    assert set(names(me, "?revenue_min=2000000")) == {"Precision Mold Works", "Harborview Realty Group"}
    assert names(me, "?q=RIVER") == ["Riverside Bistro"] and names(me, "?q=manufact") == ["Precision Mold Works"]
    assert names(me, "?industry=Restaurant&price_max=500000") == ["Corner Bakery"]
    assert names(me, "?sort=price_desc")[0] == "CloudLedger" and names(me, "?sort=price_asc")[0] == "Corner Bakery"
    assert names(me, "?sort=profit_desc")[0] == "Precision Mold Works"


def test_odd_input_is_safe(me, db):
    assert names(me, "?q=%27%20OR%201%3D1%3B%20DROP%20TABLE%20valuation%3B--") == []
    assert names(me, "?q=%25") == [] and len(names(me, "?price_min=abc&sort=1;DROP")) == 9
    cursor = db.cursor()
    cursor.execute("SELECT COUNT(*) AS total FROM valuation")
    assert cursor.fetchone()["total"] == 8


def test_no_results_message_and_dropdown(me):
    html = me.get("/businesses/results?q=zzzz").get_data(as_text=True)
    assert "No businesses match these filters" in html and "Clear filters" in html
    page = me.get("/businesses").get_data(as_text=True)
    assert "Manufacturing" in page and "Agriculture" not in page


def test_pagination(me, db):
    cursor = db.cursor()
    for number in range(30):
        cursor.execute("INSERT INTO business_listing (business_name, industry, location, asking_price, status) "
                       "VALUES (%s, 'Retail', 'Anywhere', %s, 'Verified')", (f"Bulk {number:02d}", 1000 + number))
    first = me.get("/businesses/results").get_data(as_text=True)
    assert "39 businesses found" in first and "Page 1 of 4" in first and first.count('class="biz"') == 12
    assert me.get("/businesses/results?page=4").get_data(as_text=True).count('class="biz"') == 3
    assert me.get("/businesses/results?page=99").get_data(as_text=True).count('class="biz"') == 3


def test_business_page(me, db):
    cursor = db.cursor()
    cursor.execute("SELECT id FROM business_listing WHERE business_name='CloudLedger'")
    html = me.get(f"/businesses/{cursor.fetchone()['id']}").get_data(as_text=True)
    for text in ("CloudLedger", "$3,200,000", "$800,000", "$510,000", "$3,400,000", "6% below estimate", "64%", "6.3x"):
        assert text in html
    cursor.execute("SELECT id FROM business_listing WHERE status='Pending'")
    assert me.get(f"/businesses/{cursor.fetchone()['id']}").status_code == 404
    assert me.get("/businesses/999999").status_code == 404


def test_dashboard_and_home_use_live_numbers(me, client):
    html = me.get("/dashboard").get_data(as_text=True)
    assert ">9<" in html and "Latest listings" in html
    assert "Verified businesses for sale" in client.application.test_client().get("/").get_data(as_text=True)


# ------------------------------------------------------------------ Profile Management
def test_profile_page_shows_the_saved_details(me):
    html = me.get("/profile").get_data(as_text=True)
    for text in ("Demo User", DEMO[0], "Demo Holdings", "Buyer / Investor", "Change password", "Preferences"):
        assert text in html


def test_details_are_saved_and_shown_everywhere(me, db):
    response = post(me, "/profile/update", name="Demo Renamed", email=DEMO[0], company="New Co", phone="+1 (555) 010-2030",
                    industry="Retail", location="Austin, TX", bio="Looking for good deals.")
    assert response.status_code == 302
    row = user_row(db)
    assert (row["name"], row["company"], row["phone"], row["industry"], row["location"]) == \
        ("Demo Renamed", "New Co", "+1 (555) 010-2030", "Retail", "Austin, TX")
    assert "Profile updated successfully" in me.get("/profile").get_data(as_text=True)       # the message is shown once
    assert "Demo Renamed" in me.get("/dashboard").get_data(as_text=True)                     # the sidebar shows the new name


@pytest.mark.parametrize("field,value,message", [
    ("name", "A", "Name must be"), ("name", "x" * 81, "Name must be"), ("email", "not-an-email", "valid email"),
    ("phone", "abc", "valid phone"), ("industry", "Pirates", "from the list"), ("bio", "x" * 301, "300 characters"),
    ("company", "x" * 101, "100 characters"), ("location", "x" * 101, "100 characters"),
])
def test_profile_validation_errors_keep_what_was_typed(me, db, field, value, message):
    data = dict(name="Demo User", email=DEMO[0], company="Demo Holdings", phone="", industry="", location="", bio="")
    data[field] = value
    response = post(me, "/profile/update", **data)
    html = response.get_data(as_text=True)
    assert response.status_code == 422 and message in html and "Please fix the highlighted fields" in html
    assert user_row(db)["name"] == "Demo User"                                      # nothing was saved


def test_changing_the_email_needs_verification(me, db):
    post(me, "/profile/update", name="Demo User", email="renamed@bizznalatics.com", company="", phone="", industry="", location="", bio="")
    row = user_row(db)
    assert row["email"] == DEMO[0] and row["pending_email"] == "renamed@bizznalatics.com"
    html = me.get("/profile").get_data(as_text=True)
    assert "Verify your new email" in html
    link = re.search(r'href="[^"]*(/profile/verify-email/[^"]+)"', html).group(1)
    assert me.get(link).status_code == 302
    row = user_row(db, "renamed@bizznalatics.com")
    assert row is not None and row["pending_email"] is None
    assert "Email verified" in me.get("/profile?notice=email_verified").get_data(as_text=True)
    assert log_in(me.application.test_client(), ("renamed@bizznalatics.com", DEMO[1])).status_code == 302


def test_typing_the_current_email_back_cancels_the_change(me, db):
    post(me, "/profile/update", name="Demo User", email="renamed@bizznalatics.com", company="", phone="", industry="", location="", bio="")
    post(me, "/profile/update", name="Demo User", email=DEMO[0], company="", phone="", industry="", location="", bio="")
    assert user_row(db)["pending_email"] is None


def test_resend_and_cancel_the_pending_email(me, db):
    assert "no email change" in me.get(post(me, "/profile/email/resend").headers["Location"]).get_data(as_text=True)
    post(me, "/profile/update", name="Demo User", email="renamed@bizznalatics.com", company="", phone="", industry="", location="", bio="")
    first = user_row(db)["pending_email_token"]
    post(me, "/profile/email/resend")
    assert user_row(db)["pending_email_token"] != first
    post(me, "/profile/email/cancel")
    assert user_row(db)["pending_email"] is None


def test_a_wrong_or_expired_verification_link_is_refused(me, db):
    post(me, "/profile/update", name="Demo User", email="renamed@bizznalatics.com", company="", phone="", industry="", location="", bio="")
    me.get("/profile/verify-email/wrong-token")
    assert user_row(db)["email"] == DEMO[0]
    token = user_row(db)["pending_email_token"]
    db.cursor().execute("UPDATE users SET pending_email_expires = UTC_TIMESTAMP() - INTERVAL 1 HOUR WHERE id = 1")
    db.commit()
    me.get(f"/profile/verify-email/{token}")
    assert user_row(db)["email"] == DEMO[0]


def test_notice_text_comes_from_a_fixed_code_not_the_url(me):
    html = me.get("/profile?notice=email_verified&text=You+won+a+prize").get_data(as_text=True)
    assert "Email verified" in html and "prize" not in html


def test_cannot_take_another_users_email(me, db):
    response = post(me, "/profile/update", name="Demo User", email=SELLER[0], company="", phone="", industry="", location="", bio="")
    assert response.status_code == 422 and "already used" in response.get_data(as_text=True)


def test_profile_forms_need_the_csrf_token(me, db):
    response = me.post("/profile/update", data={"name": "Hacked Name", "email": DEMO[0]})
    assert response.status_code == 302 and user_row(db)["name"] == "Demo User"
    assert "Security check failed" in me.get("/profile").get_data(as_text=True)


def test_photo_upload_replace_and_remove(me, db, app, tmp_path, monkeypatch):
    monkeypatch.setattr(app, "static_folder", str(tmp_path))                           # keep test photos out of the project
    def upload(content, name="me.png"):
        return me.post("/profile/photo", data={"csrf_token": csrf(me), "photo": (io.BytesIO(content), name)}, content_type="multipart/form-data")
    folder = pathlib.Path(tmp_path, "uploads", "avatars")
    upload(PNG)
    first = user_row(db)["avatar"]
    assert first.endswith(".png") and (folder / first).exists()
    assert first in me.get("/dashboard").get_data(as_text=True)                        # the sidebar shows the photo
    upload(PNG, "second.png")
    second = user_row(db)["avatar"]
    assert second != first and not (folder / first).exists() and (folder / second).exists()    # old file deleted
    post(me, "/profile/photo/remove")
    assert user_row(db)["avatar"] == "" and not (folder / second).exists()


def test_photo_upload_rejects_fake_big_and_empty_files(me, db, app, tmp_path, monkeypatch):
    monkeypatch.setattr(app, "static_folder", str(tmp_path))
    def upload(content, name="me.png"):
        data = {"csrf_token": csrf(me)}
        if content is not None:
            data["photo"] = (io.BytesIO(content), name)
        return me.post("/profile/photo", data=data, content_type="multipart/form-data", follow_redirects=True).get_data(as_text=True)
    assert "Unsupported file" in upload(b"<?php echo 1;")                              # a real image is checked, not the name
    assert "too large" in upload(PNG + b"0" * (2 * 1024 * 1024))
    assert "Choose an image" in upload(None)
    assert user_row(db)["avatar"] == ""


def test_preferences_are_saved(me, db):
    post(me, "/profile/preferences", notify_marketing="on", notify_deals="on")
    row = user_row(db)
    assert (row["notify_offers"], row["notify_deals"], row["notify_marketing"]) == (0, 1, 1)
    html = me.get("/profile").get_data(as_text=True)
    assert html.count("checked") >= 2


def test_change_password_logs_out_the_other_devices_only(app, db):
    laptop, phone = app.test_client(), app.test_client()
    log_in(laptop), log_in(phone)
    post(laptop, "/profile/password", current_password=DEMO[1], new_password="NewPass123", confirm_password="NewPass123")
    assert laptop.get("/dashboard").status_code == 200            # this browser stays logged in
    assert phone.get("/dashboard").status_code == 302             # the other device is logged out
    assert log_in(app.test_client(), (DEMO[0], DEMO[1])).status_code == 401
    assert log_in(app.test_client(), (DEMO[0], "NewPass123")).status_code == 302


@pytest.mark.parametrize("current,new,confirm,message", [
    ("wrong", "NewPass123", "NewPass123", "current password is not correct"),
    (DEMO[1], "short", "short", "at least 8 characters"),
    (DEMO[1], "NewPass123", "Other1234", "do not match"),
    (DEMO[1], DEMO[1], DEMO[1], "different from the current"),
])
def test_change_password_errors(me, db, current, new, confirm, message):
    before = user_row(db)["password"]
    response = post(me, "/profile/password", current_password=current, new_password=new, confirm_password=confirm)
    assert response.status_code == 422 and message in response.get_data(as_text=True)
    assert user_row(db)["password"] == before


# ------------------------------------------------------------------ Buyer Matching
def test_buyer_matches_are_ranked_with_percentages_and_reasons(me):
    html = me.get("/matching").get_data(as_text=True)
    assert matched(me) == [("Summit Roofing Co", 100), ("PeakGear Outfitters", 100), ("Riverside Bistro", 100), ("Corner Bakery", 75)]
    for text in ("Industry:", "Budget:", "Location:", "Asking $850k is within your budget", "Restaurant is one of your industries",
                 "Portland, OR is not in your locations"):
        assert text in html


def test_the_minimum_score_filter(me):
    assert len(matched(me, "?min=0")) == 9 and len(matched(me, "?min=80")) == 3 and len(matched(me, "?min=60")) == 4
    assert len(matched(me, "?min=banana")) == 4                           # a wrong value falls back to 40
    assert "No business matches at 80%" not in me.get("/matching?min=80").get_data(as_text=True)


def test_saving_new_preferences_changes_the_matches(me, db):
    response = post(me, "/matching/preferences", industries=["SaaS", "Technology"], locations="Remote", min_price="3000000",
                    max_price="4000000", min_revenue="500000", min_profit="")
    assert response.status_code == 302
    assert matched(me)[0] == ("CloudLedger", 100)
    cursor = db.cursor()
    cursor.execute("SELECT industries, locations, max_price FROM buyer_preferences WHERE user_id = 1")
    row = cursor.fetchone()
    assert row["industries"] == "SaaS,Technology" and row["locations"] == "Remote" and int(row["max_price"]) == 4000000
    assert "3000000" in me.get("/matching").get_data(as_text=True)         # the form shows what was saved


@pytest.mark.parametrize("data,message", [
    ({"industries": ["Pirates"]}, "from the list"),
    ({"min_price": "abc"}, "must be a number"),
    ({"min_price": "-5"}, "zero or more"),
    ({"min_price": "900", "max_price": "100"}, "at least the minimum budget"),
    ({"locations": "x" * 256}, "255 characters"),
])
def test_preference_validation(me, db, data, message):
    response = post(me, "/matching/preferences", **data)
    assert response.status_code == 422 and message in response.get_data(as_text=True)
    cursor = db.cursor()
    cursor.execute("SELECT industries FROM buyer_preferences WHERE user_id = 1")
    assert cursor.fetchone()["industries"] == "Restaurant,Retail,Construction"        # unchanged


def test_matching_with_no_preferences_asks_for_them_and_clearing_works(me, db):
    post(me, "/matching/preferences/clear")
    html = me.get("/matching").get_data(as_text=True)
    assert "Tell us what you are looking for" in html
    cursor = db.cursor()
    cursor.execute("SELECT COUNT(*) AS total FROM buyer_preferences WHERE user_id = 1")
    assert cursor.fetchone()["total"] == 0
    assert "Set your preferences" in me.get("/dashboard").get_data(as_text=True)


def test_matching_forms_need_the_csrf_token_and_a_buyer_account(app, me, db):
    assert me.post("/matching/preferences", data={"industries": ["SaaS"]}).status_code == 302
    cursor = db.cursor()
    cursor.execute("SELECT industries FROM buyer_preferences WHERE user_id = 1")
    assert cursor.fetchone()["industries"] == "Restaurant,Retail,Construction"
    seller = app.test_client()
    log_in(seller, SELLER)
    response = post(seller, "/matching/preferences", industries=["SaaS"])
    assert response.status_code == 302 and "dashboard" in response.headers["Location"]


def test_seller_sees_the_buyers_that_suit_each_business_without_emails(app, db):
    seller = app.test_client()
    log_in(seller, SELLER)
    html = seller.get("/matching").get_data(as_text=True)
    assert "Riverside Bistro" in html and "CloudLedger" in html and "Corner Bakery" not in html     # only the seller's businesses
    assert "Demo User" in html and "Ivy Investor" in html and "Ivy Capital" in html
    assert DEMO[0] not in html and INVESTOR[0] not in html
    cloud = html.split("CloudLedger")[1].split("</section>")[0]                                      # CloudLedger's block
    assert "Ivy Investor" in cloud and "Demo User" not in cloud


def test_other_account_types_get_a_friendly_page(app, db):
    client = app.test_client()
    client.post("/register", data={"name": "Cy Consultant", "email": "cy@x.com", "password": "Password1",
                                   "confirm_password": "Password1", "role": "consultant"})
    log_in(client, ("cy@x.com", "Password1"))
    assert "for buyers and business owners" in client.get("/matching").get_data(as_text=True)


def test_business_page_and_dashboard_show_the_match(me, db):
    cursor = db.cursor()
    cursor.execute("SELECT id FROM business_listing WHERE business_name='Riverside Bistro'")
    html = me.get(f"/businesses/{cursor.fetchone()['id']}").get_data(as_text=True)
    assert "A 100% match for you" in html and "Edit your preferences" in html
    assert "Your best matches" in me.get("/dashboard").get_data(as_text=True)
    seller = me.application.test_client()
    log_in(seller, SELLER)
    assert "Interested buyers" in seller.get("/dashboard").get_data(as_text=True)


def test_matcher_scores_each_rule(app):
    from app.models.buyer_matcher import BuyerMatcher
    matcher = BuyerMatcher()
    business = {"id": 1, "industry": "Retail", "location": "Denver, CO", "asking_price": 640000, "revenue": 1400000, "profit": 195000}
    from decimal import Decimal
    none = {"industries": [], "locations": [], "min_price": None, "max_price": None, "min_revenue": None, "min_profit": None}
    assert matcher.score(none, business) is None and not matcher.has_criteria(none)
    assert matcher.score({**none, "industries": ["retail"]}, business)["score"] == 100                 # case does not matter
    assert matcher.score({**none, "industries": ["SaaS"], "locations": ["CO"]}, business)["score"] == 40    # 20 of 50
    near = matcher.score({**none, "max_price": Decimal(600000)}, business)                             # 6.7% over: half points
    assert near["score"] == 50 and near["reasons"][0]["status"] == "partial"
    assert matcher.score({**none, "max_price": Decimal(300000)}, business)["score"] == 0
    assert matcher.score({**none, "min_revenue": Decimal(2000000), "min_profit": Decimal(100000)}, business)["score"] == 50
    assert matcher.score({**none, "min_revenue": Decimal(1)}, {**business, "revenue": None})["score"] == 0


# ------------------------------------------------------------------ errors and OOP
def test_database_down_is_friendly(me, monkeypatch):
    monkeypatch.setattr(config, "MYSQL_PASSWORD", "wrong-password")
    page = me.get("/businesses")
    assert page.status_code == 503 and "unavailable" in page.get_data(as_text=True) and "Traceback" not in page.get_data(as_text=True)
    assert me.post("/logout", data={"csrf_token": "x"}).status_code == 503       # never pretends to log out
    assert me.application.test_client().get("/").status_code == 200              # the home page still opens


def test_money_format():
    from app.controllers.base_controller import BaseController as B
    assert [B.money_short(v) for v in (850000, 1250000, 999999, 3200000, None, 1500)] == ["$850k", "$1.3M", "$1M", "$3.2M", "N/A", "$1.5k"]


def test_base_controller_helpers(app):
    from flask import session
    from app.controllers.base_controller import BaseController
    controller = BaseController()
    with app.test_request_context("/", method="POST", data={"name": "  Ann  ", "email": " a@x.com"}):
        assert controller.get_form_data("name", "email", "missing") == ("Ann", "a@x.com", "")
        session["user_id"], session["role"] = 7, "buyer"
        assert controller.get_current_user_id() == 7 and controller.get_current_role() == "buyer"
        response = controller.flash_and_redirect("Hello", "info", "auth.login")
        assert response.status_code == 302 and response.headers["Location"].endswith("/login")


def test_four_pillars_are_in_the_code():
    from app.controllers.auth_controller import AuthController
    from app.controllers.base_controller import BaseController
    from app.controllers.buyer_matching_controller import BuyerMatchingController
    from app.controllers.profile_controller import ProfileController
    from app.models.base_model import BaseModel
    from app.models.buyer_matcher import BuyerMatcher
    from app.models.buyer_preference import BuyerPreference
    from app.models.business import Business
    from app.models.database import Database
    from app.models.match_rule import BudgetRule, IndustryRule, LocationRule, MatchRule, ProfitRule, RevenueRule
    from app.models.user import User
    from app.models.user_session import UserSession
    from app.models.validator import (ChoiceValidator, EmailValidator, MoneyValidator, NameValidator, PasswordValidator,
                                      PhoneValidator, TextValidator, Validator)

    with pytest.raises(TypeError):                                   # abstraction: these cannot be used directly
        BaseModel()
    with pytest.raises(TypeError):
        MatchRule()
    with pytest.raises(TypeError):
        Validator()
    models = (User, Business, UserSession, BuyerPreference)
    assert all(issubclass(model, BaseModel) for model in models)                                  # inheritance
    assert all(issubclass(c, BaseController) for c in (AuthController, ProfileController, BuyerMatchingController))
    assert {m().table for m in models} == {"users", "business_listing", "user_sessions", "buyer_preferences"}  # overriding
    rules = [r() for r in (IndustryRule, BudgetRule, LocationRule, RevenueRule, ProfitRule)]
    assert all(isinstance(r, MatchRule) for r in rules) and sum(r.weight for r in rules) == 100      # polymorphism
    checks = [NameValidator(), EmailValidator(), PasswordValidator(), PhoneValidator(), TextValidator("T", 3),
              ChoiceValidator("c", ("a",)), MoneyValidator("m")]
    assert all(isinstance(c, Validator) for c in checks) and all(isinstance(c.check("x" * 500), str) for c in checks)
    assert isinstance(BuyerMatcher().rules[0], MatchRule) and isinstance(BuyerMatcher().businesses, Business)   # composition
    user = User("Ann", "ann@x.com", "Password1")
    assert user.check_password("Password1") and not hasattr(user, "password")                     # encapsulation
    with pytest.raises(AttributeError):
        Database().__connection
