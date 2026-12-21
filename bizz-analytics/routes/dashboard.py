"""Dashboard page - US-04 (own file, does not touch any other module).

URL: /page/dashboard  (the sidebar's "Dashboard" link already points here).

Shows, personalised by role (seller / buyer / consultant):
  - valuation totals     (business_valuations)
  - listings             (dash_listings)   - seller, consultant
  - deals and stages     (watchlist_deals for buyers, dash_deals for the others)
  - upcoming meetings    (dash_meetings)
  - notifications        (dash_notifications)
The page refreshes itself every 30 seconds (see static/js/dashboard.js).

The dash_* tables are created by this file on first visit, so schema.sql is not touched.
Set SEED_DEMO_DATA = False to stop the sample rows being added.
"""
from datetime import datetime, timedelta, timezone

from flask import Blueprint, current_app, g, jsonify, render_template, url_for

from database.db import execute, get_db, query_all, query_one
from utils.decorators import login_required

bp = Blueprint("dashboard", __name__)

SEED_DEMO_DATA = True
DEFAULT_CURRENCY = "NPR"
STAGES = ["Interested", "Negotiation", "Due Diligence", "Agreement", "Completed", "Cancelled"]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS dash_listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    business_name TEXT NOT NULL, industry TEXT DEFAULT '', location TEXT DEFAULT '',
    asking_price REAL NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','draft','sold')),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dash_deals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    business_name TEXT NOT NULL, counterparty TEXT DEFAULT '',
    value REAL NOT NULL DEFAULT 0,
    stage TEXT NOT NULL DEFAULT 'Interested'
        CHECK (stage IN ('Interested','Negotiation','Due Diligence','Agreement','Completed','Cancelled')),
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dash_meetings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL, with_name TEXT DEFAULT '',
    starts_at TEXT NOT NULL,              -- local time, format 2026-12-11T10:30
    location TEXT DEFAULT '', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dash_notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    message TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'info',
    is_read INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dash_seeded (user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE);
CREATE INDEX IF NOT EXISTS idx_dash_listings_user ON dash_listings(user_id);
CREATE INDEX IF NOT EXISTS idx_dash_deals_user ON dash_deals(user_id);
CREATE INDEX IF NOT EXISTS idx_dash_meetings_user ON dash_meetings(user_id, starts_at);
CREATE INDEX IF NOT EXISTS idx_dash_notifications_user ON dash_notifications(user_id);
"""

_ready_for = set()


# ----------------------------------------------------------------------------- helpers
class Portfolio:
    """Totals across one user's saved valuations."""

    def __init__(self, rows):
        self.items = [dict(r) for r in rows]          # newest first

    @property
    def count(self):
        return len(self.items)

    @property
    def currency(self):
        return self.items[0]["currency"] if self.items else DEFAULT_CURRENCY

    @property
    def revenue(self):
        return sum(i["annual_revenue"] or 0 for i in self.items)

    @property
    def profit(self):
        return sum(i["annual_profit"] or 0 for i in self.items)

    @property
    def assets(self):
        return sum(i["total_assets"] or 0 for i in self.items)

    @property
    def estimated_value(self):
        return sum(i["estimated_value"] or 0 for i in self.items)

    @property
    def margin(self):
        return (self.profit / self.revenue * 100) if self.revenue > 0 else 0

    @property
    def margin_capped(self):
        return max(0, min(self.margin, 100))

    def bar_percent(self, value):
        """Bar height 0-100, relative to the largest of revenue, profit, assets."""
        biggest = max(self.revenue, self.profit, self.assets)
        return round(max(value, 0) / biggest * 100) if biggest > 0 else 0


def _money_formatter(currency):
    return lambda value: f"{currency} {value or 0:,.0f}"


def _latest_per_business(rows):
    """Keep only the newest valuation of each business (rows are newest first)."""
    seen, out = set(), []
    for r in rows:
        key = (r["business_name"] or "").strip().lower()
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out


def _ago(iso):
    try:
        then = datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return ""
    if then.tzinfo is None:
        then = then.replace(tzinfo=timezone.utc)
    secs = int((datetime.now(timezone.utc) - then).total_seconds())
    if secs < 60:
        return "just now"
    if secs < 3600:
        return f"{secs // 60} min ago"
    if secs < 86400:
        return f"{secs // 3600} h ago"
    return f"{secs // 86400} d ago"


def _format_meeting(row):
    start = datetime.strptime(row["starts_at"], "%Y-%m-%dT%H:%M")
    today = datetime.now().date()
    if start.date() == today:
        label = "Today"
    elif start.date() == today + timedelta(days=1):
        label = "Tomorrow"
    else:
        label = start.strftime("%a, %d %b %Y")
    return {"title": row["title"], "with_name": row["with_name"], "location": row["location"],
            "day": start.strftime("%d"), "mon": start.strftime("%b").upper(),
            "date_label": label, "time_label": start.strftime("%I:%M %p").lstrip("0")}


# ----------------------------------------------------------------------------- tables + demo data
def _ensure_tables():
    path = current_app.config["DATABASE"]
    if path not in _ready_for:
        db = get_db()
        db.executescript(_SCHEMA)
        db.commit()
        _ready_for.add(path)


def _demo_rows(view):
    now_utc = datetime.now(timezone.utc)

    def ago(**kw):
        return (now_utc - timedelta(**kw)).isoformat()

    def at(days, hour, minute):
        d = datetime.now() + timedelta(days=days)
        return d.replace(hour=hour, minute=minute, second=0, microsecond=0).strftime("%Y-%m-%dT%H:%M")

    if view == "buyer":
        return dict(
            listings=[], deals=[],
            meetings=[("Site visit - Himalayan Coffee House", "Ram Shrestha (seller)", at(1, 10, 30), "Kathmandu"),
                      ("Due diligence call", "Bizz consultant", at(3, 14, 0), "Video call"),
                      ("Offer discussion - Everest Digital Studio", "Sita Rai (seller)", at(6, 11, 0), "Video call")],
            notifications=[("A seller replied to your enquiry.", "deal", ago(hours=2), 0),
                           ("Himalayan Coffee House changed its asking price.", "listing", ago(hours=20), 0),
                           ("Your site visit is confirmed for tomorrow.", "meeting", ago(days=2), 1)])
    if view == "consultant":
        return dict(
            listings=[("Lakeside Trekking Gear", "Retail", "Pokhara, Nepal", 7200000, "active"),
                      ("Green Valley Agro", "Agriculture", "Chitwan, Nepal", 6500000, "active")],
            deals=[("Lakeside Trekking Gear", "Client: R. Gurung", "Negotiation", 7000000),
                   ("Green Valley Agro", "Client: S. Thapa", "Interested", 6300000)],
            meetings=[("Valuation review with client", "R. Gurung", at(1, 15, 0), "Video call"),
                      ("Buyer introduction", "Nepal Capital Partners", at(4, 10, 0), "Kathmandu office")],
            notifications=[("A client approved your valuation report.", "deal", ago(hours=3), 0),
                           ("New buyer enquiry on Lakeside Trekking Gear.", "listing", ago(days=1), 0),
                           ("Meeting reminder: valuation review tomorrow.", "meeting", ago(days=1, hours=2), 1)])
    return dict(
        listings=[("Himalayan Coffee House", "Food & Beverage", "Kathmandu, Nepal", 8500000, "active"),
                  ("Everest Digital Studio", "Technology", "Lalitpur, Nepal", 12500000, "active"),
                  ("Green Valley Agro", "Agriculture", "Chitwan, Nepal", 6500000, "draft")],
        deals=[("Himalayan Coffee House", "Sita Traders", "Negotiation", 8200000),
               ("Everest Digital Studio", "Nepal Capital Partners", "Due Diligence", 12000000)],
        meetings=[("Buyer call - Himalayan Coffee House", "Sita Traders", at(1, 11, 0), "Video call"),
                  ("Due diligence review", "Nepal Capital Partners", at(2, 14, 30), "Kathmandu office"),
                  ("Valuation walkthrough", "Bizz consultant", at(5, 10, 0), "Video call")],
        notifications=[("Sita Traders made an offer on Himalayan Coffee House.", "deal", ago(hours=1), 0),
                       ("Your listing Everest Digital Studio was viewed 12 times today.", "listing", ago(hours=6), 0),
                       ("Meeting reminder: buyer call tomorrow at 11:00 AM.", "meeting", ago(hours=18), 1)])


def _seed_demo_data(user_id, view):
    """Add sample rows once per user so the dashboard is not empty."""
    if not SEED_DEMO_DATA:
        return
    db = get_db()
    if db.execute("INSERT OR IGNORE INTO dash_seeded (user_id) VALUES (?)", (user_id,)).rowcount == 0:
        db.commit()
        return
    ts = datetime.now(timezone.utc).isoformat()
    demo = _demo_rows(view)
    for name, industry, loc, price, status in demo["listings"]:
        db.execute("""INSERT INTO dash_listings (user_id, business_name, industry, location, asking_price, status, created_at)
                      VALUES (?,?,?,?,?,?,?)""", (user_id, name, industry, loc, price, status, ts))
    for name, who, stage, value in demo["deals"]:
        db.execute("""INSERT INTO dash_deals (user_id, business_name, counterparty, stage, value, created_at, updated_at)
                      VALUES (?,?,?,?,?,?,?)""", (user_id, name, who, stage, value, ts, ts))
    for title, who, starts_at, where in demo["meetings"]:
        db.execute("""INSERT INTO dash_meetings (user_id, title, with_name, starts_at, location, created_at)
                      VALUES (?,?,?,?,?,?)""", (user_id, title, who, starts_at, where, ts))
    for message, kind, created, is_read in demo["notifications"]:
        db.execute("""INSERT INTO dash_notifications (user_id, message, kind, is_read, created_at)
                      VALUES (?,?,?,?,?)""", (user_id, message, kind, is_read, created))
    db.commit()


# ----------------------------------------------------------------------------- page data
def _build_context():
    user_id, role = g.user["id"], g.user["role"]
    view = role if role in ("buyer", "consultant") else "seller"
    _ensure_tables()
    _seed_demo_data(user_id, view)

    valuations = query_all(
        """SELECT id, business_name, industry, currency, annual_revenue, annual_profit,
                  total_assets, COALESCE(estimated_value, asset_value) AS estimated_value, created_at
           FROM business_valuations WHERE user_id = ? ORDER BY created_at DESC, id DESC""", (user_id,))
    portfolio = Portfolio(_latest_per_business(valuations))

    # buyer: watchlist pipeline by stage
    pipeline, watch_total = [], 0
    if view == "buyer":
        found = {r["stage"]: r for r in query_all(
            """SELECT stage, COUNT(*) AS n, COALESCE(SUM(estimated_value), 0) AS value
               FROM watchlist_deals WHERE user_id = ? GROUP BY stage""", (user_id,))}
        pipeline = [{"stage": s, "n": found[s]["n"] if s in found else 0,
                     "value": found[s]["value"] if s in found else 0} for s in STAGES]
        watch_total = sum(p["n"] for p in pipeline)

    # listings (seller, consultant): active only
    listings, listing_count = [], 0
    if view != "buyer":
        listings = query_all(
            """SELECT business_name, industry, location, asking_price, created_at FROM dash_listings
               WHERE user_id = ? AND status = 'active' ORDER BY created_at DESC, id DESC LIMIT 8""", (user_id,))
        listing_count = query_one(
            "SELECT COUNT(*) AS n FROM dash_listings WHERE user_id = ? AND status = 'active'", (user_id,))["n"]

    # deals + stage (buyer uses the watchlist, the others use dash_deals)
    if view == "buyer":
        deals = query_all(
            """SELECT business_name, COALESCE(category, '') AS who, estimated_value AS value, stage, updated_at
               FROM watchlist_deals WHERE user_id = ? ORDER BY updated_at DESC, id DESC LIMIT 8""", (user_id,))
        open_deals = query_one(
            """SELECT COUNT(*) AS n FROM watchlist_deals
               WHERE user_id = ? AND stage NOT IN ('Completed','Cancelled')""", (user_id,))["n"]
    else:
        deals = query_all(
            """SELECT business_name, counterparty AS who, value, stage, updated_at FROM dash_deals
               WHERE user_id = ? ORDER BY updated_at DESC, id DESC LIMIT 8""", (user_id,))
        open_deals = query_one(
            """SELECT COUNT(*) AS n FROM dash_deals
               WHERE user_id = ? AND stage NOT IN ('Completed','Cancelled')""", (user_id,))["n"]

    # upcoming meetings
    now_local = datetime.now().strftime("%Y-%m-%dT%H:%M")
    meetings = [_format_meeting(r) for r in query_all(
        """SELECT title, with_name, starts_at, location FROM dash_meetings
           WHERE user_id = ? AND starts_at >= ? ORDER BY starts_at ASC LIMIT 5""", (user_id, now_local))]
    meeting_count = query_one(
        "SELECT COUNT(*) AS n FROM dash_meetings WHERE user_id = ? AND starts_at >= ?", (user_id, now_local))["n"]

    # notifications
    notifications = [{"message": r["message"], "kind": r["kind"], "is_read": bool(r["is_read"]),
                      "ago": _ago(r["created_at"])} for r in query_all(
        """SELECT message, kind, is_read, created_at FROM dash_notifications
           WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT 6""", (user_id,))]
    unread_count = query_one(
        "SELECT COUNT(*) AS n FROM dash_notifications WHERE user_id = ? AND is_read = 0", (user_id,))["n"]

    return dict(
        view=view, portfolio=portfolio, money=_money_formatter(portfolio.currency),
        money_default=_money_formatter(DEFAULT_CURRENCY),
        pipeline=pipeline, watch_total=watch_total,
        listings=[dict(r) for r in listings], listing_count=listing_count,
        deals=[dict(r) for r in deals], open_deals=open_deals,
        with_label="Category" if view == "buyer" else "Counterparty",
        meetings=meetings, meeting_count=meeting_count,
        notifications=notifications, unread_count=unread_count,
        valuation_url=url_for("valuation.valuation_page"),
        watchlist_url=url_for("pages.placeholder", name="watchlist"),
    )


# ----------------------------------------------------------------------------- routes
@bp.route("/page/dashboard")
@login_required
def dashboard_page():
    from routes.profile import fresh_user       # same helper the other pages use
    ctx = _build_context()
    return render_template("dashboard.html", title="Dashboard", active="dashboard",
                           user=fresh_user(), live_url=url_for("dashboard.dashboard_live"), **ctx)


@bp.route("/page/dashboard/live")
@login_required
def dashboard_live():
    """Only the changing part of the page. dashboard.js asks for this every 30 seconds."""
    return render_template("dashboard_live.html", **_build_context())


@bp.route("/api/dashboard/notifications/read", methods=["POST"])
@login_required
def mark_notifications_read():
    _ensure_tables()
    execute("UPDATE dash_notifications SET is_read = 1 WHERE user_id = ? AND is_read = 0", (g.user["id"],))
    return jsonify(ok=True)