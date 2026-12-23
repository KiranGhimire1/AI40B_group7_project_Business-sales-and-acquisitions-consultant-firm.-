"""US-03 Profile Management: view, edit details, change photo, email re-verification."""
import os
import secrets
from datetime import timedelta

from flask import (Blueprint, current_app, flash, g, jsonify, redirect,
                   render_template, request, url_for)

from database.db import execute, now_iso, query_one, utcnow
from datetime import datetime
from utils.decorators import login_required
from utils.validators import (INDUSTRIES, clean_email, clean_industry, clean_name,
                              clean_phone, clean_text)

bp = Blueprint("profile", __name__)


# ------------------------------------------------------------------- helpers
def user_json(u):
    return {
        "id": u["id"],
        "name": u["name"],
        "email": u["email"],
        "role": u["role"],
        "company": u["company"] or "",
        "phone": u["phone"] or "",
        "location": u["location"] or "",
        "industry": u["industry"] or "",
        "bio": u["bio"] or "",
        "avatar_url": url_for("static", filename=f"uploads/avatars/{u['avatar']}") if u["avatar"] else "",
        "initials": "".join(p[0] for p in u["name"].split()[:2]).upper(),
        "pending_email": u["pending_email"],
    }


def fresh_user():
    return query_one("SELECT * FROM users WHERE id = ?", (g.user["id"],))


def _start_email_verification(new_email):
    token = secrets.token_urlsafe(32)
    expires = utcnow() + timedelta(hours=current_app.config["EMAIL_TOKEN_HOURS"])
    execute(
        "UPDATE users SET pending_email=?, pending_email_token=?, pending_email_expires=? WHERE id=?",
        (new_email, token, expires.isoformat(), g.user["id"]),
    )
    link = url_for("profile.verify_email", token=token, _external=True)
    # TODO(production): send `link` to `new_email` with your email service.
    print(f"\n[DEV] Email verification link for {new_email}:\n      {link}\n")
    return link if current_app.config["DEV_SHOW_VERIFY_LINK"] else None


def _remove_avatar_file(filename):
    if filename:
        try:
            os.remove(os.path.join(current_app.config["UPLOAD_FOLDER"], filename))
        except OSError:
            pass


def _image_ext(head: bytes):
    """Detect the real image type from magic bytes (don't trust the filename)."""
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    return None


# --------------------------------------------------------------------- pages
@bp.route("/profile")
@login_required
def profile_page():
    return render_template("profile.html", user=fresh_user(), industries=INDUSTRIES, active="profile")


@bp.route("/profile/verify-email/<token>")
@login_required
def verify_email(token):
    u = fresh_user()
    ok = (
        u["pending_email"] and u["pending_email_token"]
        and secrets.compare_digest(u["pending_email_token"], token)
        and datetime.fromisoformat(u["pending_email_expires"]) > utcnow()
    )
    if not ok:
        flash("This verification link is invalid or has expired. Request a new one from your profile.", "error")
    elif query_one("SELECT id FROM users WHERE email=? AND id<>?", (u["pending_email"], u["id"])):
        flash("That email address is already used by another account.", "error")
    else:
        execute(
            """UPDATE users SET email=?, email_verified=1, pending_email=NULL,
               pending_email_token=NULL, pending_email_expires=NULL, updated_at=? WHERE id=?""",
            (u["pending_email"], now_iso(), u["id"]),
        )
        flash("Email verified. Your account email has been updated.", "success")
    return redirect(url_for("profile.profile_page"))


# ----------------------------------------------------------------------- API
@bp.route("/api/profile", methods=["GET"])
@login_required
def get_profile():
    return jsonify(user=user_json(fresh_user()))


@bp.route("/api/profile", methods=["PUT"])
@login_required
def update_profile():
    data = request.get_json(silent=True) or {}
    u = fresh_user()
    errors, clean = {}, {}

    for field, fn in (
        ("name", clean_name),
        ("phone", clean_phone),
        ("industry", clean_industry),
    ):
        clean[field], err = fn(data.get(field))
        if err:
            errors[field] = err
    clean["company"], err = clean_text(data.get("company"), "Company name", 100)
    err and errors.update(company=err)
    clean["location"], err = clean_text(data.get("location"), "Location", 100)
    err and errors.update(location=err)
    clean["bio"], err = clean_text(data.get("bio"), "About", 300)
    err and errors.update(bio=err)

    new_email, err = clean_email(data.get("email", u["email"]))
    if err:
        errors["email"] = err
    email_changed = not err and new_email != u["email"].lower()
    if email_changed and query_one("SELECT id FROM users WHERE email=? AND id<>?", (new_email, u["id"])):
        errors["email"] = "That email address is already used by another account."

    if errors:
        return jsonify(error="Please fix the highlighted fields.", errors=errors), 422

    execute(
        """UPDATE users SET name=?, company=?, phone=?, location=?, industry=?, bio=?, updated_at=?
           WHERE id=?""",
        (clean["name"], clean["company"], clean["phone"], clean["location"],
         clean["industry"], clean["bio"], now_iso(), u["id"]),
    )

    message, dev_link = "Profile updated successfully.", None
    if email_changed:
        dev_link = _start_email_verification(new_email)
        message = (f"Profile updated. We sent a verification link to {new_email}. "
                   "Your login email changes once you verify it.")
    elif u["pending_email"] and new_email == u["email"].lower():
        # user typed their current email back in -> drop the pending change
        execute("UPDATE users SET pending_email=NULL, pending_email_token=NULL, "
                "pending_email_expires=NULL WHERE id=?", (u["id"],))

    return jsonify(message=message, user=user_json(fresh_user()), dev_verify_link=dev_link)


@bp.route("/api/profile/email/resend", methods=["POST"])
@login_required
def resend_verification():
    u = fresh_user()
    if not u["pending_email"]:
        return jsonify(error="There is no email change waiting for verification."), 400
    dev_link = _start_email_verification(u["pending_email"])
    return jsonify(message=f"Verification link sent again to {u['pending_email']}.", dev_verify_link=dev_link)


@bp.route("/api/profile/email/cancel", methods=["POST"])
@login_required
def cancel_email_change():
    execute("UPDATE users SET pending_email=NULL, pending_email_token=NULL, "
            "pending_email_expires=NULL WHERE id=?", (g.user["id"],))
    return jsonify(message="Email change cancelled.", user=user_json(fresh_user()))


@bp.route("/api/profile/photo", methods=["POST"])
@login_required
def upload_photo():
    file = request.files.get("photo")
    if not file or not file.filename:
        return jsonify(error="Choose an image to upload."), 400
    raw = file.read(current_app.config["MAX_AVATAR_BYTES"] + 1)
    if len(raw) > current_app.config["MAX_AVATAR_BYTES"]:
        return jsonify(error="Image is too large. Maximum size is 2 MB."), 413
    ext = _image_ext(raw[:12])
    if ext is None:
        return jsonify(error="Unsupported file. Upload a PNG, JPG or WEBP image."), 415

    u = fresh_user()
    filename = f"{u['id']}_{secrets.token_hex(8)}.{ext}"
    os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
    with open(os.path.join(current_app.config["UPLOAD_FOLDER"], filename), "wb") as f:
        f.write(raw)
    _remove_avatar_file(u["avatar"])
    execute("UPDATE users SET avatar=?, updated_at=? WHERE id=?", (filename, now_iso(), u["id"]))
    return jsonify(message="Profile photo updated.", user=user_json(fresh_user()))


@bp.route("/api/profile/photo", methods=["DELETE"])
@login_required
def delete_photo():
    u = fresh_user()
    _remove_avatar_file(u["avatar"])
    execute("UPDATE users SET avatar='', updated_at=? WHERE id=?", (now_iso(), u["id"]))
    return jsonify(message="Profile photo removed.", user=user_json(fresh_user()))
