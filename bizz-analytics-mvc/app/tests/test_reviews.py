"""Tests for consultant reviews."""

import re

import pytest
from app.models.deal import Deal
from app import create_app
from app.database.db import execute, now_iso


DEMO = {
    "email": "demo@bizzanalytics.com",
    "password": "Demo@1234",
}

BUYER = {
    "name": "Test Buyer",
    "email": "buyer@example.com",
    "role": "buyer",
    "password": "Passw0rdX",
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


def add_consultant(app):
    
    """Insert a sample consultant into the temporary database."""

    timestamp = now_iso()

    with app.app_context():
        cursor = execute(
            """
            INSERT INTO users (
                name, email, password_hash, role, email_verified,
                company, location, industry, specialization,
                experience_years, availability, bio,
                created_at, updated_at
            )
            VALUES (
                ?, ?, 'test-password', 'consultant', 1,
                ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
            """,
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
                timestamp,
                timestamp,
            ),
        )

        return cursor.lastrowid

def add_seller(app):
    timestamp = now_iso()

    with app.app_context():
        cursor = execute(
            """
            INSERT INTO users (
                name, email, password_hash, role,
                created_at, updated_at
            )
            VALUES (?, ?, 'test-password', 'seller', ?, ?)
            """,
            ("Test Seller", "seller@example.com", timestamp, timestamp),
        )

        return cursor.lastrowid


def complete_consultant_deal(app, consultant_id):
    """Complete a real test deal with both confirmations."""

    with app.app_context():
        buyer = execute(
            "SELECT id FROM users WHERE email = ?",
            (BUYER["email"],),
        ).fetchone()

        buyer_id = buyer["id"]
        seller_id = add_seller(app)

        deal = Deal.create(
            buyer_id,
            {
                "seller_id": seller_id,
                "consultant_id": consultant_id,
                "business_name": "Test Trading Company",
                "proposed_value": 5000000,
                "currency": "NPR",
            },
        )

        Deal.respond(deal["id"], seller_id, True)
        Deal.update_progress(deal["id"], buyer_id, "Due Diligence")
        Deal.update_progress(deal["id"], seller_id, "Agreement")

        Deal.confirm_completion(deal["id"], buyer_id)
        Deal.confirm_completion(deal["id"], seller_id)

        return deal["id"]
def register_buyer(client):
    """Register and log in a buyer account."""

    client.post("/register", data=BUYER)

    return client.post(
        "/login",
        data={
            "email": BUYER["email"],
            "password": BUYER["password"],
        },
    )


def login_seller(client):
    return client.post("/login", data=DEMO)


def csrf_of(client):
    html = client.get("/profile").get_data(as_text=True)

    return re.search(
        r'name="csrf-token" content="([^"]+)"',
        html,
    ).group(1)


def submit_review(client, consultant_id, rating="5",
                  comment="Excellent consultant.", csrf=True):
    data = {
        "rating": rating,
        "comment": comment,
    }

    if csrf:
        data["csrf_token"] = csrf_of(client)

    return client.post(
        f"/consultants/{consultant_id}/reviews",
        data=data,
    )


def test_review_submission_requires_login(client, app):
    consultant_id = add_consultant(app)

    response = client.post(
        f"/consultants/{consultant_id}/reviews",
        data={
            "rating": "5",
            "comment": "Excellent service.",
        },
    )

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

def test_buyer_can_submit_review(client, app):
    consultant_id = add_consultant(app)
    register_buyer(client)

    complete_consultant_deal(app, consultant_id)

    response = submit_review(client, consultant_id)

    assert response.status_code == 302

    profile = client.get(
        f"/consultants/{consultant_id}"
    )

    html = profile.get_data(as_text=True)

    assert profile.status_code == 200
    assert "Test Buyer" in html
    assert "Excellent consultant." in html
    assert "1 review" in " ".join(html.split())
    assert "5.0" in html


def test_buyer_cannot_submit_duplicate_review(client, app):
    consultant_id = add_consultant(app)
    register_buyer(client)

    # Buyer must have completed a genuine deal first.
    complete_consultant_deal(app, consultant_id)

    # First review should succeed.
    submit_review(client, consultant_id)

    # Second review should be rejected.
    response = submit_review(client, consultant_id)

    assert response.status_code == 302

    profile = client.get(
        f"/consultants/{consultant_id}"
    )

    html = profile.get_data(as_text=True)

    assert "already reviewed" in html.lower()

    assert response.status_code == 302

    profile = client.get(
        f"/consultants/{consultant_id}"
    )

    html = profile.get_data(as_text=True)

    assert "already reviewed" in html.lower()
    assert html.count("Excellent consultant.") == 1


def test_seller_cannot_submit_review(client, app):
    consultant_id = add_consultant(app)
    login_seller(client)

    response = submit_review(client, consultant_id)

    assert response.status_code == 302

    profile = client.get(
        f"/consultants/{consultant_id}"
    )

    html = profile.get_data(as_text=True)

    assert "Only buyers can review consultants." in html
    assert "No reviews yet" in html


def test_invalid_rating_is_rejected(client, app):
    consultant_id = add_consultant(app)
    register_buyer(client)

    response = submit_review(
        client,
        consultant_id,
        rating="6",
    )

    assert response.status_code == 302

    profile = client.get(
        f"/consultants/{consultant_id}"
    )

    html = profile.get_data(as_text=True)

    assert "Rating must be between 1 and 5." in html
    assert "No reviews yet" in html


def test_empty_comment_is_rejected(client, app):
    consultant_id = add_consultant(app)
    register_buyer(client)

    response = submit_review(
        client,
        consultant_id,
        comment="   ",
    )

    assert response.status_code == 302

    profile = client.get(
        f"/consultants/{consultant_id}"
    )

    html = profile.get_data(as_text=True)

    assert "Please enter a review." in html
    assert "No reviews yet" in html


def test_review_submission_requires_csrf(client, app):
    consultant_id = add_consultant(app)
    register_buyer(client)

    response = submit_review(
        client,
        consultant_id,
        csrf=False,
    )

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_nonexistent_consultant_review_is_rejected(client):
    register_buyer(client)

    response = client.post(
        "/consultants/999999/reviews",
        data={
            "rating": "5",
            "comment": "Good service.",
            "csrf_token": csrf_of(client),
        },
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/consultants")

def test_buyer_without_completed_deal_cannot_review(client, app):
    consultant_id = add_consultant(app)
    register_buyer(client)

    response = submit_review(client, consultant_id)

    assert response.status_code == 302

    profile = client.get(
        f"/consultants/{consultant_id}"
    )

    html = profile.get_data(as_text=True)

    assert "only after completing a deal" in html.lower()
    assert "No reviews yet" in html