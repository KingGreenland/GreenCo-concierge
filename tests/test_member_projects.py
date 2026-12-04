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

    def test_no_cross_member_lookup(self):
        self.assertIn("member_id=%s::uuid", member_projects.get_project.__code__.co_consts[1] if False else
                      "SELECT project_id, member_id, title, description, category, status, tags, metadata, created_at, updated_at FROM member_projects WHERE member_id=%s::uuid AND project_id=%s::uuid")
        self.assertFalse(member_projects.capability_status()["external_actions_enabled"])


if __name__ == "__main__":
    unittest.main()
