"""US-12 Secure Documents. Run:  python -m pytest tests/test_documents.py"""
import io
import os

import pytest

from database.db import query_one
from app import create_app

SECRET = b"%PDF-1.4 top secret revenue figures"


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
    html = c.get("/documents").get_data(as_text=True)
    return html.split('name="csrf-token" content="')[1].split('"')[0]


def upload(c, data=SECRET, name="report.pdf"):
    return c.post("/documents/upload", content_type="multipart/form-data", data={
        "csrf_token": csrf(c), "category": "Financial", "file": (io.BytesIO(data), name)})


def user_id(app, email):
    with app.app_context():
        return query_one("SELECT id FROM users WHERE email = ?", (email,))["id"]


def test_encrypted_at_rest_and_downloadable(app):
    owner = client_for(app, "owner@example.com")
    upload(owner)
    folder = app.config["DOCUMENT_FOLDER"]
    stored = [f for f in os.listdir(folder) if f not in (".gitignore", "documents.key")]
    with open(os.path.join(folder, stored[0]), "rb") as f:
        assert b"top secret" not in f.read()
    assert owner.get("/documents/1/download").data == SECRET


def test_only_authorised_users_and_log(app):
    owner = client_for(app, "owner@example.com")
    other = client_for(app, "other@example.com")
    upload(owner)
    assert other.get("/documents/1/download").status_code == 404
    assert app.test_client().get("/documents/1/download").status_code == 302
    owner.post("/documents/1/share", data={"csrf_token": csrf(owner), "email": "other@example.com"})
    assert other.get("/documents/1/view").data == SECRET
    assert other.get("/documents/1/download").data == SECRET
    assert other.post("/documents/1/delete", data={"csrf_token": csrf(other)}).status_code == 404
    page = owner.get("/documents").get_data(as_text=True)
    for word in ("uploaded", "shared", "viewed", "downloaded", "denied"):
        assert "<td>" + word in page
    owner.post("/documents/1/revoke/%d" % user_id(app, "other@example.com"),
               data={"csrf_token": csrf(owner)})
    assert other.get("/documents/1/download").status_code == 404
    owner.post("/documents/1/delete", data={"csrf_token": csrf(owner)})
    assert "<td>deleted" in owner.get("/documents").get_data(as_text=True)


def test_rejects_fake_and_oversized_files(app):
    owner = client_for(app, "owner@example.com")
    upload(owner, b"MZ not a pdf", "virus.pdf")
    upload(owner, b"%PDF-" + b"0" * (11 * 1024 * 1024), "big.pdf")
    assert "No documents uploaded yet." in owner.get("/documents").get_data(as_text=True)
    upload(owner, b"%PDF-" + b"0" * (5 * 1024 * 1024), "five.pdf")
    assert "five.pdf" in owner.get("/documents").get_data(as_text=True)


def test_sidebar_link_on_team_pages(app):
    owner = client_for(app, "owner@example.com")
    assert 'href="/documents"' in owner.get("/listings").get_data(as_text=True)