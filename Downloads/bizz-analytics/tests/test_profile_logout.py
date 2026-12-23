"""Run with:  pytest -v
Covers the acceptance criteria of US-03 (Profile Management) and US-30 (Logout)."""
import io
import re

import pytest

from app import create_app

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
DEMO = {"email": "demo@bizzanalytics.com", "password": "Demo@1234"}


@pytest.fixture()
def app(tmp_path):
    return create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "test.db"),
        "UPLOAD_FOLDER": str(tmp_path / "avatars"),
    })


@pytest.fixture()
def client(app):
    return app.test_client()


def csrf_of(client, path="/profile"):
    html = client.get(path).get_data(as_text=True)
    return re.search(r'name="csrf-token" content="([^"]+)"', html).group(1)


def login(client):
    return client.post("/login", data=DEMO)


def put_profile(client, **overrides):
    body = {"name": "Sanjay Sharma", "email": DEMO["email"], "company": "Acme", "phone": "",
            "industry": "Retail", "location": "Pokhara", "bio": ""}
    body.update(overrides)
    return client.put("/api/profile", json=body, headers={"X-CSRF-Token": csrf_of(client)})


# ------------------------------------------------------------------ access
def test_profile_requires_login(client):
    r = client.get("/profile")
    assert r.status_code == 302 and "/login" in r.headers["Location"]
    assert client.get("/api/profile").status_code == 401


# ------------------------------------------------------------------- US-03
def test_fields_are_prefilled(client):
    login(client)
    html = client.get("/profile").get_data(as_text=True)
    assert 'value="Sanjay Sharma"' in html and 'value="demo@bizzanalytics.com"' in html
    assert "Himalayan Trading Pvt. Ltd." in html


def test_changes_saved_and_reflected_immediately(client):
    login(client)
    r = put_profile(client, name="Sanjay K. Sharma", company="New Co")
    assert r.status_code == 200
    assert r.get_json()["message"] == "Profile updated successfully."
    html = client.get("/profile").get_data(as_text=True)
    assert 'value="Sanjay K. Sharma"' in html and 'value="New Co"' in html


@pytest.mark.parametrize("field,value", [
    ("name", "A"), ("email", "not-an-email"), ("phone", "abc"), ("industry", "Pirates"), ("bio", "x" * 301),
])
def test_validation_errors(client, field, value):
    login(client)
    r = put_profile(client, **{field: value})
    assert r.status_code == 422 and field in r.get_json()["errors"]


def test_email_change_requires_verification(client):
    login(client)
    r = put_profile(client, email="new@example.com")
    data = r.get_json()
    assert r.status_code == 200 and data["user"]["email"] == DEMO["email"]      # NOT changed yet
    assert data["user"]["pending_email"] == "new@example.com"
    assert "verification link" in data["message"]

    link = data["dev_verify_link"].replace("http://localhost", "")
    client.get(link)                                                              # click the link
    assert client.get("/api/profile").get_json()["user"]["email"] == "new@example.com"


def test_bad_verification_token_rejected(client):
    login(client)
    put_profile(client, email="new@example.com")
    client.get("/profile/verify-email/wrong-token")
    assert client.get("/api/profile").get_json()["user"]["email"] == DEMO["email"]


def test_cannot_take_another_users_email(client):
    client.post("/register", data={"name": "Other Person", "email": "other@example.com",
                                   "role": "buyer", "password": "Passw0rdX"})
    login(client)
    r = put_profile(client, email="other@example.com")
    assert r.status_code == 422 and "email" in r.get_json()["errors"]


def test_csrf_required_for_updates(client):
    login(client)
    r = client.put("/api/profile", json={"name": "Hacker", "email": DEMO["email"]})
    assert r.status_code == 403


def test_photo_upload_and_rejects_fake_images(client):
    login(client)
    token = {"X-CSRF-Token": csrf_of(client)}
    ok = client.post("/api/profile/photo", headers=token, content_type="multipart/form-data",
                     data={"photo": (io.BytesIO(PNG), "me.png")})
    assert ok.status_code == 200 and ok.get_json()["user"]["avatar_url"]

    fake = client.post("/api/profile/photo", headers=token, content_type="multipart/form-data",
                       data={"photo": (io.BytesIO(b"<script>alert(1)</script>"), "evil.png")})
    assert fake.status_code == 415

    gone = client.delete("/api/profile/photo", headers=token)
    assert gone.get_json()["user"]["avatar_url"] == ""


# ------------------------------------------------------------------- US-30
def test_logout_redirects_with_message_and_clears_cookie(client):
    login(client)
    token = csrf_of(client)
    r = client.post("/logout", data={"csrf_token": token})
    assert r.status_code == 303 and r.headers["Location"].endswith("/login?msg=logged_out")
    assert "bizz_session=;" in r.headers.get("Set-Cookie", "")
    page = client.get(r.headers["Location"]).get_data(as_text=True)
    assert "You have been logged out successfully." in page


def test_session_token_is_invalidated_on_server(client, app):
    login(client)
    stolen = client.get_cookie("bizz_session").value                  # attacker copies the cookie
    client.post("/logout", data={"csrf_token": csrf_of(client)})

    attacker = app.test_client()
    attacker.set_cookie("bizz_session", stolen)
    assert attacker.get("/api/profile").status_code == 401            # old token is dead
    assert attacker.get("/profile").status_code == 302


def test_must_log_in_again_after_logout(client):
    login(client)
    client.post("/logout", data={"csrf_token": csrf_of(client)})
    assert client.get("/profile").status_code == 302
    assert login(client).status_code == 302
    assert client.get("/profile").status_code == 200


def test_logout_rejects_missing_csrf(client):
    login(client)
    assert client.post("/logout").status_code == 403
    assert client.get("/api/profile").status_code == 200              # still signed in


def test_logout_is_get_protected(client):
    assert client.get("/logout").status_code == 405


def test_logout_when_already_logged_out_is_harmless(client):
    r = client.post("/logout")
    assert r.status_code == 303 and "/login" in r.headers["Location"]


def test_logout_all_devices(client, app):
    login(client)
    other = app.test_client(); other.post("/login", data=DEMO)
    client.post("/logout/all", data={"csrf_token": csrf_of(client)})
    assert other.get("/api/profile").status_code == 401


def test_private_pages_are_not_cached(client):
    login(client)
    assert "no-store" in client.get("/profile").headers["Cache-Control"]


def test_wrong_password_is_generic(client):
    r = client.post("/login", data={"email": DEMO["email"], "password": "nope"})
    assert r.status_code == 401 and "Incorrect email or password." in r.get_data(as_text=True)
