import unittest
from unittest.mock import patch

import member_projects


class ProjectWorkflowTests(unittest.TestCase):
    def test_brief_validation_and_normalization(self):
        brief = member_projects.validate_brief({
            "title": "  Inventory helper  ",
            "description": "Track stock and reorder points.",
            "category": "workflow",
            "tags": ["Warehouse", "warehouse", "Automation"],
        })
        self.assertEqual(brief["title"], "Inventory helper")
        self.assertEqual(brief["tags"], ["Warehouse", "Automation"])

    def test_rejects_empty_or_oversized_brief(self):
        with self.assertRaises(member_projects.ProjectValidationError):
            member_projects.validate_brief({"title": "", "description": "x"})
        with self.assertRaises(member_projects.ProjectValidationError):
            member_projects.validate_brief({"title": "x", "description": "x" * 12001})

    def test_rejects_invalid_category(self):
        with self.assertRaises(member_projects.ProjectValidationError):
            member_projects.validate_brief({"title": "x", "description": "y", "category": "../admin"})

    def test_approval_gates(self):
        self.assertIn("approved", member_projects.TRANSITIONS["awaiting_approval"])
        self.assertIn("delivered", member_projects.CUSTOMER_APPROVAL_REQUIRED)
        self.assertFalse(member_projects.capability_status()["external_actions_enabled"])
        self.assertFalse(member_projects.capability_status()["code_execution"])

    def test_transition_requires_owner_approval(self):
        class FakeCursor:
            def __init__(self):
                self.calls = 0
            def execute(self, *args, **kwargs):
                self.calls += 1
            def fetchone(self):
                return {"status": "awaiting_approval"}
        class FakeConnection:
            def __init__(self):
                self.cursor = FakeCursor()
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def execute(self, *args, **kwargs):
                return self.cursor
        with patch.object(member_projects.database, "connection", return_value=FakeConnection()):
            with self.assertRaises(PermissionError):
                member_projects.transition_project("member", "00000000-0000-4000-8000-000000000001", "approved")

    def test_project_lookup_is_scoped_to_authenticated_member(self):
        class FakeCursor:
            def __init__(self):
                self.calls = []
            def fetchone(self):
                return {"project_id": "00000000-0000-4000-8000-000000000001",
                        "member_id": "00000000-0000-4000-8000-000000000002",
                        "title": "Private", "description": "brief", "category": "custom",
                        "status": "draft", "tags": [], "metadata": {}}
            def fetchall(self):
                return []
        class FakeConnection:
            def __init__(self):
                self.cursor = FakeCursor()
                self.queries = []
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def execute(self, query, params=None):
                self.queries.append((query, params))
                return self.cursor
        fake = FakeConnection()
        with patch.object(member_projects.database, "connection", return_value=fake):
            result = member_projects.get_project(
                "00000000-0000-4000-8000-000000000002",
                "00000000-0000-4000-8000-000000000001",
            )
        self.assertIsNotNone(result)
        self.assertIn("member_id=%s::uuid AND project_id=%s::uuid", fake.queries[0][0])
        self.assertEqual(fake.queries[0][1], (
            "00000000-0000-4000-8000-000000000002",
            "00000000-0000-4000-8000-000000000001",
        ))
        self.assertFalse(member_projects.capability_status()["external_actions_enabled"])


if __name__ == "__main__":
    unittest.main()
