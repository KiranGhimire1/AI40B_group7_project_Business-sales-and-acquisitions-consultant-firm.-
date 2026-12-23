"""US-16 Calendar. Run:  python -m pytest tests/test_calendar.py"""
from datetime import datetime, timedelta, timezone

import pytest

from app import create_app


from database.db import query_all
from services import meeting_service as ms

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
    



# ---------------------------------------------------------------- date helpers
def test_parse_dt_accepts_javascript_dates():
    dt = ms.parse_dt("2030-01-05T09:30:00.000Z")
    assert (dt.year, dt.hour, dt.minute) == (2030, 9, 30) and dt.utcoffset() == timedelta(0)


def test_parse_dt_converts_offsets_and_assumes_utc():
    assert ms.fmt_dt(ms.parse_dt("2030-01-05T10:00:00+01:00")) == "2030-01-05T09:00:00Z"
    assert ms.fmt_dt(ms.parse_dt("2030-01-05T10:00:00")) == "2030-01-05T10:00:00Z"


@pytest.mark.parametrize("bad", ["", None, "tomorrow", "2030-13-45T00:00:00Z", 42])
def test_parse_dt_rejects_bad_values(bad):
    with pytest.raises(ms.MeetingError):
        ms.parse_dt(bad)
        
        


# ---------------------------------------------------------------- list
def test_list_requires_login(app):
    resp = app.test_client().get("/api/meetings")
    assert resp.status_code == 401


def test_list_starts_empty_and_rejects_bad_range(app):
    c = client_for(app, "cal@example.com")
    assert c.get("/api/meetings").get_json() == {"meetings": []}
    assert c.get("/api/meetings?start=nonsense").status_code == 400
    
    


# ---------------------------------------------------------------- create
def test_create_then_list(app):
    c = client_for(app, "cal@example.com")
    resp = call(c, "post", "/api/meetings", payload(title="Valuation review"))
    assert resp.status_code == 201
    made = resp.get_json()["meeting"]
    assert made["title"] == "Valuation review" and made["status"] == "scheduled"
    listed = c.get("/api/meetings").get_json()["meetings"]
    assert [m["id"] for m in listed] == [made["id"]]


def test_create_needs_title_and_sensible_times(app):
    c = client_for(app, "cal@example.com")
    assert call(c, "post", "/api/meetings", payload(title="  ")).status_code == 400
    start, end = future()
    assert call(c, "post", "/api/meetings", payload(start_at=end, end_at=start)).status_code == 400
    assert call(c, "post", "/api/meetings", payload(start_at="soon")).status_code == 400


def test_list_filters_by_date_range(app):
    c = client_for(app, "cal@example.com")
    call(c, "post", "/api/meetings", payload(title="Soon"))
    start, end = future(hours=24 * 30)
    call(c, "post", "/api/meetings", payload(title="Later", start_at=start, end_at=end))
    window_start, window_end = future(hours=24 * 29, length=48)
    found = c.get(f"/api/meetings?start={window_start}&end={window_end}").get_json()["meetings"]
    assert [m["title"] for m in found] == ["Later"]
    
    


# ---------------------------------------------------------------- reschedule
def test_reschedule_changes_time_and_status(app):
    c = client_for(app, "cal@example.com")
    mid = call(c, "post", "/api/meetings", payload()).get_json()["meeting"]["id"]
    start, end = future(hours=96)
    resp = call(c, "patch", f"/api/meetings/{mid}", {"start_at": start, "end_at": end})
    assert resp.status_code == 200
    meeting = resp.get_json()["meeting"]
    assert meeting["status"] == "rescheduled" and meeting["start_at"] == start


def test_reschedule_rejects_bad_times(app):
    c = client_for(app, "cal@example.com")
    mid = call(c, "post", "/api/meetings", payload()).get_json()["meeting"]["id"]
    start, end = future()
    assert call(c, "patch", f"/api/meetings/{mid}", {"start_at": end, "end_at": start}).status_code == 400


def test_nobody_else_can_reschedule(app):
    owner = client_for(app, "owner@example.com")
    other = client_for(app, "other@example.com")
    mid = call(owner, "post", "/api/meetings", payload()).get_json()["meeting"]["id"]
    start, end = future(hours=96)
    assert call(other, "patch", f"/api/meetings/{mid}", {"start_at": start, "end_at": end}).status_code == 404
    
    


# ---------------------------------------------------------------- cancel
def test_cancel_marks_meeting_cancelled(app):
    c = client_for(app, "cal@example.com")
    mid = call(c, "post", "/api/meetings", payload()).get_json()["meeting"]["id"]
    resp = call(c, "post", f"/api/meetings/{mid}/cancel")
    assert resp.status_code == 200 and resp.get_json()["meeting"]["status"] == "cancelled"
    # kept on the calendar so the history is not lost
    assert c.get("/api/meetings").get_json()["meetings"][0]["status"] == "cancelled"


def test_cancelled_meeting_cannot_be_rescheduled(app):
    c = client_for(app, "cal@example.com")
    mid = call(c, "post", "/api/meetings", payload()).get_json()["meeting"]["id"]
    call(c, "post", f"/api/meetings/{mid}/cancel")
    start, end = future(hours=96)
    assert call(c, "patch", f"/api/meetings/{mid}", {"start_at": start, "end_at": end}).status_code == 409


def test_nobody_else_can_cancel(app):
    owner = client_for(app, "owner@example.com")
    other = client_for(app, "other@example.com")
    mid = call(owner, "post", "/api/meetings", payload()).get_json()["meeting"]["id"]
    assert call(other, "post", f"/api/meetings/{mid}/cancel").status_code == 404
    
    


# ---------------------------------------------------------------- validation
def test_cannot_schedule_in_the_past(app):
    c = client_for(app, "cal@example.com")
    resp = call(c, "post", "/api/meetings", payload(start_at="2020-01-01T09:00:00Z", end_at="2020-01-01T10:00:00Z"))
    assert resp.status_code == 400 and "past" in resp.get_json()["error"]


def test_cannot_reschedule_into_the_past(app):
    c = client_for(app, "cal@example.com")
    mid = call(c, "post", "/api/meetings", payload()).get_json()["meeting"]["id"]
    resp = call(c, "patch", f"/api/meetings/{mid}",
                {"start_at": "2020-01-01T09:00:00Z", "end_at": "2020-01-01T10:00:00Z"})
    assert resp.status_code == 400


@pytest.mark.parametrize("changes", [
    {"title": "x" * 121},
    {"description": "x" * 1001},
    {"attendee_email": "not-an-email"},
])
def test_field_limits(app, changes):
    c = client_for(app, "cal@example.com")
    assert call(c, "post", "/api/meetings", payload(**changes)).status_code == 400


def test_meeting_cannot_be_longer_than_a_day(app):
    c = client_for(app, "cal@example.com")
    start, end = future(length=30)
    assert call(c, "post", "/api/meetings", payload(start_at=start, end_at=end)).status_code == 400


def test_attendee_email_is_lowercased(app):
    c = client_for(app, "cal@example.com")
    made = call(c, "post", "/api/meetings", payload(attendee_email=" Guest@Example.COM ")).get_json()["meeting"]
    assert made["attendee_email"] == "guest@example.com"
    
    


# ---------------------------------------------------------------- who can see what
def test_users_only_see_their_own_meetings(app):
    owner = client_for(app, "owner@example.com")
    stranger = client_for(app, "stranger@example.com")
    call(owner, "post", "/api/meetings", payload())
    assert stranger.get("/api/meetings").get_json()["meetings"] == []


def test_invited_user_sees_meeting_but_cannot_edit(app):
    owner = client_for(app, "owner@example.com")
    guest = client_for(app, "guest@example.com")
    mid = call(owner, "post", "/api/meetings", payload(attendee_email="Guest@example.com")).get_json()["meeting"]["id"]
    seen = guest.get("/api/meetings").get_json()["meetings"]
    assert [m["id"] for m in seen] == [mid] and seen[0]["can_edit"] is False
    assert owner.get("/api/meetings").get_json()["meetings"][0]["can_edit"] is True
    assert call(guest, "post", f"/api/meetings/{mid}/cancel").status_code == 404