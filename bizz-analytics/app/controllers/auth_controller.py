from flask import render_template, redirect, url_for


class AuthController:

    def home(self):                                 # NEW
        return redirect(url_for("auth.login"))      # NEW

    def login(self):
        return render_template("login.html")