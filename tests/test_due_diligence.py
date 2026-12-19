"""Tests for the Due Diligence Checklist (Sprint 4, part 1).

They run against a THROW-AWAY database called `flask_crud_test_dd` that they create and drop themselves,
using the MySQL server / user / password from config.py. Your real database is never touched.

Run from the project root (virtual environment active, MySQL running):
    pip install pytest
    python -m pytest tests/test_due_diligence.py -v
"""
import pathlib
import re
import sys

import pymysql
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config  # noqa: E402

TEST_DB = "flask_crud_test_dd"
BUYER = ("demo@bizzanalytics.com", "Demo@1234")           # id 1, buyer
INVESTOR = ("investor@bizzanalytics.com", "Demo@1234")    # id 2, another buyer
SELLER = ("seller@bizzanalytics.com", "Demo@1234")        # id 3, seller
RESTAURANT, SAAS, RETAIL, PENDING = 1, 2, 3, 10           # ids of the sample businesses
STANDARD_TASKS = 32


# ------------------------------------------------------------------ fixtures
def _connect(database=None):
    return pymysql.connect(host=config.MYSQL_HOST, user=config.MYSQL_USER, password=config.MYSQL_PASSWORD,
                           database=database, autocommit=True, cursorclass=pymysql.cursors.DictCursor)


@pytest.fixture(scope="session")
def app():
    server = _connect()
    server.cursor().execute(f"DROP DATABASE IF EXISTS {TEST_DB}")
    server.cursor().execute(f"CREATE DATABASE {TEST_DB} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    original = config.MYSQL_DATABASE
    config.MYSQL_DATABASE = TEST_DB
    from app import create_app
    from app.auth import admin_required
    flask_app = create_app()

    @flask_app.route("/_admin_only")                      # a page used only to test the admin_required decorator
    @admin_required
    def admin_only():
        return "secret admin page"

    yield flask_app
    config.MYSQL_DATABASE = original
    server.cursor().execute(f"DROP DATABASE IF EXISTS {TEST_DB}")
    server.close()


@pytest.fixture()
def db(app):
    connection = _connect(TEST_DB)
    cursor = connection.cursor()
    cursor.execute("DELETE FROM user_sessions")
    cursor.execute("DELETE FROM due_diligence_checklists")
    cursor.execute("DELETE FROM users WHERE id > 3")
    cursor.execute("UPDATE business_listing SET status = 'Verified' WHERE id <= 9")
    yield connection
    connection.close()


def log_in(client, account=BUYER):
    return client.post("/login", data={"email": account[0], "password": account[1]})


@pytest.fixture()
def me(app, db):
    client = app.test_client()
    log_in(client)
    return client


def csrf(client):
    with client.session_transaction() as session:
        return session["csrf"]


def post(client, url, **data):
    """A normal form post (no JavaScript) with the CSRF token."""
    return client.post(url, data={"csrf_token": csrf(client), **data})


def ajax(client, url, token=True, **data):
    """What due_diligence.js sends: a fetch() post with the token in the header."""
    headers = {"X-Requested-With": "fetch", "Accept": "application/json"}
    if token:
        headers["X-CSRF-Token"] = csrf(client)
    return client.post(url, data=data, headers=headers)


def start(client, listing_id=RESTAURANT):
    """Start a checklist and return its id."""
    response = post(client, f"/due-diligence/start/{listing_id}")
    return int(response.headers["Location"].rsplit("/", 1)[1])


def rows(db, sql, *params):
    cursor = db.cursor()
    cursor.execute(sql, params)
    return cursor.fetchall()


def item_id(db, checklist_id, title):
    return rows(db, "SELECT id FROM due_diligence_items WHERE checklist_id = %s AND title = %s", checklist_id, title)[0]["id"]


# ------------------------------------------------------------------ the template (no database needed)
def test_template_builds_standard_and_industry_tasks():
    from app.models.checklist_template import ChecklistTemplate
    template = ChecklistTemplate()
    standard = template.build("Agriculture")                       # no extra tasks for this industry
    assert len(standard) == STANDARD_TASKS
    assert template.category_names() == ["Financial", "Tax", "Legal", "Operations", "Customers & Market", "Employees", "Assets & IP"]
    restaurant = template.build("Restaurant")
    assert len(restaurant) == STANDARD_TASKS + 3 and "Health inspection reports" in [task["title"] for task in restaurant]
    assert len(template.build("SaaS")) == STANDARD_TASKS + 3
    assert [task["position"] for task in restaurant] == list(range(1, len(restaurant) + 1))
    order = template.category_names()
    assert [order.index(task["category"]) for task in restaurant] == sorted(order.index(task["category"]) for task in restaurant)


def test_the_categories_are_abstract_and_polymorphic():
    from app.models.checklist_template import (AssetsCategory, ChecklistCategory, ChecklistTemplate, CustomersCategory, EmployeesCategory,
                                               FinancialCategory, LegalCategory, OperationsCategory, TaxCategory)
    with pytest.raises(TypeError):
        ChecklistCategory()
    for category in ChecklistTemplate().categories:                # the same call on every class
        assert isinstance(category, ChecklistCategory) and category.name and category.items()
    assert {type(c) for c in ChecklistTemplate().categories} == {FinancialCategory, TaxCategory, LegalCategory, OperationsCategory,
                                                                  CustomersCategory, EmployeesCategory, AssetsCategory}


def test_progress_numbers_ignore_not_applicable_tasks():
    from app.models.due_diligence_item import DueDiligenceItem
    items = [{"category": "A", "status": s} for s in ("Completed", "Completed", "Pending", "Not Applicable", "In Progress")]
    summary = DueDiligenceItem().summarize(items)
    assert (summary["total"], summary["counted"], summary["completed"], summary["na"], summary["percent"]) == (5, 4, 2, 1, 50)
    assert DueDiligenceItem().summarize([])["percent"] == 0


# ------------------------------------------------------------------ access
def test_tables_exist(db):
    for table in ("due_diligence_checklists", "due_diligence_items"):
        assert rows(db, f"SELECT COUNT(*) AS total FROM {table}")[0]["total"] == 0


def test_pages_need_login(app, db):
    client = app.test_client()
    for url in ("/due-diligence", "/due-diligence/1"):
        response = client.get(url)
        assert response.status_code == 302 and "/login" in response.headers["Location"], url
    for url in ("/due-diligence/start/1", "/due-diligence/item/1/status", "/due-diligence/1/items/add", "/due-diligence/1/delete"):
        assert client.post(url).status_code == 302, url


def test_sellers_cannot_use_due_diligence(app, db):
    seller = app.test_client()
    log_in(seller, SELLER)
    response = seller.get("/due-diligence")
    assert response.status_code == 302 and "dashboard" in response.headers["Location"]
    assert post(seller, f"/due-diligence/start/{RESTAURANT}").status_code == 302
    assert rows(db, "SELECT COUNT(*) AS total FROM due_diligence_checklists")[0]["total"] == 0
    assert "Start due diligence" not in seller.get(f"/businesses/{RESTAURANT}").get_data(as_text=True)


def test_the_admin_decorator_blocks_other_roles_and_keeps_the_function_name(app, me):
    from app.auth import login_required
    def sample():
        return "x"
    assert login_required(sample).__name__ == "sample"
    response = me.get("/_admin_only")
    assert response.status_code == 302 and "dashboard" in response.headers["Location"]
    assert "Admin access required" in me.get("/dashboard").get_data(as_text=True)


# ------------------------------------------------------------------ start a checklist
def test_empty_state_on_the_list_page(me):
    html = me.get("/due-diligence").get_data(as_text=True)
    assert "You have no due diligence checklists yet" in html and "Browse businesses" in html


def test_the_sidebar_and_the_business_page_lead_to_due_diligence(me):
    assert 'href="/due-diligence"' in me.get("/dashboard").get_data(as_text=True)
    html = me.get(f"/businesses/{RESTAURANT}").get_data(as_text=True)
    assert "Start due diligence" in html and f'action="/due-diligence/start/{RESTAURANT}"' in html


def test_start_creates_the_checklist_with_standard_and_industry_tasks(me, db):
    response = post(me, f"/due-diligence/start/{RESTAURANT}")
    assert response.status_code == 302
    checklist = rows(db, "SELECT * FROM due_diligence_checklists")[0]
    assert checklist["user_id"] == 1 and checklist["listing_id"] == RESTAURANT and checklist["title"] == "Due diligence: Riverside Bistro"
    tasks = rows(db, "SELECT * FROM due_diligence_items WHERE checklist_id = %s", checklist["id"])
    assert len(tasks) == STANDARD_TASKS + 3 and {t["status"] for t in tasks} == {"Pending"} and not any(t["is_custom"] for t in tasks)
    assert "Liquor licence transfer" in {t["title"] for t in tasks}
    assert "Checklist created" in me.get(response.headers["Location"]).get_data(as_text=True)
    assert "Open checklist" in me.get(f"/businesses/{RESTAURANT}").get_data(as_text=True)         # the button changed


def test_each_industry_gets_its_own_extra_tasks(me, db):
    start(me, SAAS)
    titles = {t["title"] for t in rows(db, "SELECT title FROM due_diligence_items")}
    assert "Source code ownership and repository access" in titles and "Liquor licence transfer" not in titles


def test_starting_twice_opens_the_same_checklist(me, db):
    first = start(me)
    response = post(me, f"/due-diligence/start/{RESTAURANT}")
    assert response.headers["Location"].endswith(f"/due-diligence/{first}")
    assert rows(db, "SELECT COUNT(*) AS total FROM due_diligence_checklists")[0]["total"] == 1
    assert rows(db, "SELECT COUNT(*) AS total FROM due_diligence_items")[0]["total"] == STANDARD_TASKS + 3     # no duplicate tasks


def test_start_needs_a_real_open_business_and_the_csrf_token(me, db):
    assert me.post(f"/due-diligence/start/{RESTAURANT}").status_code == 302                 # no token
    post(me, f"/due-diligence/start/{PENDING}")                                              # a business that is not verified
    post(me, "/due-diligence/start/999999")
    assert rows(db, "SELECT COUNT(*) AS total FROM due_diligence_checklists")[0]["total"] == 0
    assert "not open for due diligence" in me.get("/businesses").get_data(as_text=True)


# ------------------------------------------------------------------ the pages
def test_detail_page_groups_the_tasks_by_category(me):
    html = me.get(f"/due-diligence/{start(me)}").get_data(as_text=True)
    assert "Riverside Bistro" in html and "Austin, TX" in html and "Asking $850k" in html
    positions = [html.index(f'data-category="{name}"') for name in ("Financial", "Tax", "Legal", "Operations", "Customers &amp; Market", "Employees", "Assets &amp; IP")]
    assert positions == sorted(positions)
    assert "Bank statements (last 12 months)" in html and "Health inspection reports" in html
    assert html.count('class="dd-item"') == STANDARD_TASKS + 3 and "<span data-overall-percent>0</span>%" in html


def test_status_filter_hides_the_other_tasks(me, db):
    checklist = start(me)
    ajax(me, f"/due-diligence/item/{item_id(db, checklist, 'Bank statements (last 12 months)')}/status", status="Completed")
    html = me.get(f"/due-diligence/{checklist}?status=Completed").get_data(as_text=True)
    assert len(re.findall(r'data-status="Pending"\s+hidden', html)) == STANDARD_TASKS + 2
    assert not re.search(r'data-status="Completed"\s+hidden', html)
    assert "hidden" not in re.search(r'<li class="dd-item"[^>]*data-status="Completed"[^>]*>', html).group(0)
    assert len(re.findall(r'<li class="dd-item"[^>]*data-status="Pending" hidden', me.get(f"/due-diligence/{checklist}?status=nonsense").get_data(as_text=True))) == 0


def test_list_page_shows_the_progress_of_each_checklist(me, db):
    checklist = start(me)
    for title in ("Bank statements (last 12 months)", "Business tax returns (last 3 years)"):
        ajax(me, f"/due-diligence/item/{item_id(db, checklist, title)}/status", status="Completed")
    start(me, SAAS)
    html = me.get("/due-diligence").get_data(as_text=True)
    assert "Riverside Bistro" in html and "CloudLedger" in html
    assert "2 of 35 tasks verified" in html and "6%" in html and "0 of 35 tasks verified" in html
    assert "Checklists in progress" in html and "2 / 70" in html


# ------------------------------------------------------------------ change a task
def test_marking_tasks_updates_the_numbers_and_the_database(me, db):
    checklist = start(me)
    first = item_id(db, checklist, "Bank statements (last 12 months)")
    response = ajax(me, f"/due-diligence/item/{first}/status", status="Completed")
    data = response.get_json()
    assert response.status_code == 200 and data["ok"] and data["item"] == {"id": first, "status": "Completed", "category": "Financial"}
    assert data["summary"]["completed"] == 1 and data["summary"]["percent"] == 3 and data["summary"]["categories"]["Financial"]["completed"] == 1
    row = rows(db, "SELECT status, completed_at FROM due_diligence_items WHERE id = %s", first)[0]
    assert row["status"] == "Completed" and row["completed_at"] is not None
    ajax(me, f"/due-diligence/item/{first}/status", status="Pending")                          # undo: the date goes away
    assert rows(db, "SELECT completed_at FROM due_diligence_items WHERE id = %s", first)[0]["completed_at"] is None


def test_not_applicable_tasks_are_left_out_of_the_percentage(me, db):
    checklist = start(me)
    ajax(me, f"/due-diligence/item/{item_id(db, checklist, 'Lease or property agreement')}/status", status="Not Applicable")
    summary = ajax(me, f"/due-diligence/item/{item_id(db, checklist, 'Bank statements (last 12 months)')}/status", status="Completed").get_json()["summary"]
    assert (summary["total"], summary["counted"], summary["na"], summary["percent"]) == (35, 34, 1, 3)


def test_finishing_every_task_completes_the_checklist(me, db):
    checklist = start(me)
    ids = [r["id"] for r in rows(db, "SELECT id FROM due_diligence_items WHERE checklist_id = %s", checklist)]
    for number in ids:
        last = ajax(me, f"/due-diligence/item/{number}/status", status="Completed").get_json()
    assert last["summary"]["percent"] == 100
    assert rows(db, "SELECT status FROM due_diligence_checklists WHERE id = %s", checklist)[0]["status"] == "Completed"
    assert "Completed" in me.get("/due-diligence").get_data(as_text=True)
    ajax(me, f"/due-diligence/item/{ids[0]}/status", status="In Progress")
    assert rows(db, "SELECT status FROM due_diligence_checklists WHERE id = %s", checklist)[0]["status"] == "In Progress"


def test_a_wrong_status_is_refused(me, db):
    number = item_id(db, start(me), "Bank statements (last 12 months)")
    response = ajax(me, f"/due-diligence/item/{number}/status", status="Done!")
    assert response.status_code == 400 and not response.get_json()["ok"]
    assert rows(db, "SELECT status FROM due_diligence_items WHERE id = %s", number)[0]["status"] == "Pending"


def test_a_normal_form_post_works_without_javascript(me, db):
    checklist = start(me)
    number = item_id(db, checklist, "Bank statements (last 12 months)")
    response = post(me, f"/due-diligence/item/{number}/status", status="In Progress")
    assert response.status_code == 302 and response.headers["Location"].endswith(f"/due-diligence/{checklist}")
    assert "Marked as in progress" in me.get(response.headers["Location"]).get_data(as_text=True)
    assert rows(db, "SELECT status FROM due_diligence_items WHERE id = %s", number)[0]["status"] == "In Progress"


def test_changes_need_the_csrf_token(me, db):
    checklist = start(me)
    number = item_id(db, checklist, "Bank statements (last 12 months)")
    assert ajax(me, f"/due-diligence/item/{number}/status", token=False, status="Completed").status_code == 403
    me.post(f"/due-diligence/item/{number}/status", data={"status": "Completed"})
    me.post(f"/due-diligence/{checklist}/delete")
    assert rows(db, "SELECT status FROM due_diligence_items WHERE id = %s", number)[0]["status"] == "Pending"
    assert len(rows(db, "SELECT id FROM due_diligence_checklists")) == 1


# ------------------------------------------------------------------ who may see what
def test_other_buyers_cannot_see_or_change_a_checklist(app, me, db):
    checklist = start(me)
    number = item_id(db, checklist, "Bank statements (last 12 months)")
    other = app.test_client()
    log_in(other, INVESTOR)
    assert "Checklist not found" in other.get(f"/due-diligence/{checklist}", follow_redirects=True).get_data(as_text=True)
    assert ajax(other, f"/due-diligence/item/{number}/status", status="Completed").status_code == 404
    assert ajax(other, f"/due-diligence/{checklist}/items/add", category="Legal", title="Sneaky task").status_code == 404
    post(other, f"/due-diligence/{checklist}/delete")
    assert rows(db, "SELECT status FROM due_diligence_items WHERE id = %s", number)[0]["status"] == "Pending"
    assert len(rows(db, "SELECT id FROM due_diligence_checklists")) == 1
    assert "Riverside" not in other.get("/due-diligence").get_data(as_text=True)                 # not in their list either


def test_each_buyer_can_have_a_checklist_for_the_same_business(app, me, db):
    start(me)
    other = app.test_client()
    log_in(other, INVESTOR)
    start(other)
    assert len(rows(db, "SELECT id FROM due_diligence_checklists")) == 2


def test_an_admin_can_open_any_checklist(app, me, db):
    checklist = start(me)
    db.cursor().execute("INSERT INTO users (name, email, password, role) SELECT 'Ada Admin', 'ada@x.com', password, 'admin' FROM users WHERE id = 1")
    admin = app.test_client()
    log_in(admin, ("ada@x.com", "Demo@1234"))
    assert "Riverside Bistro" in admin.get(f"/due-diligence/{checklist}").get_data(as_text=True)
    assert admin.get("/_admin_only").get_data(as_text=True) == "secret admin page"


# ------------------------------------------------------------------ your own tasks
def test_add_your_own_task(me, db):
    checklist = start(me)
    response = ajax(me, f"/due-diligence/{checklist}/items/add", category="Legal", title="Ask for the franchise agreement", description="Check the transfer fee.")
    data = response.get_json()
    assert response.status_code == 201 and data["summary"]["total"] == STANDARD_TASKS + 4
    assert "Ask for the franchise agreement" in data["html"] and "Your task" in data["html"] and "data-edit" in data["html"]
    row = rows(db, "SELECT * FROM due_diligence_items WHERE id = %s", data["item"]["id"])[0]
    assert row["is_custom"] == 1 and row["category"] == "Legal" and row["position"] == STANDARD_TASKS + 4 and row["status"] == "Pending"
    assert "Ask for the franchise agreement" in me.get(f"/due-diligence/{checklist}").get_data(as_text=True)


@pytest.mark.parametrize("data,message", [
    ({"category": "Legal", "title": "ab"}, "between 3 and 200"),
    ({"category": "Legal", "title": "x" * 201}, "between 3 and 200"),
    ({"category": "Nonsense", "title": "A good title"}, "from the list"),
    ({"category": "", "title": "A good title"}, "Choose a category"),
    ({"category": "Legal", "title": "A good title", "description": "x" * 501}, "500 characters"),
])
def test_task_validation(me, db, data, message):
    checklist = start(me)
    response = ajax(me, f"/due-diligence/{checklist}/items/add", **data)
    assert response.status_code == 422 and message in response.get_json()["error"]
    assert rows(db, "SELECT COUNT(*) AS total FROM due_diligence_items WHERE is_custom = 1")[0]["total"] == 0
    flashed = post(me, f"/due-diligence/{checklist}/items/add", **data)                     # without JavaScript: a message on the page
    assert flashed.status_code == 302 and message in me.get(flashed.headers["Location"]).get_data(as_text=True)


def test_edit_and_delete_only_your_own_tasks(me, db):
    checklist = start(me)
    mine = ajax(me, f"/due-diligence/{checklist}/items/add", category="Tax", title="Check the VAT number").get_json()["item"]["id"]
    standard = item_id(db, checklist, "Bank statements (last 12 months)")
    changed = ajax(me, f"/due-diligence/item/{mine}/edit", title="Check the VAT registration", description="With the tax office.")
    assert changed.status_code == 200 and changed.get_json()["item"]["title"] == "Check the VAT registration"
    assert rows(db, "SELECT title, description FROM due_diligence_items WHERE id = %s", mine)[0] == {"title": "Check the VAT registration", "description": "With the tax office."}
    assert ajax(me, f"/due-diligence/item/{mine}/edit", title="no").status_code == 422
    for action in ("edit", "delete"):                                                        # the standard tasks stay as they are
        response = ajax(me, f"/due-diligence/item/{standard}/{action}", title="Changed title")
        assert response.status_code == 403 and "Not Applicable" in response.get_json()["error"]
    deleted = ajax(me, f"/due-diligence/item/{mine}/delete")
    assert deleted.status_code == 200 and deleted.get_json()["summary"]["total"] == STANDARD_TASKS + 3
    assert rows(db, "SELECT COUNT(*) AS total FROM due_diligence_items WHERE id = %s", mine)[0]["total"] == 0


def test_deleting_a_checklist_deletes_its_tasks(me, db):
    checklist = start(me)
    response = post(me, f"/due-diligence/{checklist}/delete")
    assert response.status_code == 302 and "Checklist deleted" in me.get("/due-diligence").get_data(as_text=True)
    assert rows(db, "SELECT COUNT(*) AS total FROM due_diligence_items")[0]["total"] == 0
    assert "Start due diligence" in me.get(f"/businesses/{RESTAURANT}").get_data(as_text=True)    # a new one can be started


# ------------------------------------------------------------------ errors
def test_database_down_is_friendly(me, monkeypatch):
    monkeypatch.setattr(config, "MYSQL_PASSWORD", "wrong-password")
    response = me.get("/due-diligence")
    assert response.status_code == 503 and "unavailable" in response.get_data(as_text=True) and "Traceback" not in response.get_data(as_text=True)


def test_the_controller_follows_the_oop_pattern():
    from app.controllers.base_controller import BaseController
    from app.controllers.due_diligence_controller import DueDiligenceController
    from app.models.base_model import BaseModel
    from app.models.checklist_template import ChecklistTemplate
    from app.models.due_diligence_checklist import DueDiligenceChecklist
    from app.models.due_diligence_item import DueDiligenceItem
    assert issubclass(DueDiligenceController, BaseController)                                   # inheritance
    assert issubclass(DueDiligenceChecklist, BaseModel) and issubclass(DueDiligenceItem, BaseModel)
    assert DueDiligenceChecklist().table == "due_diligence_checklists" and DueDiligenceItem().table == "due_diligence_items"
    controller = DueDiligenceController()                                                       # composition
    assert isinstance(controller.checklist_model, DueDiligenceChecklist) and isinstance(controller.checklist_model.template, ChecklistTemplate)
    assert isinstance(controller.checklist_model.items, DueDiligenceItem)
