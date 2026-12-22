"""
============================================================
  OOP Concept: INHERITANCE, COMPOSITION & POLYMORPHISM
                (Profile Controller)
============================================================
  - ProfileController INHERITS from BaseController.
  - It USES a User model, an AvatarStorage and Validator
    objects: Composition.
  - The validators are different classes but are all called
    with check(): Polymorphism.
  - Private methods (__show, __start_email_verification)
    are only for this class: Encapsulation.
============================================================
"""

import hmac
import secrets
from datetime import timedelta

from flask import current_app, flash, redirect, render_template, request, url_for
from werkzeug.exceptions import RequestEntityTooLarge

from app.controllers.base_controller import BaseController
from app.models.avatar_storage import AvatarError, AvatarStorage
from app.models.business import Business
from app.models.user import User
from app.models.validator import (ChoiceValidator, EmailValidator, NameValidator, PasswordValidator,
                                  PhoneValidator, TextValidator)


class ProfileController(BaseController):
    """
    Profile Management: personal and company details, profile photo,
    email change with verification, notification preferences and password.
    """

    EMAIL_TOKEN_HOURS = 24
    # There is no mail server in development: the verification link is printed in the terminal and shown on
    # the page. In production set this to False and send the link by email instead.
    DEV_SHOW_VERIFY_LINK = True

    # Banner shown after the verification link is opened (the URL carries only a code, never free text)
    NOTICES = {
        "email_verified": ("success", "Email verified. Your account email has been updated."),
        "link_invalid": ("error", "This verification link is invalid or has expired. Request a new one below."),
        "email_taken": ("error", "That email address is already used by another account."),
    }

    def __init__(self):
        super().__init__()
        self.user_model = User()
        self.avatars = AvatarStorage()

    # — The page ———————————————————————————————————————

    def profile(self):
        """GET /profile"""
        denied = self.login_required()
        if denied:
            return denied
        return self.__show(notice=self.NOTICES.get(request.args.get("notice")))

    # — Personal and company details ————————————————————

    def update_details(self):
        """POST /profile/update"""
        denied = self.login_required() or self.csrf_check("profile.profile")
        if denied:
            return denied
        user = self.__load_user()
        name, email, company, phone, industry, location, bio = self.get_form_data(
            "name", "email", "company", "phone", "industry", "location", "bio")
        email = email.lower() or user.email
        form = {"name": name, "email": email, "company": company, "phone": phone,
                "industry": industry, "location": location, "bio": bio}

        # Every rule is a different class, but they are all called the same way: check()
        rules = {
            "name": NameValidator(), "email": EmailValidator(), "phone": PhoneValidator(),
            "industry": ChoiceValidator("an industry", Business.INDUSTRIES),
            "company": TextValidator("Company name", 100), "location": TextValidator("Location", 100),
            "bio": TextValidator("About", 300),
        }
        errors = {field: rule.check(form[field]) for field, rule in rules.items() if rule.check(form[field])}

        email_changed = "email" not in errors and email != user.email.lower()
        if email_changed and user.email_taken_by_someone_else(email):
            errors["email"] = "That email address is already used by another account."
        if errors:
            flash("Please fix the highlighted fields.", "error")
            return self.__show(errors=errors, form=form, status=422)

        user.name, user.company, user.phone = name, company, phone
        user.industry, user.location, user.bio = industry, location, bio
        user.save_profile()

        if email_changed:
            self.__start_email_verification(user, email)
            flash("Profile updated. We sent a verification link to " + email +
                  ". Your login email changes once you verify it.", "success")
        elif user.pending_email and email == user.email.lower():
            user.cancel_email_change()                    # typed the current email back in
            flash("Profile updated successfully.", "success")
        else:
            flash("Profile updated successfully.", "success")
        return redirect(url_for("profile.profile"))

    # — Email verification ——————————————————————————————

    def verify_email(self, token):
        """GET /profile/verify-email/<token> : the link that confirms a new email address."""
        denied = self.login_required()
        if denied:
            return denied
        user = self.__load_user()
        valid = bool(
            user.pending_email and user.pending_email_token
            and hmac.compare_digest(user.pending_email_token.encode(), token.encode())
            and user.pending_email_expires > user.now()
        )
        if not valid:
            code = "link_invalid"
        elif user.email_taken_by_someone_else(user.pending_email):
            code = "email_taken"
        else:
            user.confirm_email_change()
            code = "email_verified"
        return redirect(url_for("profile.profile", notice=code))

    def resend_verification(self):
        """POST /profile/email/resend"""
        denied = self.login_required() or self.csrf_check("profile.profile")
        if denied:
            return denied
        user = self.__load_user()
        if not user.pending_email:
            return self.flash_and_redirect("There is no email change waiting for verification.", "info", "profile.profile")
        self.__start_email_verification(user, user.pending_email)
        return self.flash_and_redirect("Verification link sent again to " + user.pending_email + ".", "success",
                                       "profile.profile")

    def cancel_email_change(self):
        """POST /profile/email/cancel"""
        denied = self.login_required() or self.csrf_check("profile.profile")
        if denied:
            return denied
        user = self.__load_user()
        user.cancel_email_change()
        return self.flash_and_redirect("Email change cancelled.", "info", "profile.profile")

    # — Profile photo ——————————————————————————————————

    def upload_photo(self):
        """POST /profile/photo"""
        denied = self.login_required() or self.csrf_check("profile.profile")
        if denied:
            return denied
        request.max_content_length = 3 * 1024 * 1024               # hard limit for this request only
        try:
            upload = request.files.get("photo")
            user = self.__load_user()
            filename = self.avatars.save(upload, user.id)
        except RequestEntityTooLarge:
            return self.flash_and_redirect("Image is too large. Maximum size is 2 MB.", "error", "profile.profile")
        except AvatarError as error:
            return self.flash_and_redirect(error.message, "error", "profile.profile")
        self.avatars.remove(user.avatar)
        user.set_avatar(filename)
        return self.flash_and_redirect("Profile photo updated.", "success", "profile.profile")

    def remove_photo(self):
        """POST /profile/photo/remove"""
        denied = self.login_required() or self.csrf_check("profile.profile")
        if denied:
            return denied
        user = self.__load_user()
        self.avatars.remove(user.avatar)
        user.set_avatar("")
        return self.flash_and_redirect("Profile photo removed.", "info", "profile.profile")

    # — Preferences and account settings ——————————————————

    def update_preferences(self):
        """POST /profile/preferences : notification switches."""
        denied = self.login_required() or self.csrf_check("profile.profile")
        if denied:
            return denied
        user = self.__load_user()
        user.notify_offers = request.form.get("notify_offers") == "on"
        user.notify_deals = request.form.get("notify_deals") == "on"
        user.notify_marketing = request.form.get("notify_marketing") == "on"
        user.save_notifications()
        return self.flash_and_redirect("Preferences saved.", "success", "profile.profile")

    def change_password(self):
        """POST /profile/password"""
        denied = self.login_required() or self.csrf_check("profile.profile")
        if denied:
            return denied
        user = self.__load_user()
        current = request.form.get("current_password", "")
        new = request.form.get("new_password", "")
        confirm = request.form.get("confirm_password", "")

        errors = {}
        if not user.check_password(current):
            errors["current_password"] = "Your current password is not correct."
        error = PasswordValidator().check(new)
        if error:
            errors["new_password"] = error
        elif new == current:
            errors["new_password"] = "Choose a password that is different from the current one."
        if new != confirm:
            errors["confirm_password"] = "Passwords do not match."
        if errors:
            flash("Password not changed. Please fix the highlighted fields.", "error")
            return self.__show(password_errors=errors, status=422)

        user.update_password(new)
        self.restart_session(user.id, user.role)       # other devices are logged out, this one stays
        flash("Password changed. Every other device was logged out.", "success")
        return redirect(url_for("profile.profile"))

    # — Private helpers (only used inside this class) ——————

    def __load_user(self):
        user = User()
        user.load_by_id(self.get_current_user_id())
        return user

    def __start_email_verification(self, user, new_email):
        token = secrets.token_urlsafe(32)
        user.start_email_change(new_email, token, user.now() + timedelta(hours=self.EMAIL_TOKEN_HOURS))
        link = url_for("profile.verify_email", token=token, _external=True)
        # TODO (production): email `link` to `new_email` with an email service.
        current_app.logger.info("[DEV] Email verification link for %s: %s", new_email, link)
        print(f"\n[DEV] Email verification link for {new_email}:\n      {link}\n")

    def __show(self, errors=None, form=None, password_errors=None, notice=None, status=200):
        user = self.__load_user()
        verify_link = None
        if self.DEV_SHOW_VERIFY_LINK and user.pending_email_token:
            verify_link = url_for("profile.verify_email", token=user.pending_email_token, _external=True)
        form = form or {"name": user.name, "email": user.email, "company": user.company, "phone": user.phone,
                        "industry": user.industry, "location": user.location, "bio": user.bio}
        return render_template("profile.html", user=user, form=form, errors=errors or {},
                               password_errors=password_errors or {}, industries=Business.INDUSTRIES,
                               notice=notice, verify_link=verify_link), status
