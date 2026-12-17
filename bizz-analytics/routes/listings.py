"""Business listings and the verified-business marketplace.

Sellers / consultants submit listings, an admin verifies them (see routes/admin.py), and
only listings that are published AND approved are shown to other users in Browse.

URLs
  /listings                    Browse verified businesses (everyone signed in)
  /listings/<id>               Listing detail
  /listings/<id>/watch   POST  Buyer: add the business to the Watchlist (US-08)
  /listings/mine               Seller / consultant: manage own listings
  /listings/new, /<id>/edit    Create / edit a listing (edits are re-verified)
  /listings/<id>/status  POST  Publish / unpublish (publishing needs admin approval)

SELF-CONTAINED: this module creates its own tables (listings, user_status) and seeds demo data the first
time the app starts, so no existing file (schema.sql, db.py ...) has to be edited.
"""
import math

from flask import (Blueprint, abort, flash, g, redirect, render_template,
                   request, url_for)

from werkzeug.security import generate_password_hash

from database.db import execute, get_db, now_iso, query_all, query_one
from utils.decorators import login_required
from utils.roles import role_required
from utils.validators import INDUSTRIES, clean_text

bp = Blueprint("listings", __name__)

LISTING_ROLES = ("seller", "consultant", "admin")   # who may create / manage listings
CURRENCY = "NPR"
MAX_AMOUNT = 1e15

# visible to buyers = published + approved + owner account not deactivated by an admin
PUBLIC = ("l.status = 'published' AND l.verification_status = 'approved' "
          "AND NOT EXISTS (SELECT 1 FROM user_status o WHERE o.user_id = l.user_id AND o.is_active = 0)")

# ------------------------------------------------------------------ own tables + demo data
SCHEMA = """
CREATE TABLE IF NOT EXISTS listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    business_name TEXT NOT NULL,
    industry TEXT NOT NULL,
    location TEXT NOT NULL,
    asking_price REAL NOT NULL CHECK (asking_price > 0),
    annual_revenue REAL NOT NULL DEFAULT 0 CHECK (annual_revenue >= 0),
    annual_profit REAL NOT NULL DEFAULT 0,
    assets REAL NOT NULL DEFAULT 0 CHECK (assets >= 0),
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'draft', 'published')),
    verification_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (verification_status IN ('pending', 'approved', 'rejected')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_listings_user ON listings(user_id);
CREATE INDEX IF NOT EXISTS idx_listings_public ON listings(status, verification_status);

-- Admin "deactivate account" flag. No row = active. Own table, so the users table stays untouched.
CREATE TABLE IF NOT EXISTS user_status (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    is_active INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL
);
"""


def _seed_demo_admin():
    """Demo admin so the admin dashboard can be tried (registration cannot create admins)."""
    if query_one("SELECT id FROM users WHERE role = 'admin' LIMIT 1"):
        return
    ts = now_iso()
    execute(
        """INSERT INTO users (name, email, password_hash, role, email_verified,
                              company, location, created_at, updated_at)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        ("Bizz Admin", "admin@bizzanalytics.com", generate_password_hash("Admin@1234"),
         "admin", 1, "Bizzanalytics", "Kathmandu, Nepal", ts, ts))


def _seed_demo_listings():
    """Three sample listings owned by the demo seller so Browse is not empty on first run."""
    if query_one("SELECT id FROM listings LIMIT 1"):
        return
    seller = query_one("SELECT id FROM users WHERE email = ?", ("demo@bizzanalytics.com",))
    if seller is None:
        return
    ts = now_iso()
    samples = [
        ("Himalayan Coffee House", "Restaurant & Food", "Kathmandu, Nepal", 8500000, 12000000, 2600000, 4000000,
         "Established neighbourhood cafe with loyal customers and room for expansion.", "published", "approved"),
        ("Everest Digital Studio", "Technology", "Lalitpur, Nepal", 12500000, 17500000, 4200000, 2500000,
         "Creative and digital services studio serving small and medium businesses.", "published", "approved"),
        ("Green Valley Agro", "Other", "Chitwan, Nepal", 6500000, 9000000, 1800000, 3500000,
         "Small agricultural business with stable local distribution.", "pending", "pending"),
    ]
    for name, industry, loc, price, rev, profit, assets, desc, status, ver in samples:
        execute(
            """INSERT INTO listings (user_id, business_name, industry, location, asking_price,
                                     annual_revenue, annual_profit, assets, description,
                                     status, verification_status, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (seller["id"], name, industry, loc, price, rev, profit, assets, desc, status, ver, ts, ts))


@bp.record_once
def _setup(state):
    """Runs once, when this blueprint is registered at app start-up."""
    app = state.app
    with app.app_context():
        db = get_db()
        db.executescript(SCHEMA)
        db.commit()
        if app.config.get("SEED_DEMO_USER"):
            _seed_demo_admin()
            _seed_demo_listings()


@bp.app_template_filter("money")
def money(value):
    return f"{CURRENCY} {float(value or 0):,.0f}"


# ---------------------------------------------------------------- helpers
def _user():
    from routes.profile import fresh_user
    return fresh_user()


def _like(term):
    """LIKE pattern that treats %, _ typed by the user literally."""
    esc = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{esc}%"


def _safe_back(default):
    nxt = request.form.get("next") or ""
    return nxt if nxt.startswith("/") and not nxt.startswith("//") else default


def _can_manage(listing):
    return g.user["role"] == "admin" or listing["user_id"] == g.user["id"]


def _get_or_404(listing_id):
    row = query_one("SELECT l.* FROM listings l WHERE l.id = ?", (listing_id,))
    if row is None:
        abort(404)
    return row


def _tracked_names(user_id):
    return {r["n"] for r in query_all(
        "SELECT LOWER(business_name) AS n FROM watchlist_deals WHERE user_id = ?", (user_id,))}


def _number(raw, label, *, minimum=None, strictly_positive=False):
    """Parse one money field. Returns (value, error)."""
    raw = (raw or "").strip().replace(",", "")
    if raw == "":
        raw = "0"
    try:
        n = float(raw)
    except ValueError:
        return None, f"{label} must be a number."
    if not math.isfinite(n) or abs(n) > MAX_AMOUNT:
        return None, f"{label} is out of range."
    if strictly_positive and n <= 0:
        return None, f"{label} must be greater than zero."
    if minimum is not None and n < minimum:
        return None, f"{label} cannot be negative."
    return n, None


def _read_form(form):
    """Validate the listing form. Returns (raw, nums, errors).

    raw  = exactly what the user typed (used to refill the form after an error)
    nums = the parsed money fields (used for saving)
    """
    v = {k: (form.get(k) or "").strip() for k in
         ("business_name", "industry", "location", "asking_price",
          "annual_revenue", "annual_profit", "assets", "description")}
    errors = {}

    if not v["business_name"]:
        errors["business_name"] = "Business name is required."
    else:
        _, e = clean_text(v["business_name"], "Business name", 120)
        e and errors.update(business_name=e)
    if v["industry"] not in INDUSTRIES:
        errors["industry"] = "Choose an industry from the list."
    if not v["location"]:
        errors["location"] = "Location is required."
    else:
        _, e = clean_text(v["location"], "Location", 100)
        e and errors.update(location=e)
    if not v["description"]:
        errors["description"] = "Add a short business summary."
    else:
        _, e = clean_text(v["description"], "Business summary", 2000)
        e and errors.update(description=e)

    nums = {}
    for key, label, kw in (
        ("asking_price", "Asking price", {"strictly_positive": True}),
        ("annual_revenue", "Annual revenue", {"minimum": 0}),
        ("annual_profit", "Annual profit", {}),            # a loss is a valid figure
        ("assets", "Business assets", {"minimum": 0}),
    ):
        nums[key], e = _number(v[key], label, **kw)
        e and errors.update({key: e})
    return v, nums, errors


def _prefill(listing):
    """Listing row -> form values, with money shown as 8500000 / 8500000.5 instead of 8500000.0."""
    v = dict(listing)
    for key in ("asking_price", "annual_revenue", "annual_profit", "assets"):
        v[key] = f"{v[key]:.2f}".rstrip("0").rstrip(".")
    return v


def _admin_editing(listing):
    """True when an admin edits another user's listing (US-28)."""
    return bool(listing) and g.user["role"] == "admin" and listing["user_id"] != g.user["id"]


def _form_page(listing, values, errors, status=200):
    by_admin = _admin_editing(listing)
    return render_template(
        "listing_form.html", user=_user(), active="admin" if by_admin else "mylistings",
        listing=listing, v=values, errors=errors, industries=INDUSTRIES, by_admin=by_admin,
        back_url=url_for("admin.listings_page") if by_admin else url_for("listings.mine")), status


# ---------------------------------------------------------------- browse + detail
@bp.get("/listings")
@login_required
def browse():
    q = (request.args.get("q") or "").strip()
    industry = (request.args.get("industry") or "").strip()
    location = (request.args.get("location") or "").strip()

    sql, args = f"SELECT l.* FROM listings l WHERE {PUBLIC}", []
    if q:
        sql += (" AND (l.business_name LIKE ? ESCAPE '\\' OR l.description LIKE ? ESCAPE '\\'"
                " OR l.industry LIKE ? ESCAPE '\\')")
        args += [_like(q)] * 3
    if industry:
        sql += " AND l.industry = ?"
        args.append(industry)
    if location:
        sql += " AND l.location LIKE ? ESCAPE '\\'"
        args.append(_like(location))
    sql += " ORDER BY l.created_at DESC, l.id DESC"

    industries = [r["industry"] for r in query_all(
        f"SELECT DISTINCT l.industry FROM listings l WHERE {PUBLIC} ORDER BY l.industry")]
    tracked = _tracked_names(g.user["id"]) if g.user["role"] == "buyer" else set()
    return render_template(
        "listings_browse.html", user=_user(), active="marketplace", title="Listings",
        listings=query_all(sql, args), industries=industries, tracked=tracked,
        filters={"q": q, "industry": industry, "location": location})


@bp.get("/listings/<int:listing_id>")
@login_required
def detail(listing_id):
    listing = _get_or_404(listing_id)
    is_public = query_one(f"SELECT 1 FROM listings l WHERE l.id = ? AND {PUBLIC}", (listing_id,)) is not None
    if not is_public and not _can_manage(listing):
        abort(404)                       # do not reveal that someone's unpublished listing exists
    revenue = listing["annual_revenue"]
    margin = (listing["annual_profit"] / revenue * 100) if revenue > 0 else None
    tracked = (g.user["role"] == "buyer"
               and listing["business_name"].lower() in _tracked_names(g.user["id"]))
    return render_template(
        "listing_detail.html", user=_user(), active="marketplace", title=listing["business_name"],
        listing=listing, is_public=is_public, margin=margin, tracked=tracked,
        can_manage=_can_manage(listing))


@bp.post("/listings/<int:listing_id>/watch")
@login_required
def watch(listing_id):
    """Buyer saves a verified business into the existing Watchlist pipeline (watchlist_deals)."""
    back = _safe_back(url_for("listings.detail", listing_id=listing_id))
    if g.user["role"] != "buyer":
        flash("The watchlist is for buyer accounts.", "info")
        return redirect(back)
    listing = query_one(f"SELECT l.* FROM listings l WHERE l.id = ? AND {PUBLIC}", (listing_id,))
    if listing is None:
        flash("That business is no longer available.", "error")
        return redirect(url_for("listings.browse"))
    if listing["business_name"].lower() in _tracked_names(g.user["id"]):
        flash("That business is already on your watchlist.", "info")
        return redirect(back)
    ts = now_iso()
    execute(
        """INSERT INTO watchlist_deals
               (user_id, business_name, category, estimated_value, stage, notes, created_at, updated_at)
           VALUES (?,?,?,?, 'Interested', ?, ?, ?)""",
        (g.user["id"], listing["business_name"], listing["industry"], listing["asking_price"],
         f"Added from the marketplace (listing #{listing['id']}).", ts, ts))
    flash("Business added to your watchlist.", "success")
    return redirect(back)


# ---------------------------------------------------------------- seller workspace
@bp.get("/listings/mine")
@role_required(*LISTING_ROLES)
def mine():
    rows = query_all("SELECT l.* FROM listings l WHERE l.user_id = ? ORDER BY l.created_at DESC, l.id DESC",
                     (g.user["id"],))
    counts = {
        "all": len(rows),
        "published": sum(1 for r in rows if r["status"] == "published"),
        "pending": sum(1 for r in rows if r["verification_status"] == "pending"),
        "rejected": sum(1 for r in rows if r["verification_status"] == "rejected"),
    }
    return render_template("my_listings.html", user=_user(), active="mylistings",
                           title="My Listings", listings=rows, counts=counts)


@bp.route("/listings/new", methods=["GET", "POST"])
@role_required(*LISTING_ROLES)
def new():
    if request.method == "GET":
        return _form_page(None, {}, {})
    values, nums, errors = _read_form(request.form)
    if errors:
        return _form_page(None, values, errors, 400)
    ts = now_iso()
    execute(
        """INSERT INTO listings (user_id, business_name, industry, location, asking_price,
                                 annual_revenue, annual_profit, assets, description,
                                 status, verification_status, created_at, updated_at)
           VALUES (?,?,?,?,?,?,?,?,?, 'pending', 'pending', ?, ?)""",
        (g.user["id"], values["business_name"], values["industry"], values["location"],
         nums["asking_price"], nums["annual_revenue"], nums["annual_profit"],
         nums["assets"], values["description"], ts, ts))
    flash("Listing submitted. It appears in Listings once an admin verifies it.", "success")
    return redirect(url_for("listings.mine"))


@bp.route("/listings/<int:listing_id>/edit", methods=["GET", "POST"])
@role_required(*LISTING_ROLES)
def edit(listing_id):
    listing = _get_or_404(listing_id)
    if not _can_manage(listing):
        flash("You can only edit your own listings.", "error")
        return redirect(url_for("listings.mine"))
    if request.method == "GET":
        return _form_page(listing, _prefill(listing), {})
    values, nums, errors = _read_form(request.form)
    if errors:
        return _form_page(listing, values, errors, 400)
    fields = (values["business_name"], values["industry"], values["location"], nums["asking_price"],
              nums["annual_revenue"], nums["annual_profit"], nums["assets"],
              values["description"], now_iso(), listing_id)
    if _admin_editing(listing):
        # An admin is the verifier, so an admin's edit keeps the current review status.
        execute("""UPDATE listings SET business_name=?, industry=?, location=?, asking_price=?,
                          annual_revenue=?, annual_profit=?, assets=?, description=?, updated_at=?
                   WHERE id=?""", fields)
        flash("Listing updated.", "success")
        return redirect(url_for("admin.listings_page"))
    execute(
        """UPDATE listings SET business_name=?, industry=?, location=?, asking_price=?,
                  annual_revenue=?, annual_profit=?, assets=?, description=?,
                  status='pending', verification_status='pending', updated_at=?
           WHERE id=?""", fields)
    flash("Changes saved. The listing was sent for verification again.", "success")
    return redirect(url_for("listings.mine"))


@bp.post("/listings/<int:listing_id>/status")
@role_required(*LISTING_ROLES)
def change_status(listing_id):
    listing = _get_or_404(listing_id)
    back = url_for("listings.mine")
    if not _can_manage(listing):
        flash("You can only change your own listings.", "error")
        return redirect(back)
    new_status = request.form.get("status")
    if new_status not in ("published", "draft"):
        flash("Invalid status.", "error")
        return redirect(back)
    if new_status == "published" and listing["verification_status"] != "approved":
        flash("An admin must approve this listing before it can be published.", "info")
        return redirect(back)
    execute("UPDATE listings SET status=?, updated_at=? WHERE id=?", (new_status, now_iso(), listing_id))
    flash("Listing published." if new_status == "published" else "Listing unpublished.", "success")
    return redirect(back)