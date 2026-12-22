"""
============================================================
  OOP Concept: INHERITANCE & ENCAPSULATION (Due Diligence Item)
============================================================
  - DueDiligenceItem INHERITS from BaseModel: one row = one task
    a buyer must verify (for example "Bank statements").
  - The status list lives here, so no other file needs to know
    which statuses exist.
  - summarize() turns a list of tasks into the numbers the pages
    show (done, left, percent). "Not Applicable" tasks are left
    out of the percentage.
============================================================
"""

from app.models.base_model import BaseModel
from app.models.database import Database


class DueDiligenceItem(BaseModel):
    """One task of a due diligence checklist."""

    STATUSES = ("Pending", "In Progress", "Completed", "Not Applicable")

    @property
    def table(self):
        return "due_diligence_items"

    # ---------------------------------------------------------- create
    def create_many(self, checklist_id, tasks):
        """Insert the tasks of a new checklist (standard tasks, so is_custom = 0)."""
        db = Database()
        try:
            for task in tasks:
                db.execute(
                    f"INSERT INTO {self.table} (checklist_id, category, title, description, position, is_custom, created_at) "
                    "VALUES (%s, %s, %s, %s, %s, 0, %s)",
                    (checklist_id, task["category"], task["title"], task["description"], task["position"], self.now()),
                )
        finally:
            db.close()

    def add_custom(self, checklist_id, category, title, description):
        """Add a task the buyer wrote. Returns the new item (dict)."""
        last = self._fetch_one(f"SELECT COALESCE(MAX(position), 0) AS last FROM {self.table} WHERE checklist_id = %s",
                               (checklist_id,))["last"]
        self._execute(
            f"INSERT INTO {self.table} (checklist_id, category, title, description, position, is_custom, created_at) "
            "VALUES (%s, %s, %s, %s, %s, 1, %s)",
            (checklist_id, category, title, description, last + 1, self.now()),
        )
        return self._fetch_one(f"SELECT * FROM {self.table} WHERE checklist_id = %s AND position = %s",
                               (checklist_id, last + 1))

    # ---------------------------------------------------------- read
    def list_for_checklist(self, checklist_id):
        """All tasks of a checklist in display order."""
        return self._fetch_all(f"SELECT * FROM {self.table} WHERE checklist_id = %s ORDER BY position", (checklist_id,))

    def find_with_owner(self, item_id):
        """A task together with the owner of its checklist (to check who may change it), or None."""
        return self._fetch_one(
            f"SELECT i.*, c.user_id AS owner_id FROM {self.table} i "
            "JOIN due_diligence_checklists c ON c.id = i.checklist_id WHERE i.id = %s", (item_id,))

    # ---------------------------------------------------------- change
    def set_status(self, item_id, status):
        """Change the status. A completed task remembers when it was completed."""
        completed_at = self.now() if status == "Completed" else None
        self._execute(f"UPDATE {self.table} SET status = %s, completed_at = %s, updated_at = %s WHERE id = %s",
                      (status, completed_at, self.now(), item_id))

    def update_text(self, item_id, title, description):
        self._execute(f"UPDATE {self.table} SET title = %s, description = %s, updated_at = %s WHERE id = %s",
                      (title, description, self.now(), item_id))

    # ---------------------------------------------------------- numbers for the pages
    @staticmethod
    def __numbers(items):
        counts = {status: 0 for status in DueDiligenceItem.STATUSES}
        for item in items:
            counts[item["status"]] += 1
        counted = len(items) - counts["Not Applicable"]          # "Not Applicable" tasks do not count
        percent = round(counts["Completed"] / counted * 100) if counted else 0
        return {"total": len(items), "completed": counts["Completed"], "in_progress": counts["In Progress"],
                "pending": counts["Pending"], "na": counts["Not Applicable"], "counted": counted, "percent": percent}

    def summarize(self, items):
        """Numbers for the whole checklist plus one set for each category."""
        summary = self.__numbers(items)
        categories = {}
        for item in items:
            categories.setdefault(item["category"], []).append(item)
        summary["categories"] = {name: self.__numbers(group) for name, group in categories.items()}
        return summary
