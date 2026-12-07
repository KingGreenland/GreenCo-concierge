import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class BootstrapStartupTests(unittest.TestCase):
    def test_app_enters_bootstrap_before_heavy_imports(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        lines = source.splitlines()
        self.assertIn('if __name__ == "__main__":', lines[0:3])
        guard_index = source.index("from greenco_bootstrap import run")
        database_import_index = source.index("import database")
        self.assertLess(guard_index, database_import_index)

    def test_bootstrap_binds_listener_before_importing_application(self):
        source = (ROOT / "greenco_bootstrap.py").read_text(encoding="utf-8")
        run_body = source[source.index("def run():"):]
        bind_index = run_body.index('ThreadingHTTPServer(("0.0.0.0", port), BootstrapHandler)')
        loader_start_index = run_body.index('target=_load_application')
        self.assertLess(bind_index, loader_start_index)
        self.assertIn('importlib.import_module("app")', source)
        self.assertIn("GreenCo bootstrap listener bound", source)
        self.assertIn("application import failed", source)

    def test_bootstrap_delegates_existing_handler_methods(self):
        source = (ROOT / "greenco_bootstrap.py").read_text(encoding="utf-8")
        self.assertIn('getattr(application.Handler, "do_" + self.command, None)', source)
        self.assertIn("types.MethodType(target, self)", source)
        self.assertIn("do_GET = _dispatch", source)
        self.assertIn("do_POST = _dispatch", source)


if __name__ == "__main__":
    unittest.main()
