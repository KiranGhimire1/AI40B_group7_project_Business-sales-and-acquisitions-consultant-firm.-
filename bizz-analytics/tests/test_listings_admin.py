"""Run with:  pytest -v
Covers listings, the verified marketplace (Browse), admin dashboard (US-28),
listing verification (US-29) and the Browse -> Watchlist (US-08) hand-off."""
import re

import pytest

from app import create_app

SELLER = {"email": "demo@bizzanalytics.com", "password": "Demo@1234"}
ADMIN = {"email": "admin@bizzanalytics.com", "password": "Admin@1234"}
GOOD = {"business_name": "Pokhara Lakeside Gear", "industry": "Retail", "location": "Pokhara, Nepal",
        "asking_price": "5000000", "annual_revenue": "8000000", "annual_profit": "900000",
        "assets": "1200000", "description": "Trekking gear shop with a loyal customer base."}


@pytest.fixture()
def app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": str(tmp_path / "t.db"),
                       "UPLOAD_FOLDER": str(tmp_path / "avatars")})


@pytest.fixture()
def client(app):
    return app.test_client()


def make_client(app, creds):
    c = app.test_client()
    assert c.post("/login", data=creds).status_code == 302
    return c


def register(app, role, email="x@example.com"):
    c = app.test_client()
    r = c.post("/register", data={"name": "Test User", "email": email, "role": role, "password": "Passw0rd1"})
    assert r.status_code == 302
    creds = {"email": email, "password": "Passw0rd1"}
    return make_client(app, creds)


def token(c):
    return re.search(r'name="csrf-token" content="([^"]+)"', c.get("/profile").get_data(as_text=True)).group(1)


def post(c, url, data=None):
    return c.post(url, data={"csrf_token": token(c), **(data or {})})


def listing_id(app, name):
    with app.app_context():
        from database.db import query_one
        return query_one("SELECT id FROM listings WHERE business_name = ?", (name,))["id"]


# ------------------------------------------------------------------ access
def test_listing_pages_require_login(client):
    for url in ("/listings", "/listings/mine", "/listings/new", "/listings/1", "/admin"):
        r = client.get(url)
        assert r.status_code == 302 and "/login" in r.headers["Location"], url


def test_old_placeholder_url_redirects_to_real_page(app):
    c = make_client(app, SELLER)
    r = c.get("/page/listings")
    assert r.status_code == 302 and r.headers["Location"].endswith("/listings")


def test_admin_pages_are_admin_only(app):
    for c in (make_client(app, SELLER), register(app, "buyer", "b@example.com")):
        r = c.get("/admin")
        assert r.status_code == 302 and "/page/dashboard" in r.headers["Location"]
        assert post(c, "/admin/listings/3/verify", {"decision": "approved"}).status_code == 302
    # ...and the pending sample listing really did not change
    with app.app_context():
        from database.db import query_one
        assert query_one("SELECT verification_status v FROM listings WHERE id=3")["v"] == "pending"


def test_buyer_cannot_create_listings(app):
    c = register(app, "buyer", "b@example.com")
    assert c.get("/listings/new").status_code == 302
    assert post(c, "/listings/new", GOOD).status_code == 302
    assert c.get("/listings/mine").status_code == 302


def test_sidebar_is_role_aware(app):
    seller = make_client(app, SELLER).get("/listings").get_data(as_text=True)
    admin = make_client(app, ADMIN).get("/listings").get_data(as_text=True)
    buyer = register(app, "buyer", "b@example.com").get("/listings").get_data(as_text=True)
    assert "My Listings" in seller and 'href="/admin"' not in seller
    assert "My Listings" in admin and 'href="/admin"' in admin
    assert "My Listings" not in buyer and 'href="/admin"' not in buyer


# --------------------------------------------------------------- marketplace
def test_browse_shows_only_verified_published(app):
    html = make_client(app, SELLER).get("/listings").get_data(as_text=True)
    assert "Himalayan Coffee House" in html and "Everest Digital Studio" in html
    assert "Green Valley Agro" not in html          # sample listing still pending
    assert "NPR 8,500,000" in html


def test_browse_filters_and_wildcards_are_literal(app):
    c = make_client(app, SELLER)
    assert "Everest Digital Studio" not in c.get("/listings?q=coffee").get_data(as_text=True)
    assert "Himalayan Coffee House" not in c.get("/listings?industry=Technology").get_data(as_text=True)
    assert "Everest Digital Studio" in c.get("/listings?location=lalitpur").get_data(as_text=True)
    # a lone % must not match everything
    assert "0 verified businesses found" in c.get("/listings?q=%25").get_data(as_text=True)


def test_unpublished_listing_is_hidden_from_other_users(app):
    lid = listing_id(app, "Green Valley Agro")
    assert register(app, "buyer", "b@example.com").get(f"/listings/{lid}").status_code == 404
    assert make_client(app, SELLER).get(f"/listings/{lid}").status_code == 200     # owner
    assert make_client(app, ADMIN).get(f"/listings/{lid}").status_code == 200      # admin


def test_detail_of_public_listing_shows_figures(app):
    html = make_client(app, SELLER).get(f"/listings/{listing_id(app, 'Himalayan Coffee House')}").get_data(as_text=True)
    assert "NPR 12,000,000" in html and "21.7%" in html          # revenue and margin


# ------------------------------------------------------------------ seller flow
def test_create_listing_goes_to_verification_queue(app):
    c = make_client(app, SELLER)
    r = post(c, "/listings/new", GOOD)
    assert r.status_code == 302 and r.headers["Location"].endswith("/listings/mine")
    assert "Pokhara Lakeside Gear" in c.get("/listings/mine").get_data(as_text=True)
    assert "Pokhara Lakeside Gear" not in c.get("/listings").get_data(as_text=True)   # not public yet
    assert "Pokhara Lakeside Gear" in make_client(app, ADMIN).get("/admin").get_data(as_text=True)


@pytest.mark.parametrize("field,value,message", [
    ("business_name", "", "Business name is required"),
    ("industry", "Spaceships", "Choose an industry"),
    ("asking_price", "0", "greater than zero"),
    ("asking_price", "abc", "must be a number"),
    ("annual_revenue", "-5", "cannot be negative"),
    ("assets", "-1", "cannot be negative"),
    ("annual_profit", "nan", "out of range"),
    ("description", "", "Add a short business summary"),
])
def test_invalid_listing_is_rejected_and_form_is_refilled(app, field, value, message):
    c = make_client(app, SELLER)
    r = post(c, "/listings/new", {**GOOD, field: value})
    assert r.status_code == 400
    html = r.get_data(as_text=True)
    assert message in html
    with app.app_context():
        from database.db import query_one
        assert query_one("SELECT COUNT(*) n FROM listings")["n"] == 3        # nothing saved
    if field != "business_name":
        assert 'value="Pokhara Lakeside Gear"' in html                       # typed values kept


def test_loss_making_business_can_be_listed(app):
    c = make_client(app, SELLER)
    assert post(c, "/listings/new", {**GOOD, "annual_profit": "-250000"}).status_code == 302


def test_forms_without_csrf_token_are_refused(app):
    c = make_client(app, SELLER)
    r = c.post("/listings/new", data=GOOD)
    assert r.status_code == 302 and "/login" in r.headers["Location"]
    assert "Pokhara Lakeside Gear" not in c.get("/listings/mine").get_data(as_text=True)


def test_editing_requires_reverification_and_unpublishes(app):
    c = make_client(app, SELLER)
    lid = listing_id(app, "Himalayan Coffee House")
    assert post(c, f"/listings/{lid}/edit", {**GOOD, "business_name": "Himalayan Coffee House"}).status_code == 302
    assert "Himalayan Coffee House" not in c.get("/listings").get_data(as_text=True)
    with app.app_context():
        from database.db import query_one
        row = query_one("SELECT status, verification_status FROM listings WHERE id=?", (lid,))
        assert (row["status"], row["verification_status"]) == ("pending", "pending")


def test_sellers_cannot_touch_each_others_listings(app):
    other = register(app, "seller", "s2@example.com")
    lid = listing_id(app, "Himalayan Coffee House")
    assert "own listings" in other.post(f"/listings/{lid}/edit",
        data={"csrf_token": token(other), **GOOD}, follow_redirects=True).get_data(as_text=True)
    post(other, f"/listings/{lid}/status", {"status": "draft"})
    with app.app_context():
        from database.db import query_one
        row = query_one("SELECT business_name, status FROM listings WHERE id=?", (lid,))
        assert (row["business_name"], row["status"]) == ("Himalayan Coffee House", "published")


def test_publish_needs_approval_but_unpublish_does_not(app):
    c = make_client(app, SELLER)
    pending = listing_id(app, "Green Valley Agro")
    post(c, f"/listings/{pending}/status", {"status": "published"})
    live = listing_id(app, "Himalayan Coffee House")
    post(c, f"/listings/{live}/status", {"status": "draft"})
    with app.app_context():
        from database.db import query_one
        assert query_one("SELECT status s FROM listings WHERE id=?", (pending,))["s"] == "pending"
        assert query_one("SELECT status s FROM listings WHERE id=?", (live,))["s"] == "draft"
    assert "Himalayan Coffee House" not in c.get("/listings").get_data(as_text=True)
    post(c, f"/listings/{live}/status", {"status": "published"})       # still approved -> can re-publish
    assert "Himalayan Coffee House" in c.get("/listings").get_data(as_text=True)


# ------------------------------------------------------------- admin workflow
def test_admin_dashboard_counts_and_queue(app):
    html = make_client(app, ADMIN).get("/admin").get_data(as_text=True)
    assert "Verification queue" in html and "Green Valley Agro" in html
    assert re.search(r"Total listings</span><strong>3<", html)
    assert re.search(r"Awaiting review</span><strong>1<", html)
    assert re.search(r"Approved</span><strong>2<", html)


def test_admin_approve_publishes_listing(app):
    admin = make_client(app, ADMIN)
    lid = listing_id(app, "Green Valley Agro")
    assert post(admin, f"/admin/listings/{lid}/verify", {"decision": "approved"}).status_code == 302
    assert "Green Valley Agro" in register(app, "buyer", "b@example.com").get("/listings").get_data(as_text=True)


def test_admin_reject_keeps_listing_hidden_and_seller_can_resubmit(app):
    admin, seller = make_client(app, ADMIN), make_client(app, SELLER)
    lid = listing_id(app, "Green Valley Agro")
    post(admin, f"/admin/listings/{lid}/verify", {"decision": "rejected"})
    assert "Green Valley Agro" not in seller.get("/listings").get_data(as_text=True)
    assert "rejected" in seller.get("/listings/mine").get_data(as_text=True)
    assert "No listings are waiting" in admin.get("/admin").get_data(as_text=True)
    post(seller, f"/listings/{lid}/edit", {**GOOD, "business_name": "Green Valley Agro"})   # fix + resubmit
    assert "Green Valley Agro" in admin.get("/admin").get_data(as_text=True)


def test_invalid_or_unknown_verification_changes_nothing(app):
    admin = make_client(app, ADMIN)
    lid = listing_id(app, "Green Valley Agro")
    post(admin, f"/admin/listings/{lid}/verify", {"decision": "maybe"})
    assert "not found" in admin.post("/admin/listings/9999/verify",
        data={"csrf_token": token(admin), "decision": "approved"}, follow_redirects=True).get_data(as_text=True)
    with app.app_context():
        from database.db import query_one
        assert query_one("SELECT verification_status v FROM listings WHERE id=?", (lid,))["v"] == "pending"


# ------------------------------------------------------- Browse -> Watchlist
def test_buyer_can_add_listing_to_existing_watchlist(app):
    buyer = register(app, "buyer", "b@example.com")
    lid = listing_id(app, "Himalayan Coffee House")
    assert "+ Watchlist" in buyer.get("/listings").get_data(as_text=True)
    post(buyer, f"/listings/{lid}/watch")
    deals = buyer.get("/api/watchlist").get_json()["deals"]
    assert len(deals) == 1
    assert (deals[0]["business_name"], deals[0]["stage"], deals[0]["estimated_value"]) == \
           ("Himalayan Coffee House", "Interested", 8500000)
    assert "On watchlist" in buyer.get("/listings").get_data(as_text=True)
    post(buyer, f"/listings/{lid}/watch")                                   # second click: no duplicate
    assert len(buyer.get("/api/watchlist").get_json()["deals"]) == 1


def test_watch_button_only_for_buyers_and_only_public_listings(app):
    seller, buyer = make_client(app, SELLER), register(app, "buyer", "b@example.com")
    assert "+ Watchlist" not in seller.get("/listings").get_data(as_text=True)
    post(seller, f"/listings/{listing_id(app, 'Himalayan Coffee House')}/watch")
    post(buyer, f"/listings/{listing_id(app, 'Green Valley Agro')}/watch")   # pending listing
    assert buyer.get("/api/watchlist").get_json()["deals"] == []
    with app.app_context():
        from database.db import query_one
        assert query_one("SELECT COUNT(*) n FROM watchlist_deals")["n"] == 0


def test_watch_redirect_cannot_leave_the_site(app):
    buyer = register(app, "buyer", "b@example.com")
    r = post(buyer, f"/listings/{listing_id(app, 'Himalayan Coffee House')}/watch", {"next": "//evil.example"})
    assert r.status_code == 302 and "evil.example" not in r.headers["Location"]


def test_edit_form_shows_clean_numbers(app):
    c = make_client(app, SELLER)
    html = c.get(f"/listings/{listing_id(app, 'Himalayan Coffee House')}/edit").get_data(as_text=True)
    assert 'value="8500000"' in html and "8500000.0" not in html
    assert 'value="Himalayan Coffee House"' in html
    # new form starts blank rather than with 0.0
    assert 'value="0.0"' not in c.get("/listings/new").get_data(as_text=True)
