"""Admin dashboard (US-28) and listing verification (US-29).  ADMIN ONLY.

Every route below is wrapped in role_required("admin"): the check runs on the server, so a
buyer / seller / consultant who types the URL is turned away even though they never see the menu item.

  /admin                       Overview: platform stats, review queue, recent activity
  /admin/users                 View + search accounts, change role, deactivate / reactivate
  /admin/users/<id>/edit       Edit an account's details and role
  /admin/listings              View + search listings, approve / reject, deactivate, edit
  POST /admin/listings/<id>/verify   approve or reject (US-29)
  POST /admin/listings/<id>/status   deactivate (unpublish) or reactivate a listing
  POST /admin/users/<id>/status      deactivate or reactivate an account
  POST /admin/users/<id>/role        assign buyer / seller / consultant

Admin accounts themselves cannot be edited, re-roled or deactivated from this panel, so an admin
can never lock the platform out of its own administrators.

SELF-CONTAINED: "deactivated" lives in the user_status table (created by routes/listings.py) and a
request hook at the bottom of this file signs deactivated users out - no existing auth file is edited.
"""
from flask import (Blueprint, abort, current_app, flash, jsonify, make_response, redirect,
                   render_template, request, url_for)

from database.db import execute, now_iso, query_all, query_one
from routes.listings import _like, _safe_back
from services.auth_service import destroy_all_sessions, get_session
from utils.roles import role_required
from utils.validators import clean_email, clean_name, clean_phone, clean_text

bp = Blueprint("admin", __name__)

ASSIGNABLE_ROLES = ("buyer", "seller", "consultant")     # admins are never created or removed from the UI
ALL_ROLES = ASSIGNABLE_ROLES + ("admin",)
ROW_LIMIT = 200

LISTING_FILTERS = {                                      # filter key -> (label, SQL condition)
    "pending": ("Awaiting review", "l.verification_status = 'pending'"),
    "approved": ("Approved", "l.verification_status = 'approved'"),
    "rejected": ("Rejected", "l.verification_status = 'rejected'"),
    "live": ("Live (visible to buyers)", "l.status = 'published' AND l.verification_status = 'approved'"),
    "draft": ("Unpublished", "l.status = 'draft'"),
}


def _me():
    from routes.profile import fresh_user
    return fresh_user()


def _target_user(user_id):
    row = query_one("SELECT * FROM users WHERE id = ?", (user_id,))
    if row is None:
        abort(404)
    return row


def _is_admin_account(row):
    return row["role"] == "admin"


# ------------------------------------------------------------------ overview
@bp.get("/admin")
@role_required("admin")
def dashboard():
    users = query_one(
        """SELECT COUNT(*) AS total,
                  COALESCE(SUM(COALESCE(s.is_active, 1) = 1), 0) AS active,
                  COALESCE(SUM(COALESCE(s.is_active, 1) = 0), 0) AS deactivated,
                  COALESCE(SUM(u.role = 'buyer'), 0) AS buyers,
                  COALESCE(SUM(u.role = 'seller'), 0) AS sellers,
                  COALESCE(SUM(u.role = 'consultant'), 0) AS consultants,
                  COALESCE(SUM(u.role = 'admin'), 0) AS admins
           FROM users u LEFT JOIN user_status s ON s.user_id = u.id""")
    listings = query_one(
        """SELECT COUNT(*) AS total,
                  COALESCE(SUM(verification_status = 'pending'), 0)  AS pending,
                  COALESCE(SUM(verification_status = 'approved'), 0) AS approved,
                  COALESCE(SUM(verification_status = 'rejected'), 0) AS rejected,
                  COALESCE(SUM(status = 'published' AND verification_status = 'approved'), 0) AS live
           FROM listings""")
    activity_totals = {
        "deals": query_one("SELECT COUNT(*) AS n FROM watchlist_deals")["n"],
        "valuations": query_one("SELECT COUNT(*) AS n FROM business_valuations")["n"],
    }
    pending = query_all(
        """SELECT l.*, u.name AS owner_name, u.role AS owner_role
           FROM listings l JOIN users u ON u.id = l.user_id
           WHERE l.verification_status = 'pending' ORDER BY l.created_at ASC, l.id ASC LIMIT 20""")
    feed = query_all(
        """SELECT kind, actor, what, at FROM (
               SELECT 'user' AS kind, u.name AS actor, 'joined as ' || CASE WHEN u.role = 'admin' THEN 'an admin' ELSE 'a ' || u.role END AS what, u.created_at AS at
                 FROM users u
               UNION ALL
               SELECT 'listing', u.name, 'submitted listing "' || l.business_name || '"', l.created_at
                 FROM listings l JOIN users u ON u.id = l.user_id
               UNION ALL
               SELECT 'valuation', u.name, 'ran a valuation for "' || v.business_name || '"', v.created_at
                 FROM business_valuations v JOIN users u ON u.id = v.user_id
               UNION ALL
               SELECT 'watchlist', u.name, 'added "' || w.business_name || '" to their watchlist', w.created_at
                 FROM watchlist_deals w JOIN users u ON u.id = w.user_id
           ) ORDER BY at DESC LIMIT 12""")
    return render_template("admin.html", user=_me(), active="admin", title="Admin dashboard",
                           tab="overview", users=users, listings=listings,
                           totals=activity_totals, pending=pending, feed=feed)


# --------------------------------------------------------------------- users
@bp.get("/admin/users")
@role_required("admin")
def users_page():
    q = (request.args.get("q") or "").strip()
    role = request.args.get("role") or ""
    state = request.args.get("state") or ""

    sql = """SELECT u.*, COALESCE(s.is_active, 1) AS active,
                    (SELECT COUNT(*) FROM listings l WHERE l.user_id = u.id) AS listing_count
             FROM users u LEFT JOIN user_status s ON s.user_id = u.id WHERE 1 = 1"""
    args = []
    if q:
        sql += (" AND (u.name LIKE ? ESCAPE '\\' OR u.email LIKE ? ESCAPE '\\'"
                " OR u.company LIKE ? ESCAPE '\\')")
        args += [_like(q)] * 3
    if role in ALL_ROLES:
        sql += " AND u.role = ?"
        args.append(role)
    if state == "active":
        sql += " AND COALESCE(s.is_active, 1) = 1"
    elif state == "deactivated":
        sql += " AND COALESCE(s.is_active, 1) = 0"
    sql += f" ORDER BY u.created_at DESC, u.id DESC LIMIT {ROW_LIMIT + 1}"

    rows = query_all(sql, args)
    return render_template(
        "admin_users.html", user=_me(), active="admin", title="Manage users", tab="users",
        rows=rows[:ROW_LIMIT], truncated=len(rows) > ROW_LIMIT, assignable=ASSIGNABLE_ROLES,
        all_roles=ALL_ROLES, filters={"q": q, "role": role, "state": state})


@bp.post("/admin/users/<int:user_id>/status")
@role_required("admin")
def user_status(user_id):
    back = _safe_back(url_for("admin.users_page"))
    target = _target_user(user_id)
    if _is_admin_account(target):
        flash("Admin accounts cannot be deactivated from here.", "error")
        return redirect(back)
    active = 1 if request.form.get("active") == "1" else 0
    execute("INSERT OR REPLACE INTO user_status (user_id, is_active, updated_at) VALUES (?, ?, ?)",
            (user_id, active, now_iso()))
    if not active:
        destroy_all_sessions(user_id)                    # signed out everywhere, right now
        flash(f"{target['name']} was deactivated and signed out.", "success")
    else:
        flash(f"{target['name']} was reactivated.", "success")
    return redirect(back)


@bp.post("/admin/users/<int:user_id>/role")
@role_required("admin")
def user_role(user_id):
    back = _safe_back(url_for("admin.users_page"))
    target = _target_user(user_id)
    role = request.form.get("role")
    if _is_admin_account(target):
        flash("Admin accounts cannot be re-assigned from here.", "error")
    elif role not in ASSIGNABLE_ROLES:
        flash("Choose buyer, seller or consultant.", "error")
    elif role == target["role"]:
        flash(f"{target['name']} is already a {role}.", "info")
    else:
        execute("UPDATE users SET role = ?, updated_at = ? WHERE id = ?", (role, now_iso(), user_id))
        flash(f"{target['name']} is now a {role}.", "success")
    return redirect(back)


@bp.route("/admin/users/<int:user_id>/edit", methods=["GET", "POST"])
@role_required("admin")
def user_edit(user_id):
    target = _target_user(user_id)
    if _is_admin_account(target):
        flash("Admin accounts cannot be edited from here.", "error")
        return redirect(url_for("admin.users_page"))

    def page(values, errors, status=200):
        return render_template(
            "admin_user_edit.html", user=_me(), active="admin", title="Edit account",
            tab="users", target=target, v=values, errors=errors, assignable=ASSIGNABLE_ROLES), status

    if request.method == "GET":
        return page(dict(target), {})

    v = {k: (request.form.get(k) or "").strip()
         for k in ("name", "email", "role", "phone", "company", "location")}
    errors = {}
    v["name"], e = clean_name(v["name"]);    e and errors.update(name=e)
    v["email"], e = clean_email(v["email"]); e and errors.update(email=e)
    if v["role"] not in ASSIGNABLE_ROLES:
        errors["role"] = "Choose buyer, seller or consultant."
    if v["phone"]:
        v["phone"], e = clean_phone(v["phone"]); e and errors.update(phone=e)
    for key, label in (("company", "Company"), ("location", "Location")):
        if v[key]:
            v[key], e = clean_text(v[key], label, 100); e and errors.update({key: e})
    if "email" not in errors and query_one(
            "SELECT id FROM users WHERE email = ? AND id != ?", (v["email"], user_id)):
        errors["email"] = "Another account already uses this email."
    if errors:
        return page(v, errors, 400)

    execute("""UPDATE users SET name=?, email=?, role=?, phone=?, company=?, location=?, updated_at=?
               WHERE id=?""",
            (v["name"], v["email"], v["role"], v["phone"], v["company"], v["location"], now_iso(), user_id))
    flash("Account updated.", "success")
    return redirect(url_for("admin.users_page"))


# ------------------------------------------------------------------ listings
@bp.get("/admin/listings")
@role_required("admin")
def listings_page():
    q = (request.args.get("q") or "").strip()
    state = request.args.get("state") or ""

    sql = """SELECT l.*, u.name AS owner_name, COALESCE(s.is_active, 1) AS owner_active
             FROM listings l JOIN users u ON u.id = l.user_id
             LEFT JOIN user_status s ON s.user_id = u.id WHERE 1 = 1"""
    args = []
    if q:
        sql += (" AND (l.business_name LIKE ? ESCAPE '\\' OR l.industry LIKE ? ESCAPE '\\'"
                " OR l.location LIKE ? ESCAPE '\\' OR u.name LIKE ? ESCAPE '\\')")
        args += [_like(q)] * 4
    if state in LISTING_FILTERS:
        sql += " AND " + LISTING_FILTERS[state][1]
    sql += f" ORDER BY l.updated_at DESC, l.id DESC LIMIT {ROW_LIMIT + 1}"

    rows = query_all(sql, args)
    return render_template(
        "admin_listings.html", user=_me(), active="admin", title="Manage listings", tab="listings",
        rows=rows[:ROW_LIMIT], truncated=len(rows) > ROW_LIMIT,
        filter_options=[(k, v[0]) for k, v in LISTING_FILTERS.items()],
        filters={"q": q, "state": state})


@bp.post("/admin/listings/<int:listing_id>/verify")
@role_required("admin")
def verify(listing_id):
    back = _safe_back(url_for("admin.dashboard"))
    decision = request.form.get("decision")
    if decision not in ("approved", "rejected"):
        flash("Invalid decision.", "error")
        return redirect(back)
    cur = execute(
        "UPDATE listings SET verification_status=?, status=?, updated_at=? WHERE id=?",
        (decision, "published" if decision == "approved" else "draft", now_iso(), listing_id))
    if cur.rowcount == 0:
        flash("Listing not found.", "error")
    else:
        flash(f"Listing {decision}." + (" It is now visible in Listings." if decision == "approved" else ""),
              "success")
    return redirect(back)


@bp.post("/admin/listings/<int:listing_id>/status")
@role_required("admin")
def listing_status(listing_id):
    """Deactivate (unpublish) or reactivate a listing without changing its verification result."""
    back = _safe_back(url_for("admin.listings_page"))
    listing = query_one("SELECT * FROM listings WHERE id = ?", (listing_id,))
    if listing is None:
        flash("Listing not found.", "error")
        return redirect(back)
    new_status = request.form.get("status")
    if new_status not in ("published", "draft"):
        flash("Invalid status.", "error")
    elif new_status == "published" and listing["verification_status"] != "approved":
        flash("Approve the listing before reactivating it.", "info")
    else:
        execute("UPDATE listings SET status=?, updated_at=? WHERE id=?", (new_status, now_iso(), listing_id))
        flash("Listing reactivated." if new_status == "published" else "Listing deactivated.", "success")
    return redirect(back)


# ------------------------------------------------------- deactivated accounts are signed out
@bp.before_app_request
def sign_out_deactivated_accounts():
    """On every request: if the signed-in user was deactivated by an admin, end their sessions now."""
    if request.endpoint in (None, "static"):
        return None
    cookie = current_app.config["AUTH_COOKIE_NAME"]
    found = get_session(request.cookies.get(cookie))
    if not found:
        return None
    user_id = found[0]["id"]
    if query_one("SELECT 1 FROM user_status WHERE user_id = ? AND is_active = 0", (user_id,)) is None:
        return None
    destroy_all_sessions(user_id)
    if request.path.startswith("/api/"):
        resp = make_response(jsonify(error="This account has been deactivated."), 401)
    else:
        resp = make_response(render_template(
            "placeholder.html", title="Account deactivated", active="", user=None,
            message="This account has been deactivated. Please contact an administrator."), 403)
    resp.delete_cookie(cookie, path="/")
    return resp