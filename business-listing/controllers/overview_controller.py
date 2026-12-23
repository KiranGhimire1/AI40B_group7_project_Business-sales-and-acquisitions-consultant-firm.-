from threading import Thread

from flask import g, request

from controllers.base_controller import BaseController
from models import Business
from services import Assistant, RateLimiter, SalesReport
from services.conversation import conversation
from services.voice import Voice


class OverviewController(BaseController):
    """Home for a signed-in owner: ask the assistant a question, with the main figures as dials below."""

    NAME = "overview"

    def __init__(self):
        self.__ask_limiter = RateLimiter(30, 60)
        super().__init__()
        Thread(target=Assistant.warm_up, daemon=True).start()

    def _register_routes(self):
        self._route("/home", "index", self._login_required(self.index))
        self._route("/api/ask", "ask", self._login_required(self.ask), ("POST",))

    @staticmethod
    def _report():
        business = Business.for_owner(g.user.id)
        return SalesReport(business.id) if business else None

    def index(self):
        Thread(target=conversation, daemon=True).start()  # ready by the time a message is typed; it needs 1.5 GB of memory
        report = self._report()
        return self._render("overview.html", report=report if report and report.has_data else None,
                            starters=Assistant.STARTERS, max_length=Assistant.MAX_LENGTH, can_listen=Voice.is_ready())

    def ask(self):
        self._verify_csrf()
        data = self._input()
        text = str(data.get("question", "")).strip()
        earlier = self.__earlier((request.get_json(silent=True) or {}).get("history"))
        if not 1 <= len(text) <= Assistant.MAX_LENGTH:
            return self._fail(message=f"Write a question of up to {Assistant.MAX_LENGTH} characters.")
        if self.__ask_limiter.is_blocked(g.user.id):
            return self._fail(message="That is a lot of questions. Please wait a minute.", status=429)
        self.__ask_limiter.record(g.user.id)
        report = self._report()
        if report is None:
            return self._fail(message="Add your business on the My Business page first.", status=409)
        return self._ok(answer=Assistant(report, name=g.user.first_name).ask(
            text, [question for question, _ in earlier], [answer for _, answer in earlier]))

    @staticmethod
    def __earlier(sent):
        """The last few [question, answer] pairs that the page sent along, without anything that does not fit."""
        return [(pair[0], pair[1][:Assistant.LONGEST_REPLY]) for pair in (sent if isinstance(sent, list) else [])[-Assistant.MEMORY:]
                if isinstance(pair, list) and len(pair) == 2 and all(isinstance(part, str) for part in pair)
                and len(pair[0]) <= Assistant.MAX_LENGTH]
