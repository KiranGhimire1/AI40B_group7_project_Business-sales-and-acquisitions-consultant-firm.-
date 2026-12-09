from flask import render_template, current_app

from app.controllers.base_controller import BaseController
from app.models.business import Business

class AccountController(BaseController):
    def __init__(self):
        super().__init__()
        self.__business = Business()

    def dashboard(self):
        denied = self.require_login()
        if denied:
            return denied
        try:
            summary = self.__business.summary()
            latest = self.__business.latest(5)
        except Exception:
            current_app.logger.exception("Dashboard: database error")
            return render_template("dashboard.html", db_error=True, summary=None, latest=[]), 503
        cards = {
            "total": summary["total"],
            "total_ask": self.money_short(summary["total_ask"]),
            "average_ask": self.money_short(summary["average_ask"]),
        }
        latest = [{"id": row["id"], "name": row["name"], "industry": row["industry"],
                   "location": row["location"], "ask": self.money_short(row["asking_price"])} for row in latest]
        return render_template("dashboard.html", db_error=False, summary=cards, latest=latest)

    def profile(self):
        denied = self.require_login()
        if denied:
            return denied
        return render_template("profile.html", user=self.current_user())

    def help(self):
        return render_template("help.html")
