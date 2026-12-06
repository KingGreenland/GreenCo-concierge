"""Disposable-PostgreSQL acceptance tests for the GreenCo knowledge matrix.

These tests run only against the CI workflow's ephemeral PostgreSQL service.
They do not connect to Render or any production database.
"""
import unittest
import uuid
from pathlib import Path

import database
import greenco_knowledge_bootstrap as bootstrap
import greenco_knowledge_catalog as catalog
import greenco_knowledge_matrix as matrix


class KnowledgeMatrixPostgresAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not database.database_url():
            raise unittest.SkipTest("Disposable PostgreSQL DATABASE_URL is required.")
        matrix._SCHEMA_READY = None
        matrix.ensure_schema()

    def _source(self, *, license_status="internal", review_status="approved"):
        marker = uuid.uuid4().hex
        return matrix.register_source(
            canonical_url=f"https://greenco-test.invalid/acceptance/{marker}",
            title="GreenCo disposable acceptance source",
            publisher="GreenCo test harness",
            source_type="internal_repository",
            authority_level="official_guidance",
            jurisdiction_code="GLOBAL",
            version_label=marker,
            license_status=license_status,
            review_status=review_status,
            metadata={"test_fixture": True, "content_stored": False},
        )

    def test_web_design_guide_ingests_and_retrieves_with_provenance(self):
        guide_path = (
            Path(__file__).resolve().parents[1]
            / "knowledge"
            / "developer"
            / "secure-web-design-and-modern-ui.md"
        )
        content = guide_path.read_text(encoding="utf-8")
        marker = uuid.uuid4().hex
        canonical_url = f"https://greenco-test.invalid/knowledge/web-design/{marker}"
        source = matrix.register_source(
            canonical_url=canonical_url,
            title="GreenCo Web Design and Accessibility Curriculum",
            publisher="GreenCo Global",
            source_type="internal_repository",
            authority_level="official_guidance",
            jurisdiction_code="GLOBAL",
            version_label=marker,
            license_status="internal",
            review_status="approved",
            metadata={"repository_path": "knowledge/developer/secure-web-design-and-modern-ui.md"},
        )
        ingested = matrix.ingest_document(
            source["source_id"],
            content,
            title="Secure Website Creation and Modern Web Design",
            metadata={"subject": "web_design", "test_fixture": True},
        )
        with database.connection() as conn:
            conn.execute(
                """INSERT INTO knowledge_source_topics(source_id,topic_key,confidence)
                   VALUES(%s::uuid,'web_design',1.0)
                   ON CONFLICT(source_id,topic_key) DO NOTHING""",
                (source["source_id"],),
            )

        results = matrix.search(
            "responsive semantic HTML WCAG keyboard accessibility performance",
            limit=5,
        )
        matching = [item for item in results if item["source"] == canonical_url]
        self.assertTrue(matching, "Web design guide was not found through PostgreSQL full-text retrieval.")
        self.assertGreater(ingested["chunks_added"], 0)
        self.assertTrue(ingested["content_sha256"])
        self.assertEqual(matching[0]["publisher"], "GreenCo Global")
        self.assertEqual(matching[0]["authority_level"], "official_guidance")
        self.assertEqual(matching[0]["jurisdiction_code"], "GLOBAL")
        self.assertIn("source_id", matching[0])
        self.assertIn("chunk_id", matching[0])


    def test_reingestion_returns_verified_reuse_counts_without_duplicate_chunks(self):
        source = self._source()
        body = "A durable knowledge record with a stable content hash and repeatable chunk boundaries. " * 80
        first = matrix.ingest_document(source["source_id"], body, title="Idempotency check")
        second = matrix.ingest_document(source["source_id"], body, title="Idempotency check")
        self.assertTrue(first["verified"])
        self.assertTrue(first["document_created"])
        self.assertGreater(first["chunks_added"], 0)
        self.assertTrue(second["verified"])
        self.assertTrue(second["document_reused"])
        self.assertEqual(second["chunks_added"], 0)
        self.assertEqual(second["chunks_reused"], second["chunks_seen"])
        self.assertEqual(first["document_id"], second["document_id"])
        with database.connection() as conn:
            count = conn.execute(
                "SELECT COUNT(*) AS n FROM knowledge_chunks WHERE document_id=%s::uuid",
                (first["document_id"],),
            ).fetchone()["n"]
        self.assertEqual(count, first["chunks_seen"])


    def test_duplicate_audit_finds_identical_documents_across_sources_without_deleting(self):
        marker = uuid.uuid4().hex
        body = f"Exact duplicate audit fixture {marker}. " * 100
        first_source = self._source()
        second_source = self._source()
        first = matrix.ingest_document(first_source["source_id"], body, title="Duplicate audit fixture")
        second = matrix.ingest_document(second_source["source_id"], body, title="Duplicate audit fixture")
        self.assertNotEqual(first["document_id"], second["document_id"])
        report = catalog.maintenance_report()
        self.assertGreaterEqual(report["counts"]["exact_duplicate_document_groups"], 1)
        self.assertGreaterEqual(report["counts"]["exact_duplicate_document_records"], 1)
        self.assertGreaterEqual(report["counts"]["exact_duplicate_chunk_groups"], 1)
        self.assertTrue(any(item["content_sha256"] == first["content_sha256"]
                            for item in report["exact_duplicate_document_candidates"]))
        with database.connection() as conn:
            stored = conn.execute(
                "SELECT COUNT(*) AS n FROM knowledge_documents WHERE content_sha256=%s",
                (first["content_sha256"],),
            ).fetchone()["n"]
        self.assertEqual(stored, 2)


    def test_duplicate_cleanup_requires_full_comparison_and_explicit_delete(self):
        import hashlib
        import tempfile

        root = catalog.MANAGED_ROOTS[0]
        root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="duplicate-acceptance-", dir=root) as directory:
            folder = Path(directory)
            canonical_path = folder / "canonical.md"
            duplicate_path = folder / "duplicate.md"
            body = b"Disposable duplicate cleanup acceptance fixture.\n" * 20
            canonical_path.write_bytes(body)
            duplicate_path.write_bytes(body)
            digest = hashlib.sha256(body).hexdigest()
            canonical_id = str(uuid.uuid4())
            duplicate_id = str(uuid.uuid4())
            canonical_rel = canonical_path.relative_to(catalog.ROOT).as_posix()
            duplicate_rel = duplicate_path.relative_to(catalog.ROOT).as_posix()
            with database.connection() as conn:
                conn.execute(
                    """INSERT INTO knowledge_file_registry
                       (file_id,relative_path,file_name,file_kind,sha256,size_bytes,file_status)
                       VALUES(%s::uuid,%s,%s,'md',%s,%s,'indexed')""",
                    (canonical_id, canonical_rel, canonical_path.name, digest, len(body)),
                )
                conn.execute(
                    """INSERT INTO knowledge_file_registry
                       (file_id,relative_path,file_name,file_kind,sha256,size_bytes,file_status,duplicate_of)
                       VALUES(%s::uuid,%s,%s,'md',%s,%s,'duplicate',%s::uuid)""",
                    (duplicate_id, duplicate_rel, duplicate_path.name, digest, len(body), canonical_id),
                )
            try:
                comparison_only = catalog.cleanup_verified_duplicate_files(delete_verified=False)
                self.assertGreaterEqual(comparison_only["verified_duplicates"], 1)
                self.assertEqual(comparison_only["deleted_files"], 0)
                self.assertTrue(canonical_path.is_file())
                self.assertTrue(duplicate_path.is_file())

                deleted = catalog.cleanup_verified_duplicate_files(delete_verified=True)
                self.assertGreaterEqual(deleted["deleted_files"], 1)
                self.assertTrue(canonical_path.is_file())
                self.assertFalse(duplicate_path.exists())
                with database.connection() as conn:
                    row = conn.execute(
                        "SELECT metadata->>'verified_duplicate_deleted' AS deleted "
                        "FROM knowledge_file_registry WHERE file_id=%s::uuid",
                        (duplicate_id,),
                    ).fetchone()
                self.assertEqual(row["deleted"], "true")
            finally:
                with database.connection() as conn:
                    conn.execute(
                        "DELETE FROM knowledge_file_registry WHERE file_id IN (%s::uuid,%s::uuid)",
                        (canonical_id, duplicate_id),
                    )

    def test_agent_workspace_notes_are_staged_for_review_and_secrets_quarantined(self):
        import uuid
        safe_id = str(uuid.uuid4())
        workspace_id = str(uuid.uuid4())
        safe = matrix.stage_agent_note(
            note_id=safe_id, ai_id="greenco-librarian", workspace_id=workspace_id,
            note_type="progress", note_text="Completed a source review and recorded provenance.",
            evidence={"source_count": 3},
        )
        self.assertTrue(safe["verified"])
        self.assertEqual(safe["status"], "pending_review")
        self.assertFalse(safe["searchable"])

        secret_id = str(uuid.uuid4())
        secret = matrix.stage_agent_note(
            note_id=secret_id, ai_id="greenco-librarian", workspace_id=workspace_id,
            note_type="observation", note_text="Temporary credential: sk_live_1234567890abcdefghijkl",
            evidence={"detail": "private"},
        )
        self.assertTrue(secret["verified"])
        self.assertEqual(secret["status"], "quarantined")
        self.assertFalse(secret["searchable"])
        with database.connection() as conn:
            stored_safe = conn.execute(
                "SELECT note_text,status FROM knowledge_agent_note_staging WHERE note_id=%s::uuid",
                (safe_id,),
            ).fetchone()
            stored_secret = conn.execute(
                "SELECT note_text,evidence,status FROM knowledge_agent_note_staging WHERE note_id=%s::uuid",
                (secret_id,),
            ).fetchone()
        self.assertIn("source review", stored_safe["note_text"])
        self.assertEqual(stored_safe["status"], "pending_review")
        self.assertIsNone(stored_secret["note_text"])
        self.assertEqual(stored_secret["status"], "quarantined")
        self.assertEqual(stored_secret["evidence"]["quarantine_reason"], "potential_secret_detected")

    def test_link_only_source_cannot_store_document_body(self):
        source = self._source(license_status="link_only", review_status="approved")
        with self.assertRaises(matrix.KnowledgeMatrixError):
            matrix.ingest_document(source["source_id"], "This body must not be stored.")

    def test_pending_source_cannot_be_ingested(self):
        source = self._source(license_status="internal", review_status="pending")
        with self.assertRaises(matrix.KnowledgeMatrixError):
            matrix.ingest_document(source["source_id"], "This source is not approved.")

    def test_external_manifest_registers_metadata_without_copying_source_bodies(self):
        manifest = bootstrap.load_external_source_manifest()
        report = bootstrap.register_external_source_metadata(matrix)
        self.assertEqual(report["sources_seen"], len(manifest))
        self.assertEqual(report["sources_registered"], len(manifest))
        self.assertEqual(report["errors"], [])

        for item in manifest:
            with database.connection() as conn:
                source = conn.execute(
                    """SELECT source_id::text AS source_id,license_status,review_status,
                              metadata->>'content_stored' AS content_stored
                       FROM knowledge_sources
                       WHERE canonical_url=%s AND version_label=%s""",
                    (item["canonical_url"], item["version_label"]),
                ).fetchone()
                self.assertIsNotNone(source, item["canonical_url"])
                self.assertEqual(source["license_status"], "link_only")
                self.assertEqual(source["review_status"], "pending")
                self.assertEqual(source["content_stored"], "false")
                documents = conn.execute(
                    "SELECT COUNT(*)::int AS count FROM knowledge_documents WHERE source_id=%s::uuid",
                    (source["source_id"],),
                ).fetchone()
                self.assertEqual(documents["count"], 0, item["canonical_url"])


    def test_repository_knowledge_tree_ingests_with_hash_chunk_and_retrieval_receipts(self):
        import hashlib

        knowledge_root = matrix.KNOWLEDGE_DIR.parent
        supported_suffixes = {".md", ".txt", ".rst", ".yaml", ".yml", ".json"}
        expected = {
            path.relative_to(matrix.ROOT).as_posix(): path.read_text(encoding="utf-8")
            for path in sorted(knowledge_root.rglob("*"))
            if path.is_file() and path.suffix.lower() in supported_suffixes
        }
        self.assertTrue(expected, "The repository knowledge tree must contain supported source files.")

        report = matrix.index_local_library()
        self.assertTrue(report["complete"], report["errors"])
        self.assertEqual(report["documents_seen"], len(expected))
        self.assertEqual(report["documents_verified"], len(expected))
        self.assertEqual(report["documents_added"], len(expected))
        self.assertEqual(report["documents_reused"], 0)
        self.assertEqual(report["chunks_added"], report["chunks_seen"])
        self.assertEqual(report["chunks_reused"], 0)
        self.assertEqual(report["errors"], [])

        with database.connection() as conn:
            rows = conn.execute(
                """
                SELECT d.content_sha256,d.content_chars,
                       d.metadata->>'repository_path' AS repository_path,
                       COUNT(k.chunk_id)::int AS chunk_count,
                       s.license_status,s.review_status
                FROM knowledge_documents d
                JOIN knowledge_sources s ON s.source_id=d.source_id
                LEFT JOIN knowledge_chunks k ON k.document_id=d.document_id
                WHERE s.canonical_url LIKE
                      'https://github.com/KingGreenland/GreenCo-concierge/blob/%/knowledge/%'
                  AND d.metadata->>'repository_path' IS NOT NULL
                GROUP BY d.document_id,d.content_sha256,d.content_chars,d.metadata,
                         s.license_status,s.review_status
                """
            ).fetchall()

        stored = {row["repository_path"]: row for row in rows}
        self.assertEqual(set(stored), set(expected))
        for relative_path, content in expected.items():
            row = stored[relative_path]
            self.assertEqual(row["content_sha256"], hashlib.sha256(content.encode("utf-8")).hexdigest())
            self.assertEqual(row["content_chars"], len(content))
            self.assertGreater(row["chunk_count"], 0, relative_path)
            self.assertEqual(row["license_status"], "internal")
            self.assertEqual(row["review_status"], "approved")

        results = matrix.search("Clifton Allegheny County", limit=10)
        self.assertTrue(
            any(item["source"].endswith(
                "/knowledge/projects/legal-research/pennsylvania-property-tax-constitutional-research-2026-10-31.md"
            ) for item in results),
            "The recovered Pennsylvania research document was not retrievable from the disposable Matrix.",
        )

    def test_software_engineering_guide_ingests_and_retrieves_with_provenance(self):
        guide_path = (
            Path(__file__).resolve().parents[1]
            / "knowledge"
            / "developer"
            / "software-engineering-and-programming-comprehensive.md"
        )
        content = guide_path.read_text(encoding="utf-8")
        marker = uuid.uuid4().hex
        canonical_url = f"https://greenco-test.invalid/knowledge/software-engineering/{marker}"
        source = matrix.register_source(
            canonical_url=canonical_url,
            title="GreenCo Software Engineering and Programming Curriculum",
            publisher="GreenCo Global",
            source_type="internal_repository",
            authority_level="official_guidance",
            jurisdiction_code="GLOBAL",
            version_label=marker,
            license_status="internal",
            review_status="approved",
            metadata={"repository_path": "knowledge/developer/software-engineering-and-programming-comprehensive.md"},
        )
        ingested = matrix.ingest_document(
            source["source_id"],
            content,
            title="Software Engineering and Programming — Comprehensive Reference",
            metadata={"subject": "software_engineering", "test_fixture": True},
        )
        with database.connection() as conn:
            conn.execute(
                """INSERT INTO knowledge_source_topics(source_id,topic_key,confidence)
                   VALUES(%s::uuid,'software_engineering',1.0)
                   ON CONFLICT(source_id,topic_key) DO NOTHING""",
                (source["source_id"],),
            )
        # PostgreSQL plainto_tsquery ANDs terms within a single indexed chunk;
        # keep this query to a term guaranteed to occur in the guide's Python section.
        results = matrix.search("Python", limit=5)
        matching = [item for item in results if item["source"] == canonical_url]
        self.assertTrue(matching, "Software engineering guide was not found through PostgreSQL full-text retrieval.")
        self.assertGreater(ingested["chunks_added"], 0)
        self.assertEqual(matching[0]["publisher"], "GreenCo Global")
        self.assertEqual(matching[0]["jurisdiction_code"], "GLOBAL")


if __name__ == "__main__":
    unittest.main()
