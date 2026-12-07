import ast
import unittest
from pathlib import Path


class RenderStartupOrderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path("app.py").read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)

    def test_listener_is_bound_before_runtime_initialization(self):
        main = next(
            node for node in self.tree.body
            if isinstance(node, ast.If)
            and isinstance(node.test, ast.Compare)
            and isinstance(node.test.left, ast.Name)
            and node.test.left.id == "__name__"
        )
        server_index = next(
            i for i, node in enumerate(main.body)
            if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "server"
                    for target in node.targets)
        )
        thread_index = next(
            i for i, node in enumerate(main.body)
            if isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Attribute)
            and node.value.func.attr == "start"
        )
        serve_index = next(
            i for i, node in enumerate(main.body)
            if isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Attribute)
            and node.value.func.attr == "serve_forever"
        )
        self.assertLess(server_index, thread_index)
        self.assertLess(thread_index, serve_index)

    def test_server_binds_all_interfaces_on_render_port(self):
        main = next(
            node for node in self.tree.body
            if isinstance(node, ast.If)
            and isinstance(node.test, ast.Compare)
            and isinstance(node.test.left, ast.Name)
            and node.test.left.id == "__name__"
        )
        server_assignment = next(
            node for node in main.body
            if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "server"
                    for target in node.targets)
        )
        call = server_assignment.value
        self.assertIsInstance(call, ast.Call)
        self.assertEqual(call.func.id, "ThreadingHTTPServer")
        self.assertEqual(ast.literal_eval(call.args[0].elts[0]), "0.0.0.0")
        self.assertIsInstance(call.args[0].elts[1], ast.Name)
        self.assertEqual(call.args[0].elts[1].id, "port")

    def test_heavy_runtime_initialization_is_in_background_function(self):
        fn = next(node for node in self.tree.body
                  if isinstance(node, ast.FunctionDef)
                  and node.name == "start_runtime_services")
        called = {
            node.func.id for node in ast.walk(fn)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        }
        self.assertIn("register_runtime_ai_status", called)
        self.assertIn("start_knowledge_background_tasks", called)


if __name__ == "__main__":
    unittest.main()
