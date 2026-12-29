from flask import abort, flash, g, redirect, request, url_for

from app.controllers.base_controller import BaseController
from app.models import Consultant, ConsultantReview, Notification, User
from app.models.utils.validators import Validator


class ConsultantController(BaseController):
    """Consultants: the directory, their pages and the reviews."""

    # ---------- for everybody ----------
    def index(self):
        skill = request.args.get("skill", "")
        return self._render("consultants/index.html", consultants=Consultant.directory(skill), skill=skill,
                            skills=Consultant.SKILLS)

    @staticmethod
    def _load(consultant_id):
        consultant = Consultant.find_public(consultant_id)
        if consultant is None:
            abort(404)
        return consultant

    def _page(self, consultant, form, errors, status=200):
        me = g.user.id if g.user else None
        return self._render("consultants/show.html", consultant=consultant, reviews=ConsultantReview.of_consultant(consultant.id),
                            own=me and ConsultantReview.by_author(consultant.id, me), form=form, errors=errors,
                            can_write=bool(me and ConsultantReview.can_write(consultant.id, me))), status

    def show(self, consultant_id):
        consultant = self._load(consultant_id)
        own = g.user and ConsultantReview.by_author(consultant.id, g.user.id)
        return self._page(consultant, {"stars": own.stars, "body": own.body} if own else {}, {})

    # ---------- a consultant's own profile ----------
    def _own_page(self, form, errors, status=200):
        return self._render("consultants/edit.html", form=form, errors=errors, skills=Consultant.SKILLS), status

    def edit(self):
        if g.user.role != "consultant":
            abort(403)
        own = Consultant.own(g.user.id)
        if own is None:
            return self._own_page({"is_visible": "1", "skills": set()}, {})
        return self._own_page({**own.to_dict(), "skills": own.skill_keys, "rate": f"{own.rate:.0f}",
                               "is_visible": str(int(own.is_visible))}, {})

    def save(self):
        self._verify_csrf()
        if g.user.role != "consultant":
            abort(403)
        form = request.form.to_dict()
        chosen = set(request.form.getlist("skills")) & Consultant.SKILLS.keys()
        errors = Validator.consultant(form, chosen)
        if errors:
            return self._own_page({**form, "skills": chosen}, errors, 400)
        Consultant.save(g.user.id, chosen, form)
        flash("Your consultant page is saved.", "success")
        return redirect(url_for("consultant.edit"))

    # ---------- reviews ----------
    def review(self, consultant_id):
        self._verify_csrf()
        consultant = self._load(consultant_id)
        if not ConsultantReview.can_write(consultant.id, g.user.id):
            abort(403)
        errors = Validator.review(request.form)
        if errors:
            return self._page(consultant, request.form, errors, 400)
        is_new = ConsultantReview.by_author(consultant.id, g.user.id) is None
        ConsultantReview.save(consultant.id, g.user.id, int(request.form["stars"]), request.form["body"].strip())
        if is_new:
            Notification.send(consultant.id, "review", "You have a new review",
                              url_for("consultant.show", consultant_id=consultant.id), g.user.full_name)
        flash("Thank you. Your review is on the page.", "success")
        return redirect(url_for("consultant.show", consultant_id=consultant.id))

    def delete_review(self, consultant_id):
        self._verify_csrf()
        ConsultantReview.delete_own(consultant_id, g.user.id)
        flash("Your review was deleted.", "success")
        return redirect(url_for("consultant.show", consultant_id=consultant_id))

    def report(self, review_id):
        self._verify_csrf()
        review = ConsultantReview.find_visible(review_id)
        if review is None or review.author_id == g.user.id:
            abort(404)
        errors = Validator.short_text(request.form, "reason", 300, "Say what is wrong, in up to 300 characters.")
        if errors:
            flash(errors["reason"], "error")
        else:
            if review.report(g.user.id, request.form["reason"].strip()):
                for admin_id in User.admin_ids():
                    Notification.send(admin_id, "review", "A review was reported", url_for("admin.reviews"),
                                      review.consultant_name)
            flash("Thank you. We will look at this review.", "success")
        return redirect(url_for("consultant.show", consultant_id=review.consultant_id))
