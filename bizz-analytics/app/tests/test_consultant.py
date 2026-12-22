
"""Tests for US-17: Consultant Profiles."""

import pytest

from app import create_app
from app.database.db import execute, now_iso


DEMO = {
    "email": "demo@bizzanalytics.com",
    "password": "Demo@1234",
}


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


def login(client):
    return client.post("/login", data=DEMO)


def add_consultants(app):
    """Insert sample consultant accounts into the temporary test database."""

    ts = now_iso()

    consultants = [
        (
            "Aarav Thapa",
            "aarav@example.com",
            "Finance Advisory Ltd.",
            "Kathmandu",
            "Finance",
            "Business Valuation",
            8,
            "Available",
            "Experienced business valuation consultant.",
        ),
        (
            "Nisha Sharma",
            "nisha@example.com",
            "Tech Consulting Nepal",
            "Pokhara",
            "Technology",
            "Digital Transformation",
            5,
            "Busy",
            "Technology and digital transformation specialist.",
        ),
    ]

    with app.app_context():
        for consultant in consultants:
            execute(
                """
                INSERT INTO users (
                    name, email, password_hash, role, email_verified,
                    company, location, industry, specialization,
                    experience_years, availability, bio,
                    created_at, updated_at
                )
                VALUES (?, ?, 'test-password', 'consultant', 1,
                        ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    consultant[0],
                    consultant[1],
                    consultant[2],
                    consultant[3],
                    consultant[4],
                    consultant[5],
                    consultant[6],
                    consultant[7],
                    consultant[8],
                    ts,
                    ts,
                ),
            )


def test_consultant_directory_requires_login(client):
    response = client.get("/consultants")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_consultant_directory_loads(client, app):
    add_consultants(app)
    login(client)

    response = client.get("/consultants")

    assert response.status_code == 200
    html = response.get_data(as_text=True)

    assert "Aarav Thapa" in html
    assert "Nisha Sharma" in html


def test_consultant_search_by_name(client, app):
    add_consultants(app)
    login(client)

    response = client.get("/consultants?q=Aarav")

    assert response.status_code == 200
    html = response.get_data(as_text=True)

    assert "Aarav Thapa" in html
    assert "Nisha Sharma" not in html


def test_consultant_search_is_case_insensitive(client, app):
    add_consultants(app)
    login(client)

    response = client.get("/consultants?q=aarav")

    assert response.status_code == 200
    assert "Aarav Thapa" in response.get_data(as_text=True)


def test_specialization_filter(client, app):
    add_consultants(app)
    login(client)

    response = client.get(
        "/consultants?specialization=Business%20Valuation"
    )

    assert response.status_code == 200
    html = response.get_data(as_text=True)

    assert "Aarav Thapa" in html
    assert "Nisha Sharma" not in html


def test_industry_filter(client, app):
    add_consultants(app)
    login(client)

    response = client.get("/consultants?industry=Technology")

    assert response.status_code == 200
    html = response.get_data(as_text=True)

    assert "Nisha Sharma" in html
    assert "Aarav Thapa" not in html


def test_consultant_profile_loads(client, app):
    add_consultants(app)
    login(client)

    with app.app_context():
        consultant = execute(
            "SELECT id FROM users WHERE email = ?",
            ("aarav@example.com",),
        ).fetchone()

        consultant_id = consultant["id"]

    response = client.get(f"/consultants/{consultant_id}")

    assert response.status_code == 200
    html = response.get_data(as_text=True)

    assert "Aarav Thapa" in html
    assert "Business Valuation" in html
    assert "Finance Advisory Ltd." in html


def test_nonexistent_consultant_returns_404(client):
    login(client)

    response = client.get("/consultants/999999")

    assert response.status_code == 404


def test_seller_cannot_be_opened_as_consultant(client):
    login(client)

    # The demo account is a seller, not a consultant.
    response = client.get("/consultants/1")

    assert response.status_code == 404
