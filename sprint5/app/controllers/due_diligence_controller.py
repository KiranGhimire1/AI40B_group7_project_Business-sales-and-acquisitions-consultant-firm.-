
"""
============================================================
  OOP Concept: INHERITANCE, COMPOSITION & ENCAPSULATION
                (Due Diligence Controller)
============================================================
  - DueDiligenceController INHERITS from BaseController.
  - It USES DueDiligenceChecklist, DueDiligenceItem and
    Business models: Composition.
  - A buyer keeps ONE checklist per business. Only its owner
    (or an admin) can see or change it.
  - Private methods (__load_checklist, __reply, etc.) belong
    to this class only: Encapsulation.
  - Every change works with and without JavaScript.
============================================================
"""

from flask import (
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

from app.controllers.base_controller import BaseController
from app.models.business import Business
from app.models.due_diligence_checklist import DueDiligenceChecklist
from app.models.due_diligence_item import DueDiligenceItem
from app.models.validator import ChoiceValidator, TextValidator


class DueDiligenceController(BaseController):
    """
    Due Diligence Checklist:
    Start a checklist for a business, follow its progress,
    complete tasks and add custom tasks.
    """

    ROLES = ("buyer", "consultant", "admin")

    def __init__(self):
        super().__init__()

        self.checklist_model = DueDiligenceChecklist()
        self.item_model = DueDiligenceItem()
        self.business_model = Business()

    # ------------------------------------------------------
    # My checklists
    # ------------------------------------------------------

    def index(self):
        """GET /due-diligence: show the logged-in user's checklists."""

        denied = self.login_required() or self.role_required(*self.ROLES)
        if denied:
            return denied

        try:
            rows = self.checklist_model.list_for_user(
                self.get_current_user_id()
            )
        except Exception:
            current_app.logger.exception(
                "Due diligence: could not load the checklists"
            )
            return render_template(
                "due_diligence.html",
                db_error=True,
                cards=[],
                stats=None,
            ), 503

        cards = []
        tasks_done = 0
        tasks_counted = 0

        for row in rows:
            done = int(row["completed"])
            na = int(row["na"])
            total = int(row["total"])

            counted = total - na
            tasks_done += done
            tasks_counted += counted

            cards.append({
                **row,
                "done": done,
                "counted": counted,
                "percent": round(done / counted * 100) if counted else 0,
            })

        stats = {
            "active": sum(
                1 for card in cards if card["status"] != "Completed"
            ),
            "completed": sum(
                1 for card in cards if card["status"] == "Completed"
            ),
            "tasks_done": tasks_done,
            "tasks_counted": tasks_counted,
        }

        return render_template(
            "due_diligence.html",
            db_error=False,
            cards=cards,
            stats=stats,
        )

    # ------------------------------------------------------
    # Start a checklist
    # ------------------------------------------------------

    def start(self, listing_id):
        """POST /due-diligence/start/<listing_id>."""

        denied = (
            self.login_required()
            or self.role_required(*self.ROLES)
            or self.csrf_check("browse.detail", listing_id=listing_id)
        )

        if denied:
            return denied

        user_id = self.get_current_user_id()

        try:
            business = self.business_model.find_visible(listing_id)

            if business is None:
                return self.flash_and_redirect(
                    "That business is not open for due diligence.",
                    "error",
                    "browse.browse",
                )

            existing = self.checklist_model.find_for_user_and_business(
                user_id,
                listing_id,
            )

            if existing:
                return self.flash_and_redirect(
                    "You already have a checklist for this business.",
                    "info",
                    "diligence.view",
                    checklist_id=existing["id"],
                )

            checklist_id = self.checklist_model.start(user_id, business)

        except Exception:
            current_app.logger.exception(
                "Due diligence: could not start a checklist"
            )

            return self.flash_and_redirect(
                "The checklist could not be created. Please try again.",
                "error",
                "browse.detail",
                listing_id=listing_id,
            )

        return self.flash_and_redirect(
            "Checklist created. Work through the tasks and mark each one as you verify it.",
            "success",
            "diligence.view",
            checklist_id=checklist_id,
        )

    # ------------------------------------------------------
    # View one checklist
    # ------------------------------------------------------

    def view(self, checklist_id):
        """GET /due-diligence/<id>."""

        denied = self.login_required() or self.role_required(*self.ROLES)

        if denied:
            return denied

        checklist = self.__load_checklist(checklist_id)

        if checklist is None:
            return self.flash_and_redirect(
                "Checklist not found.",
                "error",
                "diligence.index",
            )

        items = self.item_model.list_for_checklist(checklist_id)
        summary = self.item_model.summarize(items)

        active = request.args.get("status", "all")

        if active not in DueDiligenceItem.STATUSES:
            active = "all"

        template = self.checklist_model.template

        groups = [
            {
                "name": name,
                "description": template.category_description(name),
                "tasks": [
                    item for item in items
                    if item["category"] == name
                ],
                "numbers": summary["categories"].get(name),
            }
            for name in template.category_names()
        ]

        business = {
            "id": checklist["listing_id"],
            "name": checklist["business_name"],
            "industry": checklist["industry"],
            "location": checklist["location"],
            "ask": self.money_short(checklist["asking_price"]),
        }

        return render_template(
            "due_diligence_detail.html",
            checklist=checklist,
            business=business,
            groups=groups,
            summary=summary,
            statuses=DueDiligenceItem.STATUSES,
            active=active,
            categories=template.category_names(),
        )

    # ------------------------------------------------------
    # Delete a checklist
    # ------------------------------------------------------

    def delete_checklist(self, checklist_id):
        """POST /due-diligence/<id>/delete."""

        denied = (
            self.login_required()
            or self.role_required(*self.ROLES)
            or self.csrf_check("diligence.index")
        )

        if denied:
            return denied

        if self.__load_checklist(checklist_id) is None:
            return self.flash_and_redirect(
                "Checklist not found.",
                "error",
                "diligence.index",
            )

        self.checklist_model.delete_by_id(checklist_id)

        return self.flash_and_redirect(
            "Checklist deleted.",
            "info",
            "diligence.index",
        )

    # ------------------------------------------------------
    # Task operations
    # ------------------------------------------------------

    def update_status(self, item_id):
        """POST /due-diligence/item/<id>/status."""

        item = self.__guard_item(item_id)

        if not isinstance(item, dict):
            return item

        status = request.form.get("status", "").strip()

        if status not in DueDiligenceItem.STATUSES:
            return self.__reply(
                False,
                "Choose a valid status.",
                400,
                item["checklist_id"],
            )

        self.item_model.set_status(item_id, status)

        summary = self.checklist_model.refresh(item["checklist_id"])

        return self.__reply(
            True,
            f"Marked as {status.lower()}.",
            200,
            item["checklist_id"],
            summary=summary,
            item={
                "id": item_id,
                "status": status,
                "category": item["category"],
            },
        )

    def add_item(self, checklist_id):
        """POST /due-diligence/<id>/items/add."""

        denied = (
            self.login_required()
            or self.role_required(*self.ROLES)
            or self.__csrf(checklist_id)
        )

        if denied:
            return denied

        if self.__load_checklist(checklist_id) is None:
            return self.__reply(
                False,
                "Checklist not found.",
                404,
                None,
            )

        category, title, description = self.get_form_data(
            "category",
            "title",
            "description",
        )

        errors = self.__validate_task(
            title,
            description,
            category,
        )

        if errors:
            return self.__reply(
                False,
                next(iter(errors.values())),
                422,
                checklist_id,
                errors=errors,
            )

        item = self.item_model.add_custom(
            checklist_id,
            category,
            title,
            description,
        )

        summary = self.checklist_model.refresh(checklist_id)

        html = render_template(
            "_dd_item.html",
            item=item,
            statuses=DueDiligenceItem.STATUSES,
        )

        return self.__reply(
            True,
            "Task added.",
            201,
            checklist_id,
            summary=summary,
            html=html,
            item={
                "id": item["id"],
                "category": category,
            },
        )

    def edit_item(self, item_id):
        """POST /due-diligence/item/<id>/edit."""

        item = self.__guard_item(item_id)

        if not isinstance(item, dict):
            return item

        if not item["is_custom"]:
            return self.__reply(
                False,
                "The standard tasks cannot be edited. Mark them Not Applicable instead.",
                403,
                item["checklist_id"],
            )

        title, description = self.get_form_data(
            "title",
            "description",
        )

        errors = self.__validate_task(title, description)

        if errors:
            return self.__reply(
                False,
                next(iter(errors.values())),
                422,
                item["checklist_id"],
                errors=errors,
            )

        self.item_model.update_text(
            item_id,
            title,
            description,
        )

        return self.__reply(
            True,
            "Task updated.",
            200,
            item["checklist_id"],
            item={
                "id": item_id,
                "title": title,
                "description": description,
            },
        )

    def delete_item(self, item_id):
        """POST /due-diligence/item/<id>/delete."""

        item = self.__guard_item(item_id)

        if not isinstance(item, dict):
            return item

        if not item["is_custom"]:
            return self.__reply(
                False,
                "The standard tasks cannot be deleted. Mark them Not Applicable instead.",
                403,
                item["checklist_id"],
            )

        self.item_model.delete_by_id(item_id)

        summary = self.checklist_model.refresh(item["checklist_id"])

        return self.__reply(
            True,
            "Task deleted.",
            200,
            item["checklist_id"],
            summary=summary,
            item={
                "id": item_id,
                "category": item["category"],
            },
        )

    # ------------------------------------------------------
    # Private helper methods
    # ------------------------------------------------------

    def __load_checklist(self, checklist_id):
        """
        Return the checklist only if the logged-in user owns it
        or is an administrator.
        """

        checklist = self.checklist_model.find_with_business(
            checklist_id
        )

        if checklist is None:
            return None

        if (
            checklist["user_id"] != self.get_current_user_id()
            and self.get_current_role() != "admin"
        ):
            return None

        return checklist

    def __guard_item(self, item_id):
        """
        Validate authentication, role, task ownership and CSRF.
        Return the task dictionary or an appropriate response.
        """

        denied = self.login_required() or self.role_required(*self.ROLES)

        if denied:
            return denied

        item = self.item_model.find_with_owner(item_id)

        if item is None or (
            item["owner_id"] != self.get_current_user_id()
            and self.get_current_role() != "admin"
        ):
            return self.__reply(
                False,
                "Task not found.",
                404,
                None,
            )

        return self.__csrf(item["checklist_id"]) or item

    def __csrf(self, checklist_id):
        """Check the CSRF token for a request."""

        if self.csrf_is_valid():
            return None

        return self.__reply(
            False,
            "Security check failed. Refresh the page and try again.",
            403,
            checklist_id,
        )

    def __validate_task(self, title, description, category=None):
        """
        Validate custom tasks using the shared validator classes.
        """

        title = title if isinstance(title, str) else ""
        description = (
            description if isinstance(description, str) else ""
        )

        errors = {}

        title_validator = TextValidator("Task title", 200)
        description_validator = TextValidator("Description", 500)

        title_error = title_validator.check(title)
        description_error = description_validator.check(description)

        if title_error:
            errors["title"] = title_error
        elif len(title.strip()) < 3:
            errors["title"] = (
                "Task title must be at least 3 characters."
            )

        if description_error:
            errors["description"] = description_error

        if category is not None:
            category_validator = ChoiceValidator(
                "a category",
                self.checklist_model.template.category_names(),
                required=True,
            )

            category_error = category_validator.check(category)

            if category_error:
                errors["category"] = category_error

        return errors

    @staticmethod
    def __wants_json():
        """Determine whether the request expects a JSON response."""

        return (
            request.headers.get("X-Requested-With") == "fetch"
        )

    def __reply(self, ok, message, status, checklist_id, **extra):
        """
        Return JSON for fetch requests, or flash and redirect
        for normal HTML form submissions.
        """

        if self.__wants_json():
            if ok:
                payload = {
                    "ok": True,
                    "message": message,
                    **extra,
                }
            else:
                payload = {
                    "ok": False,
                    "error": message,
                    **extra,
                }

            return jsonify(payload), status

        flash(
            message,
            "success" if ok else "error",
        )

        if checklist_id is None:
            return redirect(url_for("diligence.index"))

        return redirect(
            url_for(
                "diligence.view",
                checklist_id=checklist_id,
            )
        )
