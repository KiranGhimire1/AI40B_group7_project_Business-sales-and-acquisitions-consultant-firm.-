"""
============================================================
  OOP Concept: INHERITANCE & COMPOSITION (Due Diligence Checklist)
============================================================
  - DueDiligenceChecklist INHERITS from BaseModel. One row = the
    checklist ONE buyer keeps for ONE business.
  - It USES a DueDiligenceItem and a ChecklistTemplate object
    (Composition) to fill a new checklist with tasks.
  - A buyer can have only one checklist per business.
============================================================
"""

from app.models.base_model import BaseModel
from app.models.checklist_template import ChecklistTemplate
from app.models.due_diligence_item import DueDiligenceItem


class DueDiligenceChecklist(BaseModel):
    """The checklist of one buyer for one business."""

    def __init__(self):
        """The models and the template this class uses (Composition)."""
        self.items = DueDiligenceItem()
        self.template = ChecklistTemplate()

    @property
    def table(self):
        return "due_diligence_checklists"

    # ---------------------------------------------------------- create
    def start(self, user_id, business):
        """Create a checklist for a business and fill it from the template. Returns its id."""
        title = "Due diligence: " + business["name"]
        self._execute(
            f"INSERT INTO {self.table} (user_id, listing_id, title, created_at) VALUES (%s, %s, %s, %s)",
            (user_id, business["id"], title, self.now()),
        )
        checklist = self.find_for_user_and_business(user_id, business["id"])
        self.items.create_many(checklist["id"], self.template.build(business["industry"]))
        return checklist["id"]

    # ---------------------------------------------------------- read
    def find_for_user_and_business(self, user_id, listing_id):
        return self._fetch_one(f"SELECT * FROM {self.table} WHERE user_id = %s AND listing_id = %s", (user_id, listing_id))

    def find_with_business(self, checklist_id):
        """A checklist with the details of its business, or None."""
        return self._fetch_one(
            "SELECT c.id, c.user_id, c.listing_id, c.title, c.status, c.created_at, c.updated_at, "
            "b.business_name, b.industry, b.location, b.asking_price "
            f"FROM {self.table} c JOIN business_listing b ON b.id = c.listing_id WHERE c.id = %s", (checklist_id,))

    def list_for_user(self, user_id):
        """The checklists of one buyer, most recently changed first, each with its task numbers."""
        return self._fetch_all(
            "SELECT c.id, c.title, c.status, c.created_at, COALESCE(c.updated_at, c.created_at) AS changed_at, "
            "b.id AS listing_id, b.business_name, b.industry, b.location, "
            "COUNT(i.id) AS total, COALESCE(SUM(i.status = 'Completed'), 0) AS completed, "
            "COALESCE(SUM(i.status = 'In Progress'), 0) AS in_progress, COALESCE(SUM(i.status = 'Not Applicable'), 0) AS na "
            f"FROM {self.table} c JOIN business_listing b ON b.id = c.listing_id "
            "LEFT JOIN due_diligence_items i ON i.checklist_id = c.id "
            "WHERE c.user_id = %s GROUP BY c.id, b.id ORDER BY changed_at DESC, c.id DESC", (user_id,))

    # ---------------------------------------------------------- change
    def refresh(self, checklist_id):
        """Call after a task changed: remember the time and set the status (Completed when every counted task is done)."""
        summary = self.items.summarize(self.items.list_for_checklist(checklist_id))
        finished = summary["counted"] > 0 and summary["completed"] == summary["counted"]
        self._execute(f"UPDATE {self.table} SET status = %s, updated_at = %s WHERE id = %s",
                      ("Completed" if finished else "In Progress", self.now(), checklist_id))
        return summary
