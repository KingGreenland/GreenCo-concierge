"""Real PostgreSQL acceptance tests for private project persistence.

The main unit suite skips this module unless DATABASE_URL is configured.
The dedicated GitHub Actions job supplies an ephemeral PostgreSQL service.
"""
import os
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor

import database
import member_projects


@unittest.skipUnless(database.database_url(), "DATABASE_URL is not configured; run the PostgreSQL integration job")
class MemberProjectPostgresIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with database.connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS member_accounts (
                    member_id UUID PRIMARY KEY
                )
            """)
        member_projects.initialize()

    def setUp(self):
        self.member_a = str(uuid.uuid4())
        self.member_b = str(uuid.uuid4())
        with database.connection() as conn:
            conn.execute("DELETE FROM member_projects")
            conn.execute("DELETE FROM member_accounts")
            conn.execute("INSERT INTO member_accounts(member_id) VALUES (%s), (%s)",
                         (self.member_a, self.member_b))

    def test_concurrent_schema_initialization_is_serialized(self):
        with database.connection() as conn:
            conn.execute("DROP TABLE IF EXISTS member_project_events CASCADE")
            conn.execute("DROP TABLE IF EXISTS member_projects CASCADE")
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _index: member_projects.initialize(), range(8)))
        self.assertEqual(results, [None] * 8)
        with database.connection() as conn:
            self.assertIsNotNone(conn.execute(
                "SELECT to_regclass('public.member_projects') AS table_name"
            ).fetchone()["table_name"])

    def test_project_persists_and_isolated_between_members(self):
        project = member_projects.create_project(self.member_a, {
            "title": "Customer inventory app",
            "description": "Track inventory, reorder points and reports.",
            "category": "software",
            "tags": ["inventory", "reporting"],
        })
        self.assertEqual(project["status"], "draft")
        self.assertEqual(len(member_projects.list_projects(self.member_a)), 1)
        self.assertEqual(member_projects.list_projects(self.member_b), [])
        self.assertIsNone(member_projects.get_project(self.member_b, project["project_id"]))
        fetched = member_projects.get_project(self.member_a, project["project_id"])
        self.assertEqual(fetched["title"], "Customer inventory app")
        self.assertEqual(fetched["tags"], ["inventory", "reporting"])
        self.assertEqual(len(fetched["events"]), 1)

    def test_approval_gates_and_full_project_lifecycle_persist(self):
        project = member_projects.create_project(self.member_a, {
            "title": "Workflow",
            "description": "Validate project lifecycle transitions.",
            "category": "workflow",
        })
        project_id = project["project_id"]
        for status in ("requirements", "research", "scoped", "awaiting_approval"):
            member_projects.transition_project(self.member_a, project_id, status)
        with self.assertRaises(PermissionError):
            member_projects.transition_project(self.member_a, project_id, "approved")
        member_projects.transition_project(self.member_a, project_id, "approved",
                                           note="Member approved build.", member_approved=True)
        for status in ("building", "testing", "review"):
            member_projects.transition_project(self.member_a, project_id, status)
        with self.assertRaises(PermissionError):
            member_projects.transition_project(self.member_a, project_id, "delivered")
        member_projects.transition_project(self.member_a, project_id, "delivered",
                                           note="Member approved delivery.", member_approved=True)
        fetched = member_projects.get_project(self.member_a, project_id)
        self.assertEqual(fetched["status"], "delivered")
        self.assertEqual(len(fetched["events"]), 10)


if __name__ == "__main__":
    unittest.main()
