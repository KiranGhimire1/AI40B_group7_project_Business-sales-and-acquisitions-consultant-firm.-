
"""US-03 Profile Management: profile routes and HTTP responses."""

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

from app.controllers.profile_controller import ProfileController
from app.models.user import User
from app.services.profile_service import ProfileService
from app.utils.decorators import login_required
from app.utils.validators import INDUSTRIES


bp = Blueprint("profile", __name__)


# -------------------------------------------------------------------
# Helpers
# -------------------------------------------------------------------

def fresh_user():
    return User.get_by_id(g.user["id"])


def user_json(user):
    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
        "company": user["company"] or "",
        "phone": user["phone"] or "",
        "location": user["location"] or "",
        "industry": user["industry"] or "",
        "bio": user["bio"] or "",
        "avatar_url": (
            url_for(
                "static",
                filename=f"uploads/avatars/{user['avatar']}",
            )
            if user["avatar"]
            else ""
        ),
        "initials": "".join(
            part[0] for part in user["name"].split()[:2]
        ).upper(),
        "pending_email": user["pending_email"],
    }


def verification_link(token):
    if not token:
        return None

    return url_for(
        "profile.verify_email",
        token=token,
        _external=True,
    )


# -------------------------------------------------------------------
# Profile page
# -------------------------------------------------------------------

@bp.route("/profile")
@login_required
def profile_page():
    return render_template(
        "profile.html",
        user=fresh_user(),
        industries=INDUSTRIES,
        active="profile",
    )


# -------------------------------------------------------------------
# Email verification
# -------------------------------------------------------------------

@bp.route("/profile/verify-email/<token>")
@login_required
def verify_email(token):
    success, message = ProfileController.verify_email(
        g.user["id"],
        token,
    )

    flash(
        message,
        "success" if success else "error",
    )

    return redirect(url_for("profile.profile_page"))


# -------------------------------------------------------------------
# Profile API
# -------------------------------------------------------------------

@bp.route("/api/profile", methods=["GET"])
@login_required
def get_profile():
    return jsonify(user=user_json(fresh_user()))


@bp.route("/api/profile", methods=["PUT"])
@login_required
def update_profile():
    data = request.get_json(silent=True) or {}
    user = fresh_user()

    result = ProfileController.update_profile(
        g.user["id"],
        data,
        user,
    )

    if not result["success"]:
        return jsonify(
            error="Please fix the highlighted fields.",
            errors=result["errors"],
        ), 422

    return jsonify(
        message=result["message"],
        user=user_json(fresh_user()),
        dev_verify_link=verification_link(
            result["dev_verify_link"]
        ),
    )


# -------------------------------------------------------------------
# Email change controls
# -------------------------------------------------------------------

@bp.route("/api/profile/email/resend", methods=["POST"])
@login_required
def resend_verification():
    token = ProfileController.resend_verification(
        g.user["id"]
    )

    if token is None:
        user = fresh_user()

        if not user or not user["pending_email"]:
            return jsonify(
                error="There is no email change waiting for verification."
            ), 400

    return jsonify(
        message=f"Verification link sent again to {fresh_user()['pending_email']}.",
        dev_verify_link=verification_link(token),
    )


@bp.route("/api/profile/email/cancel", methods=["POST"])
@login_required
def cancel_email_change():
    User.cancel_pending_email(g.user["id"])

    return jsonify(
        message="Email change cancelled.",
        user=user_json(fresh_user()),
    )


# -------------------------------------------------------------------
# Profile photo
# -------------------------------------------------------------------

@bp.route("/api/profile/photo", methods=["POST"])
@login_required
def upload_photo():
    file = request.files.get("photo")

    if not file or not file.filename:
        return jsonify(
            error="Choose an image to upload."
        ), 400

    user = fresh_user()

    success, result, status = ProfileService.upload_avatar({
        "id": user["id"],
        "avatar": user["avatar"],
        "file": file,
    })

    if not success:
        return jsonify(error=result), status

    return jsonify(
        message="Profile photo updated.",
        user=user_json(fresh_user()),
    )


@bp.route("/api/profile/photo", methods=["DELETE"])
@login_required
def delete_photo():
    user = fresh_user()

    ProfileService.delete_avatar(user)

    return jsonify(
        message="Profile photo removed.",
        user=user_json(fresh_user()),
    )
