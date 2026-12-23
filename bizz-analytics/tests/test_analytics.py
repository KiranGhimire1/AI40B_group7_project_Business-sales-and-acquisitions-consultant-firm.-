import pytest

from app import create_app
from app.database.db import insert
from app.models.analytics import Analytics
from app.controllers.analytics_controller import AnalyticsController


@pytest.fixture()
def app(tmp_path):
    return create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "analytics_test.db"),
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        "SEED_DEMO_USER": False,
    })


@pytest.fixture()
def analytics_data(app):
    with app.app_context():
        timestamp = "2026-01-01T00:00:00+00:00"

        def make_user(name, email, role):
            return insert(
                """
                INSERT INTO users
                    (name, email, password_hash, role, email_verified,
                     created_at, updated_at)
                VALUES (?, ?, ?, ?, 1, ?, ?)
                """,
                (name, email, "test-password-hash", role, timestamp, timestamp),
            )

        consultant1 = make_user(
            "Consultant One", "consultant1@test.com", "consultant"
        )
        consultant2 = make_user(
            "Consultant Two", "consultant2@test.com", "consultant"
        )
        admin = make_user("Admin", "admin@test.com", "admin")
        seller = make_user("Seller", "seller@test.com", "seller")
        buyer = make_user("Buyer", "buyer@test.com", "buyer")

        def make_listing(name, owner_id, assigned_consultant_id=None):
            return insert(
                """
                INSERT INTO listings
                    (user_id, consultant_id, business_name, industry,
                     location, asking_price, annual_revenue, annual_profit,
                     assets, description, status, verification_status,
                     created_at, updated_at)
                VALUES (?, ?, ?, 'Retail', 'Kathmandu', 1000000,
                        500000, 100000, 200000, 'Test listing',
                        'published', 'approved', ?, ?)
                """,
                (
                    owner_id,
                    assigned_consultant_id,
                    name,
                    timestamp,
                    timestamp,
                ),
            )

        # Listing 1 belongs to a seller but is assigned to consultant 1.
        listing1 = make_listing(
            "Consultant One Listing", seller, consultant1
        )

        # Listing 2 belongs directly to consultant 1 (fallback ownership).
        listing2 = make_listing(
            "Consultant One Owned Listing", consultant1
        )

        # Listing 3 is assigned to consultant 2.
        listing3 = make_listing(
            "Consultant Two Listing", seller, consultant2
        )

        def add_view(listing_id, viewed_at):
            insert(
                """
                INSERT INTO listing_views
                    (listing_id, viewer_id, viewed_at)
                VALUES (?, ?, ?)
                """,
                (listing_id, buyer, viewed_at),
            )

        def add_inquiry(listing_id, created_at):
            insert(
                """
                INSERT INTO listing_inquiries
                    (listing_id, buyer_id, message, status,
                     created_at, updated_at)
                VALUES (?, ?, 'I am interested.', 'New', ?, ?)
                """,
                (listing_id, buyer, created_at, created_at),
            )

        # Consultant 1 activity: two views and one inquiry in the period.
        add_view(listing1, "2026-01-10T10:00:00+00:00")
        add_view(listing1, "2026-01-11T10:00:00+00:00")
        add_inquiry(listing1, "2026-01-11T12:00:00+00:00")

        # Activity outside the selected date range.
        add_view(listing1, "2026-01-09T10:00:00+00:00")
        add_view(listing1, "2026-01-12T10:00:00+00:00")
        add_inquiry(listing1, "2026-01-12T12:00:00+00:00")

        # Consultant 2 activity: one view and one inquiry.
        add_view(listing3, "2026-01-10T14:00:00+00:00")
        add_inquiry(listing3, "2026-01-10T15:00:00+00:00")

        return {
            "consultant1": consultant1,
            "consultant2": consultant2,
            "admin": admin,
            "seller": seller,
            "buyer": buyer,
            "listing1": listing1,
            "listing2": listing2,
            "listing3": listing3,
        }


def date_filters(**overrides):
    filters = {
        "start_date": "2026-01-10",
        "end_date": "2026-01-11",
    }
    filters.update(overrides)
    return filters


def test_consultant_dashboard_counts_and_conversion_rate(
    app, analytics_data
):
    with app.app_context():
        user = {
            "id": analytics_data["consultant1"],
            "role": "consultant",
        }

        result = Analytics.get_dashboard(user, date_filters())

        assert result["summary"]["total_views"] == 2
        assert result["summary"]["total_inquiries"] == 1
        assert result["summary"]["conversion_rate"] == 50.0


def test_date_filter_includes_end_date_and_excludes_other_dates(
    app, analytics_data
):
    with app.app_context():
        user = {
            "id": analytics_data["consultant1"],
            "role": "consultant",
        }

        result = Analytics.get_dashboard(user, date_filters())

        assert result["summary"]["total_views"] == 2
        assert result["summary"]["total_inquiries"] == 1


def test_daily_trends_contain_views_and_inquiries(app, analytics_data):
    with app.app_context():
        user = {
            "id": analytics_data["consultant1"],
            "role": "consultant",
        }

        result = Analytics.get_dashboard(user, date_filters())

        assert len(result["trends"]) == 2

        assert result["trends"][0] == {
            "date": "2026-01-10",
            "views": 1,
            "inquiries": 0,
            "conversion_rate": 0,
        }

        assert result["trends"][1] == {
            "date": "2026-01-11",
            "views": 1,
            "inquiries": 1,
            "conversion_rate": 100.0,
        }


def test_consultant_only_sees_assigned_and_owned_listings(
    app, analytics_data
):
    with app.app_context():
        user = {
            "id": analytics_data["consultant1"],
            "role": "consultant",
        }

        result = Analytics.get_dashboard(user, date_filters())

        visible_ids = {row["id"] for row in result["listings"]}

        assert visible_ids == {
            analytics_data["listing1"],
            analytics_data["listing2"],
        }
        assert analytics_data["listing3"] not in visible_ids


def test_consultant_cannot_filter_another_consultant(
    app, analytics_data
):
    with app.app_context():
        user = {
            "id": analytics_data["consultant1"],
            "role": "consultant",
        }

        result, error = AnalyticsController.get_dashboard(
            user,
            date_filters(
                consultant_id=str(analytics_data["consultant2"])
            ),
        )

        assert result is None
        assert "own analytics" in error


def test_consultant_cannot_access_another_consultants_listing(
    app, analytics_data
):
    with app.app_context():
        user = {
            "id": analytics_data["consultant1"],
            "role": "consultant",
        }

        result, error = AnalyticsController.get_dashboard(
            user,
            date_filters(
                listing_id=str(analytics_data["listing3"])
            ),
        )

        assert result is None
        assert "not available" in error


def test_admin_can_view_all_consultant_activity(
    app, analytics_data
):
    with app.app_context():
        user = {
            "id": analytics_data["admin"],
            "role": "admin",
        }

        result = Analytics.get_dashboard(user, date_filters())

        assert result["summary"]["total_views"] == 3
        assert result["summary"]["total_inquiries"] == 2
        assert result["summary"]["conversion_rate"] == 66.67
        assert len(result["available_consultants"]) == 2


def test_admin_can_filter_by_consultant(app, analytics_data):
    with app.app_context():
        user = {
            "id": analytics_data["admin"],
            "role": "admin",
        }

        result = Analytics.get_dashboard(
            user,
            date_filters(
                consultant_id=str(analytics_data["consultant1"])
            ),
        )

        assert result["summary"]["total_views"] == 2
        assert result["summary"]["total_inquiries"] == 1
        assert result["summary"]["conversion_rate"] == 50.0


def test_buyer_is_denied_analytics_access(app, analytics_data):
    with app.app_context():
        user = {
            "id": analytics_data["buyer"],
            "role": "buyer",
        }

        result, error = AnalyticsController.get_dashboard(
            user, date_filters()
        )

        assert result is None
        assert "Only sellers, consultants and administrators" in error


def test_invalid_date_range_is_rejected(app, analytics_data):
    with app.app_context():
        user = {
            "id": analytics_data["consultant1"],
            "role": "consultant",
        }

        result, error = AnalyticsController.get_dashboard(
            user,
            date_filters(
                start_date="2026-01-12",
                end_date="2026-01-10",
            ),
        )

        assert result is None
        assert "cannot be after" in error


def test_invalid_listing_filter_is_rejected(app, analytics_data):
    with app.app_context():
        user = {
            "id": analytics_data["consultant1"],
            "role": "consultant",
        }

        result, error = AnalyticsController.get_dashboard(
            user, date_filters(listing_id="not-a-number")
        )

        assert result is None
        assert "Invalid listing" in error


def test_listing_breakdown_includes_zero_activity_listings(
    app, analytics_data
):
    with app.app_context():
        user = {
            "id": analytics_data["consultant1"],
            "role": "consultant",
        }

        result = Analytics.get_dashboard(user, date_filters())

        breakdown = {
            row["id"]: row for row in result["listings"]
        }

        assert breakdown[analytics_data["listing1"]]["views"] == 2
        assert breakdown[analytics_data["listing1"]]["inquiries"] == 1
        assert breakdown[analytics_data["listing2"]]["views"] == 0
        assert breakdown[analytics_data["listing2"]]["inquiries"] == 0

def register_and_login(app, role, email):
    client = app.test_client()

    registered = client.post("/register", data={
        "name": "Analytics Test User",
        "email": email,
        "role": role,
        "password": "Passw0rd1",
    })
    assert registered.status_code == 302

    logged_in = client.post("/login", data={
        "email": email,
        "password": "Passw0rd1",
    })
    assert logged_in.status_code == 302

    return client


def test_consultant_analytics_api_returns_dashboard(app):
    client = register_and_login(
        app, "consultant", "api-consultant@test.com"
    )

    response = client.get(
        "/api/analytics",
        query_string={
            "start_date": "2026-01-10",
            "end_date": "2026-01-11",
        },
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["summary"] == {
        "total_views": 0,
        "total_inquiries": 0,
        "conversion_rate": 0,
    }


def test_consultant_analytics_page_renders_correct_label(app):
    client = register_and_login(
        app, "consultant", "page-consultant@test.com"
    )

    response = client.get(
        "/analytics",
        query_string={
            "start_date": "2026-01-10",
            "end_date": "2026-01-11",
        },
    )

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Inquiry-to-view rate" in html
    assert "Inquiries per 100 recorded views" in html


def test_buyer_is_denied_analytics_api(app):
    client = register_and_login(
        app, "buyer", "api-buyer@test.com"
    )

    response = client.get("/api/analytics")

    assert response.status_code == 403
