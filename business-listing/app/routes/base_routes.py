from abc import ABC, abstractmethod

from flask import Blueprint

POST = ("POST",)
GET_AND_POST = ("GET", "POST")


class BaseRoutes(ABC):
    """Parent of every routes class: makes the Blueprint and connects each address to a controller method."""

    NAME = ""
    CONTROLLER = None

    def __init__(self):
        self.__blueprint = Blueprint(self.NAME, __name__)
        self.__controller = self.CONTROLLER()
        self._register(self.__controller)

    @property
    def blueprint(self):
        return self.__blueprint

    @abstractmethod
    def _register(self, controller):
        """Subclasses list their addresses here with self._public(...) and self._private(...)."""

    def _public(self, rule, endpoint, view, methods=("GET",)):
        """An address that everybody may open."""
        self.__blueprint.add_url_rule(rule, endpoint, view, methods=list(methods))

    def _private(self, rule, endpoint, view, methods=("GET",)):
        """An address for signed-in people only. Anybody else is sent to the sign-in page."""
        self._public(rule, endpoint, self.__controller.login_required(view), methods)

    def _admin(self, rule, endpoint, view, methods=("GET",)):
        """An address for administrators only."""
        self._public(rule, endpoint, self.__controller.admin_required(view), methods)
