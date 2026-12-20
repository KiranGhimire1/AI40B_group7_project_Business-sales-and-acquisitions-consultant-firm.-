"""Tests for US-11: My Deals."""

import pytest

from app import create_app
from app.database.db import execute, now_iso
from app.models.deal import Deal


@pytest.fixture()
def app(tmp_path):
    return create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "deals_test.db"),
        "UPLOAD_FOLDER": str(tmp_path / "avatars"),
    })


def add_user(app, role, email):
    """Create a user in the isolated test database."""

    timestamp = now_iso()

    with app.app_context():
        cursor = execute(
            """
            INSERT INTO users (
                name, email, password_hash, role,
                created_at, updated_at
            )
            VALUES (?, ?, 'test-password', ?, ?, ?)
            """,
            (f"Test {role.title()}", email, role, timestamp, timestamp),
        )

        return cursor.lastrowid


@pytest.fixture()
def users(app):
    return {
        "buyer": add_user(app, "buyer", "buyer@test.com"),
        "seller": add_user(app, "seller", "seller@test.com"),
        "other_seller": add_user(app, "seller", "other-seller@test.com"),
        "consultant": add_user(app, "consultant", "consultant@test.com"),
        "outsider": add_user(app, "buyer", "outsider@test.com"),
    }


def create_deal(app, users, consultant=False):
    """Create a genuine test deal request."""

    data = {
        "seller_id": users["seller"],
        "business_name": "Test Trading Company",
        "proposed_value": 5000000,
        "currency": "NPR",
    }

    if consultant:
        data["consultant_id"] = users["consultant"]

    with app.app_context():
        return Deal.create(users["buyer"], data)


def prepare_agreement(app, users):
    """Create a deal and advance it to Agreement."""

    deal = create_deal(app, users)

    with app.app_context():
        Deal.respond(deal["id"], users["seller"], True)
        Deal.update_progress(deal["id"], users["buyer"], "Due Diligence")
        return Deal.update_progress(
            deal["id"], users["seller"], "Agreement"
        )


def test_buyer_can_create_deal(app, users):
    deal = create_deal(app, users)

    assert deal["buyer_id"] == users["buyer"]
    assert deal["seller_id"] == users["seller"]
    assert deal["business_name"] == "Test Trading Company"
    assert deal["proposed_value"] == 5000000
    assert deal["currency"] == "NPR"
    assert deal["status"] == "Proposed"


def test_only_assigned_seller_can_accept(app, users):
    deal = create_deal(app, users)

    with app.app_context():
        with pytest.raises(ValueError):
            Deal.respond(deal["id"], users["other_seller"], True)

        accepted = Deal.respond(deal["id"], users["seller"], True)

    assert accepted["status"] == "Negotiation"


def test_seller_can_decline_request(app, users):
    deal = create_deal(app, users)

    with app.app_context():
        declined = Deal.respond(deal["id"], users["seller"], False)

    assert declined["status"] == "Declined"


def test_deal_progress_must_follow_correct_order(app, users):
    deal = create_deal(app, users)

    with app.app_context():
        Deal.respond(deal["id"], users["seller"], True)

        with pytest.raises(ValueError):
            Deal.update_progress(
                deal["id"], users["buyer"], "Agreement"
            )

        due_diligence = Deal.update_progress(
            deal["id"], users["buyer"], "Due Diligence"
        )

        agreement = Deal.update_progress(
            deal["id"], users["seller"], "Agreement"
        )

        assert due_diligence["status"] == "Due Diligence"
        assert agreement["status"] == "Agreement"


def test_deal_progress_cannot_move_backwards(app, users):
    deal = prepare_agreement(app, users)

    with app.app_context():
        with pytest.raises(ValueError):
            Deal.update_progress(
                deal["id"], users["buyer"], "Negotiation"
            )


def test_only_one_confirmation_does_not_complete_deal(app, users):
    deal = prepare_agreement(app, users)

    with app.app_context():
        updated = Deal.confirm_completion(
            deal["id"], users["buyer"]
        )

    assert updated["buyer_confirmed"] == 1
    assert updated["seller_confirmed"] == 0
    assert updated["status"] == "Agreement"
    assert updated["completed_at"] is None


def test_both_parties_must_confirm_completion(app, users):
    deal = prepare_agreement(app, users)

    with app.app_context():
        Deal.confirm_completion(deal["id"], users["buyer"])

        completed = Deal.confirm_completion(
            deal["id"], users["seller"]
        )

    assert completed["buyer_confirmed"] == 1
    assert completed["seller_confirmed"] == 1
    assert completed["status"] == "Completed"
    assert completed["completed_at"] is not None


def test_unrelated_user_cannot_confirm_completion(app, users):
    deal = prepare_agreement(app, users)

    with app.app_context():
        with pytest.raises(ValueError):
            Deal.confirm_completion(
                deal["id"], users["outsider"]
            )


def test_completed_deal_cannot_be_cancelled(app, users):
    deal = prepare_agreement(app, users)

    with app.app_context():
        Deal.confirm_completion(deal["id"], users["buyer"])
        Deal.confirm_completion(deal["id"], users["seller"])

        with pytest.raises(ValueError):
            Deal.cancel(deal["id"], users["buyer"])


def test_participant_can_cancel_unfinished_deal(app, users):
    deal = create_deal(app, users)

    with app.app_context():
        cancelled = Deal.cancel(deal["id"], users["buyer"])

    assert cancelled["status"] == "Cancelled"


def test_unrelated_user_cannot_cancel_deal(app, users):
    deal = create_deal(app, users)

    with app.app_context():
        with pytest.raises(ValueError):
            Deal.cancel(deal["id"], users["outsider"])


def test_consultant_deal_requires_both_confirmations(app, users):
    deal = create_deal(app, users, consultant=True)

    with app.app_context():
        assert not Deal.has_completed_consultant_deal(
            users["buyer"], users["consultant"]
        )

        Deal.respond(deal["id"], users["seller"], True)
        Deal.update_progress(deal["id"], users["buyer"], "Due Diligence")
        Deal.update_progress(deal["id"], users["seller"], "Agreement")
        Deal.confirm_completion(deal["id"], users["buyer"])

        assert not Deal.has_completed_consultant_deal(
            users["buyer"], users["consultant"]
        )

        Deal.confirm_completion(deal["id"], users["seller"])

        assert Deal.has_completed_consultant_deal(
            users["buyer"], users["consultant"]
        )


def test_negative_proposed_value_is_rejected(app, users):
    with app.app_context():
        with pytest.raises(ValueError):
            Deal.create(
                users["buyer"],
                {
                    "seller_id": users["seller"],
                    "business_name": "Test Company",
                    "proposed_value": -100,
                },
            )
