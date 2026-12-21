"""
============================================================
  OOP Concept: INHERITANCE, COMPOSITION & ENCAPSULATION
                (Due Diligence Controller)
============================================================
  - DueDiligenceController INHERITS from BaseController.
  - It USES a DueDiligenceChecklist, a DueDiligenceItem and a
    Business model: Composition.
  - A buyer keeps ONE checklist per business. Only its owner
    (or an admin) can see or change it.
  - Private methods (__load_checklist, __reply ...) belong to
    this class only: Encapsulation.
  - Every change works with and without JavaScript: the page
    updates live with fetch(), or the form posts normally.
============================================================
"""

from flask import current_app, flash, jsonify, redirect, render_template, request, url_for

from app.controllers.base_controller import BaseController
from app.models.business import Business
from app.models.due_diligence_checklist import DueDiligenceChecklist
from app.models.due_diligence_item import DueDiligenceItem
from app.models.validator import ChoiceValidator, LengthValidator, TextValidator


class DueDiligenceController(BaseController):
    """
    Due Diligence Checklist (Sprint 4, part 1): start a checklist for a business,
    follow its progress, tick tasks off and add your own tasks.
    """

    ROLES = ("buyer", "consultant", "admin")      # who does due diligence (sellers do not)

    def __init__(self):
        super().__init__()
        self.checklist_model = DueDiligenceChecklist()
        self.item_model = DueDiligenceItem()
        self.business_model = Business()

    # — My checklists ——————————————————————————————————

    def index(self):
        """GET /due-diligence : all checklists of the logged-in buyer."""
        denied = self.role_required(*self.ROLES)
        if denied:
            return denied
        try:
            rows = self.checklist_model.list_for_user(self.get_current_user_id())
        except Exception:
            current_app.logger.exception("Due diligence: could not load the checklists")
            return render_template("due_diligence.html", db_error=True, cards=[], stats=None), 503
        cards, tasks_done, tasks_counted = [], 0, 0
        for row in rows:
            done, na, total = int(row["completed"]), int(row["na"]), int(row["total"])
            counted = total - na
            tasks_done += done
            tasks_counted += counted
            cards.append({**row, "done": done, "counted": counted, "percent": round(done / counted * 100) if counted else 0})
        stats = {"active": sum(1 for card in cards if card["status"] != "Completed"),
                 "completed": sum(1 for card in cards if card["status"] == "Completed"),
                 "tasks_done": tasks_done, "tasks_counted": tasks_counted}
        return render_template("due_diligence.html", db_error=False, cards=cards, stats=stats)

    # — Start a checklist ———————————————————————————————

    def start(self, listing_id):
        """POST /due-diligence/start/<listing_id> : create the checklist of a business (or open the one you have)."""
        denied = self.role_required(*self.ROLES) or self.csrf_check("browse.detail", listing_id=listing_id)
        if denied:
            return denied
        user_id = self.get_current_user_id()
        try:
            business = self.business_model.find_visible(listing_id)
            if business is None:
                return self.flash_and_redirect("That business is not open for due diligence.", "error", "browse.browse")
            existing = self.checklist_model.find_for_user_and_business(user_id, listing_id)
            if existing:
                return self.flash_and_redirect("You already have a checklist for this business.", "info",
                                               "diligence.view", checklist_id=existing["id"])
            checklist_id = self.checklist_model.start(user_id, business)
        except Exception:
            current_app.logger.exception("Due diligence: could not start a checklist")
            return self.flash_and_redirect("The checklist could not be created. Please try again.", "error",
                                           "browse.detail", listing_id=listing_id)
        return self.flash_and_redirect("Checklist created. Work through the tasks and mark each one as you verify it.",
                                       "success", "diligence.view", checklist_id=checklist_id)

    # — One checklist ————————————————————————————————————

    def view(self, checklist_id):
        """GET /due-diligence/<id> : the tasks grouped by category, with progress."""
        denied = self.role_required(*self.ROLES)
        if denied:
            return denied
        checklist = self.__load_checklist(checklist_id)
        if checklist is None:
            return self.flash_and_redirect("Checklist not found.", "error", "diligence.index")
        items = self.item_model.list_for_checklist(checklist_id)
        summary = self.item_model.summarize(items)

        active = request.args.get("status", "all")
        if active not in DueDiligenceItem.STATUSES:
            active = "all"
        template = self.checklist_model.template
        groups = [{"name": name, "description": template.category_description(name),
                   "tasks": [item for item in items if item["category"] == name],
                   "numbers": summary["categories"].get(name)} for name in template.category_names()]
        business = {"id": checklist["listing_id"], "name": checklist["business_name"], "industry": checklist["industry"],
                    "location": checklist["location"], "ask": self.money_short(checklist["asking_price"])}
        return render_template("due_diligence_detail.html", checklist=checklist, business=business, groups=groups,
                               summary=summary, statuses=DueDiligenceItem.STATUSES, active=active,
                               categories=template.category_names())

    def delete_checklist(self, checklist_id):
        """POST /due-diligence/<id>/delete"""
        denied = self.role_required(*self.ROLES) or self.csrf_check("diligence.index")
        if denied:
            return denied
        if self.__load_checklist(checklist_id) is None:
            return self.flash_and_redirect("Checklist not found.", "error", "diligence.index")
        self.checklist_model.delete_by_id(checklist_id)          # its tasks are deleted with it (ON DELETE CASCADE)
        return self.flash_and_redirect("Checklist deleted.", "info", "diligence.index")

    # — Tasks ————————————————————————————————————————

    def update_status(self, item_id):
        """POST /due-diligence/item/<id>/status : mark a task Pending, In Progress, Completed or Not Applicable."""
        item = self.__guard_item(item_id)
        if not isinstance(item, dict):
            return item
        status = request.form.get("status", "").strip()
        if status not in DueDiligenceItem.STATUSES:
            return self.__reply(False, "Choose a valid status.", 400, item["checklist_id"])
        self.item_model.set_status(item_id, status)
        summary = self.checklist_model.refresh(item["checklist_id"])
        return self.__reply(True, f"Marked as {status.lower()}.", 200, item["checklist_id"], summary=summary,
                            item={"id": item_id, "status": status, "category": item["category"]})

    def add_item(self, checklist_id):
        """POST /due-diligence/<id>/items/add : your own task in one of the categories."""
        denied = self.role_required(*self.ROLES) or self.__csrf(checklist_id)
        if denied:
            return denied
        if self.__load_checklist(checklist_id) is None:
            return self.__reply(False, "Checklist not found.", 404, None)
        category, title, description = self.get_form_data("category", "title", "description")
        errors = self.__validate_task(title, description, category)
        if errors:
            return self.__reply(False, next(iter(errors.values())), 422, checklist_id, errors=errors)
        item = self.item_model.add_custom(checklist_id, category, title, description)
        summary = self.checklist_model.refresh(checklist_id)
        html = render_template("_dd_item.html", item=item, statuses=DueDiligenceItem.STATUSES)
        return self.__reply(True, "Task added.", 201, checklist_id, summary=summary, html=html,
                            item={"id": item["id"], "category": category})

    def edit_item(self, item_id):
        """POST /due-diligence/item/<id>/edit : change the wording of a task you wrote."""
        item = self.__guard_item(item_id)
        if not isinstance(item, dict):
            return item
        if not item["is_custom"]:
            return self.__reply(False, "The standard tasks cannot be edited. Mark them Not Applicable instead.", 403,
                                item["checklist_id"])
        title, description = self.get_form_data("title", "description")
        errors = self.__validate_task(title, description)
        if errors:
            return self.__reply(False, next(iter(errors.values())), 422, item["checklist_id"], errors=errors)
        self.item_model.update_text(item_id, title, description)
        return self.__reply(True, "Task updated.", 200, item["checklist_id"],
                            item={"id": item_id, "title": title, "description": description})

    def delete_item(self, item_id):
        """POST /due-diligence/item/<id>/delete : remove a task you wrote."""
        item = self.__guard_item(item_id)
        if not isinstance(item, dict):
            return item
        if not item["is_custom"]:
            return self.__reply(False, "The standard tasks cannot be deleted. Mark them Not Applicable instead.", 403,
                                item["checklist_id"])
        self.item_model.delete_by_id(item_id)
        summary = self.checklist_model.refresh(item["checklist_id"])
        return self.__reply(True, "Task deleted.", 200, item["checklist_id"], summary=summary,
                            item={"id": item_id, "category": item["category"]})

    # — Private helpers ——————————————————————————————

    def __load_checklist(self, checklist_id):
        """The checklist if the logged-in user may use it (the owner, or an admin), otherwise None."""
        checklist = self.checklist_model.find_with_business(checklist_id)
        if checklist is None:
            return None
        if checklist["user_id"] != self.get_current_user_id() and self.get_current_role() != "admin":
            return None
        return checklist

    def __guard_item(self, item_id):
        """Checks for the task handlers. Returns the task (dict), or a response when the request must stop."""
        denied = self.role_required(*self.ROLES)
        if denied:
            return denied
        item = self.item_model.find_with_owner(item_id)
        if item is None or (item["owner_id"] != self.get_current_user_id() and self.get_current_role() != "admin"):
            return self.__reply(False, "Task not found.", 404, None)
        return self.__csrf(item["checklist_id"]) or item

    def __csrf(self, checklist_id):
        if self.csrf_is_valid():
            return None
        return self.__reply(False, "Security check failed. Refresh the page and try again.", 403, checklist_id)

    def __validate_task(self, title, description, category=None):
        """Every rule is a different class but is called the same way: check()."""
        rules = [("title", LengthValidator("Task title", 3, 200), title), ("description", TextValidator("Description", 500), description)]
        if category is not None:
            rules.append(("category", ChoiceValidator("a category", self.checklist_model.template.category_names(), required=True), category))
        return {field: error for field, rule, value in rules for error in [rule.check(value)] if error}

    @staticmethod
    def __wants_json():
        return request.headers.get("X-Requested-With") == "fetch"

    def __reply(self, ok, message, status, checklist_id, **extra):
        """JSON for the live page (fetch), or a flash message and a redirect for a normal form post."""
        if self.__wants_json():
            payload = {"ok": ok, "message": message, **extra} if ok else {"ok": False, "error": message, **extra}
            return jsonify(payload), status
        flash(message, "success" if ok else "error")
        if checklist_id is None:
            return redirect(url_for("diligence.index"))
        return redirect(url_for("diligence.view", checklist_id=checklist_id))
