"""US-16 Calendar. Run:  python -m pytest tests/test_calendar.py"""
from datetime import datetime, timedelta, timezone

import pytest

from app import create_app


from database.db import query_all

@pytest.fixture()
def app(tmp_path):
    return create_app({
        "TESTING": True, "DATABASE": str(tmp_path / "t.db"),
        "UPLOAD_FOLDER": str(tmp_path / "avatars"),
        "DOCUMENT_FOLDER": str(tmp_path / "docs")})


def client_for(app, email, password="Passw0rd1"):
    c = app.test_client()
    c.post("/register", data={"name": "T User", "email": email, "role": "buyer", "password": password})
    assert c.post("/login", data={"email": email, "password": password}).status_code == 302
    return c


def csrf(c):
    html = c.get("/calendar").get_data(as_text=True)
    return html.split('name="csrf-token" content="')[1].split('"')[0]


def call(c, method, url, body=None):
    return getattr(c, method)(url, json=body, headers={"X-CSRF-Token": csrf(c)})


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def future(hours=48, length=1):
    start = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(hours=hours)
    return iso(start), iso(start + timedelta(hours=length))


def payload(**changes):
    start, end = future()
    data = {"title": "Intro call", "start_at": start, "end_at": end}
    data.update(changes)
    return data


# ---------------------------------------------------------------- page
def test_calendar_page_needs_login(app):
    resp = app.test_client().get("/calendar")
    assert resp.status_code == 302 and "/login" in resp.headers["Location"]


def test_calendar_page_loads(app):
    c = client_for(app, "cal@example.com")
    resp = c.get("/calendar")
    assert resp.status_code == 200 and "Calendar" in resp.get_data(as_text=True)
    
    


def test_sidebar_links_to_calendar(app):
    c = client_for(app, "cal@example.com")
    assert 'href="/calendar"' in c.get("/documents").get_data(as_text=True)
    
    


# ---------------------------------------------------------------- database
def test_meetings_table_exists(app):
    with app.app_context():
        cols = {r["name"] for r in query_all("PRAGMA table_info(meetings)")}
    assert {"owner_id", "title", "start_at", "end_at", "status", "attendee_email"} <= cols