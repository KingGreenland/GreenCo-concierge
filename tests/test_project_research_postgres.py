"""PostgreSQL acceptance tests for tenant-scoped project research sources."""
import unittest
import uuid
from unittest.mock import patch

import database
import member_projects
import project_research


SAMPLE_SOURCE = {
    "provider_id": "crossref",
    "external_id": "doi:10.1234/example",
    "title": "A Study of Modular Systems",
    "authors": ["Ada Lovelace", "Grace Hopper"],
    "publisher": "Example Journal",
    "published_at": "2025-04-03",
    "doi": "10.1234/example",
    "source_url": "https://doi.org/10.1234/example",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "license_name": "",
    "rights_status": "open_license",
    "abstract_excerpt": "A short untrusted abstract excerpt.",
    "citation_label": "Ada Lovelace et al. (2025). A Study of Modular Systems. DOI: 10.1234/example",
    "source_hash": "a" * 64,
    "retrieved_at": "2026-12-04T12:00:00+00:00",
}


@unittest.skipUnless(database.database_url(), "DATABASE_URL is not configured; run PostgreSQL integration CI")
class ProjectResearchPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with database.connection() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS member_accounts (member_id UUID PRIMARY KEY)")
        member_projects.initialize()
        project_research.initialize()

    def setUp(self):
        self.member_id = str(uuid.uuid4())
        self.other_member = str(uuid.uuid4())
        with database.connection() as conn:
            conn.execute("INSERT INTO member_accounts(member_id) VALUES (%s::uuid), (%s::uuid)",
                         (self.member_id, self.other_member))
        self.project = member_projects.create_project(self.member_id, {
            "title": "Research project", "description": "A project requiring scholarly references.",
            "category": "research",
        })

    def tearDown(self):
        with database.connection() as conn:
            conn.execute("DELETE FROM member_accounts WHERE member_id IN (%s::uuid, %s::uuid)",
                         (self.member_id, self.other_member))

    def test_search_sources_select_list_context_and_delete_are_tenant_scoped(self):
        with patch.object(project_research, "_acquire_provider_slot"), \
             patch.object(project_research.research_connectors, "search", return_value=[SAMPLE_SOURCE]):
            results = project_research.search_project_sources(
                self.member_id, self.project["project_id"], "crossref", "modular systems", 5
            )
        self.assertEqual(len(results), 1)
        source_id = results[0]["source_id"]
        self.assertEqual(results[0]["status"], "candidate")
        self.assertEqual(project_research.list_project_sources(
            self.other_member, self.project["project_id"]), None)
        self.assertFalse(project_research.select_project_source(
            self.other_member, self.project["project_id"], source_id, True
        ))
        self.assertTrue(project_research.select_project_source(
            self.member_id, self.project["project_id"], source_id, True
        ))
        context = project_research.selected_source_context(self.member_id, self.project["project_id"])
        self.assertEqual(len(context), 1)
        self.assertTrue(context[0]["untrusted_source_data"])
        self.assertEqual(context[0]["url"], SAMPLE_SOURCE["source_url"])

        with patch.object(project_research, "_acquire_provider_slot"), \
             patch.object(project_research.research_connectors, "search", return_value=[SAMPLE_SOURCE]):
            refreshed = project_research.search_project_sources(
                self.member_id, self.project["project_id"], "crossref", "modular systems", 5
            )
        self.assertEqual(refreshed[0]["source_id"], source_id)
        self.assertEqual(refreshed[0]["status"], "selected")
        self.assertTrue(project_research.delete_project_source(
            self.member_id, self.project["project_id"], source_id
        ))
        self.assertEqual(project_research.list_project_sources(
            self.member_id, self.project["project_id"]), [])

    def test_provider_throttle_is_shared_and_returns_retry_after(self):
        project_research.initialize()
        with database.connection() as conn:
            conn.execute("""
                INSERT INTO research_provider_throttle(provider_id, last_requested_at, in_flight, lease_expires_at)
                VALUES ('arxiv', NOW(), TRUE, NOW() + INTERVAL '15 seconds')
                ON CONFLICT(provider_id) DO UPDATE SET last_requested_at=NOW(), in_flight=TRUE, lease_expires_at=NOW() + INTERVAL '15 seconds'
            """)
        with self.assertRaises(project_research.ResearchRateLimit) as raised:
            project_research._acquire_provider_slot("arxiv")
        self.assertGreaterEqual(raised.exception.retry_after, 1)

    def test_unknown_provider_is_rejected_before_network_call(self):
        with self.assertRaises(ValueError):
            project_research.search_project_sources(
                self.member_id, self.project["project_id"], "random", "some query", 5
            )


if __name__ == "__main__":
    unittest.main()
