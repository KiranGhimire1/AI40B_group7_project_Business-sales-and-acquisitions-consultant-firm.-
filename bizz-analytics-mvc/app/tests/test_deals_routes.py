
"""HTTP API tests for US-11: My Deals."""

import re
import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.database.db import execute, now_iso
from app.models.deal import Deal

PASSWORD = "Passw0rdX"


@pytest.fixture()
def app(tmp_path):
    return create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "deals_routes_test.db"),
        "UPLOAD_FOLDER": str(tmp_path / "avatars"),
    })


@pytest.fixture()
def client(app):
    return app.test_client()


def add_user(app, name, email, role):
    timestamp = now_iso()

    with app.app_context():
        cursor = execute(
            """
            INSERT INTO users (
                name, email, password_hash, role, email_verified,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, 1, ?, ?)
            """,
            (
                name, email,
                generate_password_hash(PASSWORD),
                role, timestamp, timestamp,
            ),
        )
        return cursor.lastrowid


def setup_users(app):
    buyer = add_user(app, "Test Buyer", "buyer@test.com", "buyer")
    seller = add_user(app, "Test Seller", "seller@test.com", "seller")
    other = add_user(app, "Other Seller", "other@test.com", "seller")
    return buyer, seller, other


def login(client, email):
    response = client.post(
        "/login",
        data={"email": email, "password": PASSWORD},
    )
    assert response.status_code == 302
    return response


def csrf_token(client):
    html = client.get("/profile").get_data(as_text=True)
    match = re.search(
        r'name="csrf-token" content="([^"]+)"',
        html,
    )
    assert match, "CSRF token was not found"
    return match.group(1)


def create_deal(app, buyer_id, seller_id):
    with app.app_context():
        return Deal.create(
            buyer_id,
            {
                "seller_id": seller_id,
                "business_name": "Test Business",
                "proposed_value": 500000,
            },
        )


def test_deals_api_requires_login(client):
    response = client.get("/api/deals")
    assert response.status_code == 401


def test_buyer_can_create_deal_request(client, app):
    _, seller_id, _ = setup_users(app)
    login(client, "buyer@test.com")

    response = client.post(
        "/api/deals",
        json={
            "seller_id": seller_id,
            "business_name": "Test Business",
            "proposed_value": 500000,
        },
        headers={"X-CSRF-Token": csrf_token(client)},
    )

    assert response.status_code == 201
    assert response.get_json()["deal"]["status"] == "Proposed"


def test_seller_cannot_create_deal(client, app):
    setup_users(app)
    login(client, "seller@test.com")

    response = client.post(
        "/api/deals",
        json={
            "seller_id": 1,
            "business_name": "Test Business",
            "proposed_value": 500000,
        },
        headers={"X-CSRF-Token": csrf_token(client)},
    )

    assert response.status_code == 403


def test_create_deal_requires_csrf(client, app):
    _, seller_id, _ = setup_users(app)
    login(client, "buyer@test.com")

    response = client.post(
        "/api/deals",
        json={
            "seller_id": seller_id,
            "business_name": "Test Business",
            "proposed_value": 500000,
        },
    )

    assert response.status_code == 403


def test_assigned_seller_can_accept_deal(client, app):
    buyer_id, seller_id, _ = setup_users(app)
    deal = create_deal(app, buyer_id, seller_id)
    login(client, "seller@test.com")

    response = client.patch(
        f"/api/deals/{deal['id']}/response",
        json={"accept": True},
        headers={"X-CSRF-Token": csrf_token(client)},
    )

    assert response.status_code == 200
    assert response.get_json()["deal"]["status"] == "Negotiation"


def test_wrong_seller_cannot_accept_deal(client, app):
    buyer_id, seller_id, _ = setup_users(app)
    deal = create_deal(app, buyer_id, seller_id)
    login(client, "other@test.com")

    response = client.patch(
        f"/api/deals/{deal['id']}/response",
        json={"accept": True},
        headers={"X-CSRF-Token": csrf_token(client)},
    )

    assert response.status_code == 400


def test_buyer_can_retrieve_own_deals(client, app):
    buyer_id, seller_id, _ = setup_users(app)
    create_deal(app, buyer_id, seller_id)
    login(client, "buyer@test.com")

    response = client.get("/api/deals")

    assert response.status_code == 200
    deals = response.get_json()["deals"]
    assert len(deals) == 1
    assert deals[0]["business_name"] == "Test Business"
