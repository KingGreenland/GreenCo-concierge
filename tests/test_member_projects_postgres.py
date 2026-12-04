"""Real PostgreSQL acceptance tests for private project persistence.

The main unit suite skips this module unless DATABASE_URL is configured.
The dedicated GitHub Actions job supplies an ephemeral PostgreSQL service.
"""
import os
import unittest
import uuid
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import database
import member_projects
import member_accounts


@unittest.skipUnless(database.database_url(), "DATABASE_URL is not configured; run the PostgreSQL integration job")
class MemberProjectPostgresIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        member_accounts.initialize()
        member_projects.initialize()

    def setUp(self):
        self.member_a = str(uuid.uuid4())
        self.member_b = str(uuid.uuid4())
        with database.connection() as conn:
            conn.execute("DELETE FROM member_projects")
            conn.execute("DELETE FROM member_accounts")
            conn.execute("""
                INSERT INTO member_accounts(member_id, email, password_hash, full_name)
                VALUES (%s, %s, %s, %s), (%s, %s, %s, %s)
            """, (
                self.member_a, f"{self.member_a}@example.test", "test-hash", "Synthetic A",
                self.member_b, f"{self.member_b}@example.test", "test-hash", "Synthetic B",
            ))

    def test_concurrent_schema_initialization_is_serialized(self):
        schema = "greenco_init_" + uuid.uuid4().hex
        with database.connection() as conn:
            conn.execute(f'CREATE SCHEMA "{schema}"')
            conn.execute(
                f'CREATE TABLE "{schema}".member_accounts (member_id UUID PRIMARY KEY)'
            )
        original_connection = database.connection

        @contextmanager
        def isolated_connection():
            with original_connection() as conn:
                conn.execute(f'SET search_path TO "{schema}"')
                yield conn

        try:
            with patch("database.connection", isolated_connection):
                with ThreadPoolExecutor(max_workers=8) as pool:
                    results = list(pool.map(
                        lambda _index: member_projects.initialize(), range(8)
                    ))
            self.assertEqual(results, [None] * 8)
            with original_connection() as conn:
                row = conn.execute(
                    "SELECT to_regclass(%s) AS table_name",
                    (f"{schema}.member_projects",),
                ).fetchone()
                self.assertIsNotNone(row["table_name"])
        finally:
            with original_connection() as conn:
                conn.execute(f'DROP SCHEMA "{schema}" CASCADE')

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


    def test_project_update_and_delete_are_owner_scoped(self):
        project = member_projects.create_project(self.member_a, {
            "title": "Original title",
            "description": "Original project description.",
        })
        updated = member_projects.update_project(self.member_a, project["project_id"], {
            "title": "Revised title",
            "tags": ["revised", "verified"],
        })
        self.assertEqual(updated["title"], "Revised title")
        self.assertEqual(updated["description"], "Original project description.")
        self.assertEqual(updated["tags"], ["revised", "verified"])
        self.assertIsNone(member_projects.update_project(
            self.member_b, project["project_id"], {"title": "Unauthorized"}
        ))
        self.assertIsNone(member_projects.delete_project(self.member_b, project["project_id"]))
        self.assertIsNotNone(member_projects.get_project(self.member_a, project["project_id"]))
        self.assertEqual(member_projects.delete_project(self.member_a, project["project_id"]),
                         project["project_id"])
        self.assertIsNone(member_projects.get_project(self.member_a, project["project_id"]))


if __name__ == "__main__":
    unittest.main()
