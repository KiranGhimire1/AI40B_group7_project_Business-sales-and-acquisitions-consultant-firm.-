"""
============================================================
  OOP Concept: INHERITANCE (User Controller: public pages)
============================================================
  - UserController INHERITS from BaseController.
  - It serves the pages everybody can open: home, about,
    contact and help.
============================================================
"""

from flask import render_template, request, flash, redirect, url_for

from app.controllers.base_controller import BaseController
from app.models.business import Business


class UserController(BaseController):
    """Public pages (no login needed)."""

    def __init__(self):
        super().__init__()

    def home(self):
        # Live numbers from MySQL for the home page. If MySQL is not reachable the page still opens.
        try:
            row = Business().summary()
            summary = {"total": row["total"], "total_ask": self.money_short(row["total_ask"])}
        except Exception:
            summary = None
        return render_template("home.html", summary=summary)

    def about(self):
        return render_template("about.html")

    def help(self):
        return render_template("help.html")

    def contact(self):
        if request.method == "POST":
            name, email, message = self.get_form_data("name", "email", "message")

            if not name or not email or not message:
                flash("Please fill in your name, email and message.", "error")
                return render_template("contact.html", name=name, email=email, message=message)

            # No messages table exists in this project yet, so nothing is saved.
            flash("Thanks " + name + "! Your message was checked, but it is not stored yet "
                  "because this project has no messages table.", "info")
            return redirect(url_for("user.contact"))

        return render_template("contact.html")
