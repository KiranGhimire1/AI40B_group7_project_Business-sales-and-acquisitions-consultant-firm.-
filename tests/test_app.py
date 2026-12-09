"""Tests for Browse Business + Logout (and the login / register they depend on).

They run against a THROW-AWAY database called `flask_crud_test` that they create and drop themselves,
using the MySQL server / user / password from config.py. Your real database is never touched.

Run from the project root (virtual environment active, MySQL running):
    pip install pytest
    python -m pytest tests/test_app.py -v
"""
import pathlib
import re
import sys

import pymysql
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config  # noqa: E402

TEST_DB = "flask_crud_test"
DEMO = ("demo@bizzanalytics.com", "Demo@1234")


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


@pytest.fixture()
def db(app):
    connection = _connect(TEST_DB)
    cursor = connection.cursor()
    cursor.execute("DELETE FROM user_sessions")
    cursor.execute("DELETE FROM users WHERE email <> %s", (DEMO[0],))
    cursor.execute("DELETE FROM business_listing WHERE business_name LIKE 'Bulk %%'")
    yield connection
    connection.close()


@pytest.fixture()
def client(app, db):
    return app.test_client()


def log_in(client, email=DEMO[0], password=DEMO[1]):
    return client.post("/login", data={"email": email, "password": password})


@pytest.fixture()
def me(client):
    log_in(client)
    return client


def csrf(client):
    with client.session_transaction() as session:
        return session["csrf"]


def names(client, query=""):
    html = client.get(f"/businesses/results{query}").get_data(as_text=True)
    return re.findall(r'class="biz__link"[^>]*>([^<]+)<', html)


def session_rows(db):
    cursor = db.cursor()
    cursor.execute("SELECT COUNT(*) AS total FROM user_sessions")
    return cursor.fetchone()["total"]


# ------------------------------------------------------------------ database and structure
def test_tables_and_starter_data_exist(db):
    cursor = db.cursor()
    for table, minimum in (("users", 1), ("business_listing", 10), ("valuation", 8), ("user_sessions", 0)):
        cursor.execute(f"SELECT COUNT(*) AS total FROM {table}")
        assert cursor.fetchone()["total"] >= minimum, table


def test_create_tables_can_run_again_without_duplicates(app, db):
    from app.models.database import Database
    Database.create_tables()
    cursor = db.cursor()
    cursor.execute("SELECT COUNT(*) AS total FROM business_listing")
    assert cursor.fetchone()["total"] == 10


def test_all_pages_of_the_class_project_open(me):
    for url in ("/", "/about", "/contact", "/help", "/login", "/register", "/dashboard", "/profile", "/businesses"):
        assert me.get(url, follow_redirects=True).status_code == 200, url


# ------------------------------------------------------------------ register and login
@pytest.mark.parametrize("name,email,password,confirm,message", [
    ("A", "a@x.com", "Password1", "Password1", "Name must be"),
    ("Ann Lee", "not-an-email", "Password1", "Password1", "valid email"),
    ("Ann Lee", "ann@x.com", "short", "short", "at least 8 characters"),
    ("Ann Lee", "ann@x.com", "Password1", "Different1", "do not match"),
    ("Ann Lee", DEMO[0], "Password1", "Password1", "already exists"),
    ("", "ann@x.com", "Password1", "Password1", "fill in all the fields"),
])
def test_register_validation(client, name, email, password, confirm, message):
    response = client.post("/register", data={"name": name, "email": email, "password": password, "confirm_password": confirm})
    assert response.status_code == 200 and message in response.get_data(as_text=True)


def test_register_creates_a_user_with_a_hashed_password(client, db):
    response = client.post("/register", data={"name": "Ann Lee", "email": "ann@x.com", "password": "Password1",
                                              "confirm_password": "Password1"}, follow_redirects=True)
    assert "Account created" in response.get_data(as_text=True)
    cursor = db.cursor()
    cursor.execute("SELECT password, role FROM users WHERE email='ann@x.com'")
    row = cursor.fetchone()
    assert "Password1" not in row["password"] and row["role"] == "user"
    assert log_in(client, "ann@x.com", "Password1").status_code == 302


def test_login_wrong_password_and_empty_form(client, db):
    bad = log_in(client, password="nope")
    assert bad.status_code == 401 and "incorrect" in bad.get_data(as_text=True)
    assert "enter your email and password" in client.post("/login", data={"email": "", "password": ""}).get_data(as_text=True)
    assert session_rows(db) == 0


def test_login_creates_a_server_side_session_and_goes_to_the_dashboard(client, db):
    response = log_in(client)
    assert response.status_code == 302 and response.headers["Location"].endswith("/dashboard")
    assert session_rows(db) == 1
    assert "Welcome back" in client.get("/dashboard").get_data(as_text=True)


def test_login_next_only_allows_this_site(client):
    assert client.post("/login?next=/businesses", data={"email": DEMO[0], "password": DEMO[1]}).headers["Location"].endswith("/businesses")
    other = client.application.test_client()
    assert other.post("/login?next=//evil.example", data={"email": DEMO[0], "password": DEMO[1]}).headers["Location"].endswith("/dashboard")


def test_private_pages_need_login(client):
    for url in ("/dashboard", "/profile", "/businesses", "/businesses/1"):
        response = client.get(url)
        assert response.status_code == 302 and "/login" in response.headers["Location"], url
    assert client.get("/businesses/results").status_code == 401


# ------------------------------------------------------------------ Logout
def test_logout_ends_the_session_and_shows_the_login_page(me, db):
    assert session_rows(db) == 1
    response = me.post("/logout", data={"csrf_token": csrf(me)}, follow_redirects=True)
    assert "You have been logged out successfully." in response.get_data(as_text=True)
    assert session_rows(db) == 0
    assert me.get("/dashboard").status_code == 302


def test_logout_really_kills_a_copied_cookie(app, me, db):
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
    log_in(laptop), log_in(phone)
    other.post("/register", data={"name": "Bo Kim", "email": "bo@x.com", "password": "Password1", "confirm_password": "Password1"})
    log_in(other, "bo@x.com", "Password1")
    assert session_rows(db) == 3
    response = laptop.post("/logout/all", data={"csrf_token": csrf(laptop)}, follow_redirects=True)
    assert "logged out of all devices" in response.get_data(as_text=True)
    assert phone.get("/dashboard").status_code == 302          # the phone is logged out too
    assert other.get("/dashboard").status_code == 200          # other people are not affected


def test_logout_all_needs_login_and_csrf(client, me):
    assert me.post("/logout/all").status_code == 403
    assert client.application.test_client().post("/logout/all").status_code == 302


def test_expired_session_is_rejected_and_cleaned_up(me, db):
    db.cursor().execute("UPDATE user_sessions SET expires_at = NOW() - INTERVAL 1 MINUTE")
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


def test_database_down_is_friendly(me, monkeypatch):
    monkeypatch.setattr(config, "MYSQL_PASSWORD", "wrong-password")
    page = me.get("/businesses")
    assert page.status_code == 503 and "unavailable" in page.get_data(as_text=True) and "Traceback" not in page.get_data(as_text=True)
    assert me.post("/logout", data={"csrf_token": "x"}).status_code == 503       # never pretends to log out
    assert me.application.test_client().get("/").status_code == 200              # the home page still opens


# ------------------------------------------------------------------ OOP
def test_money_format():
    from app.controllers.base_controller import BaseController as B
    assert [B.money_short(v) for v in (850000, 1250000, 999999, 3200000, None, 1500)] == ["$850k", "$1.3M", "$1M", "$3.2M", "N/A", "$1.5k"]


def test_four_pillars_are_in_the_code():
    from app.controllers.accountcontroller import AccountController
    from app.controllers.base_controller import BaseController
    from app.models.base_model import BaseModel
    from app.models.business import Business
    from app.models.database import Database
    from app.models.user import User
    from app.models.user_session import UserSession
    from app.models.validator import EmailValidator, NameValidator, PasswordValidator, Validator

    with pytest.raises(TypeError):                                   # abstraction: BaseModel cannot be used directly
        BaseModel()
    assert all(issubclass(model, BaseModel) for model in (User, Business, UserSession))          # inheritance
    assert issubclass(AccountController, BaseController)
    assert {m().table for m in (User, Business, UserSession)} == {"users", "business_listing", "user_sessions"}   # overriding
    assert [type(v).__name__ for v in (NameValidator(), EmailValidator(), PasswordValidator())] and \
        all(isinstance(v.check("x"), str) for v in (NameValidator(), EmailValidator(), PasswordValidator()))     # polymorphism
    user = User("Ann", "ann@x.com", "Password1")
    assert user.check_password("Password1") and not hasattr(user, "password")                   # encapsulation
    with pytest.raises(AttributeError):
        Database().__connection
