import ast
import unittest
from pathlib import Path

from app import create_app

CONTROLLERS = Path(__file__).resolve().parent.parent / "app" / "controllers"


class ControllersTest(unittest.TestCase):
    def test_every_method_a_controller_calls_on_itself_exists(self):
        shared = self.methods((CONTROLLERS / "base_controller.py").read_text(encoding="utf-8"))
        for file in CONTROLLERS.glob("*_controller.py"):
            source = file.read_text(encoding="utf-8")
            called = {node.func.attr for node in ast.walk(ast.parse(source))
                      if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                      and isinstance(node.func.value, ast.Name) and node.func.value.id == "self"}
            self.assertEqual(called - self.methods(source) - shared, set(), file.name)

    @staticmethod
    def methods(source):
        return {node.name for node in ast.walk(ast.parse(source)) if isinstance(node, ast.FunctionDef)}

    def test_every_part_of_the_site_has_its_routes(self):
        parts = {rule.endpoint.partition(".")[0] for rule in create_app().url_map.iter_rules()}
        self.assertEqual(parts, {"static", "home", "auth", "overview", "voice", "dashboard", "listing", "business",
                                 "records", "profile", "admin", "notification", "message", "match", "deal", "nda", "document", "checklist", "calendar", "support", "consultant", "payment", "report", "share", "preference"})


if __name__ == "__main__":
    unittest.main()
