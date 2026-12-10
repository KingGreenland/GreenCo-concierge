"""Disposable PostgreSQL integration tests for the Matrix archive lifecycle."""
import json
import os
import secrets
import tempfile
import unittest
import uuid
from urllib.parse import urlsplit
from unittest.mock import patch

from psycopg import sql

import coordinator_work_orders
import database
import greenco_knowledge_catalog as catalog
import greenco_knowledge_matrix as matrix
import greenco_matrix_archive as archive


class MatrixArchivePostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw_url = database.database_url()
        if not raw_url:
            raise unittest.SkipTest("requires disposable PostgreSQL")
        parsed = urlsplit(raw_url)
        db_name = parsed.path.lstrip("/")
        host = parsed.hostname
        port = parsed.port or 5432
        core_reader_password = secrets.token_urlsafe(24)
        archive_reader_password = secrets.token_urlsafe(24)
        cls.core_reader_url = (
            f"postgresql://greenco_matrix_reader:{core_reader_password}@{host}:{port}/{db_name}"
        )
        cls.archive_reader_url = (
            f"postgresql://greenco_matrix_archive_reader:{archive_reader_password}@{host}:{port}/{db_name}"
        )
        cls.archive_dir = tempfile.TemporaryDirectory(prefix="greenco-matrix-archive-ci-")
        cls.restore_dir = tempfile.TemporaryDirectory(prefix="greenco-matrix-restore-ci-")
        cls.addClassCleanup(cls.archive_dir.cleanup)
        cls.addClassCleanup(cls.restore_dir.cleanup)
        env = {
            "RENDER_SERVICE_ID": database.CLONE_SERVICE_ID,
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": db_name,
            "GREENCO_CLONE_DATABASE_HOST": host,
            "GREENCO_CLONE_INTERNAL_TEST_OWNER_APPROVED": "true",
            "GREENCO_CLONE_MATRIX_ENABLED": "true",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
            "GREENCO_CLONE_MATRIX_READONLY_DATABASE_URL": cls.core_reader_url,
            "GREENCO_CLONE_MATRIX_ARCHIVE_READONLY_DATABASE_URL": cls.archive_reader_url,
            "GREENCO_CLONE_ARCHIVE_ROOT": cls.archive_dir.name,
            "GREENCO_CLONE_RESTORE_ROOT": cls.restore_dir.name,
        }
        cls.env_patch = patch.dict(os.environ, env, clear=False)
        cls.env_patch.start()
        cls.addClassCleanup(cls.env_patch.stop)

        matrix.ensure_schema()
        catalog.ensure_schema()
        coordinator_work_orders.initialize()

        # These are two distinct, non-owner reader roles. The core role retains
        # its exact nine-table grant; the archive role gets only those nine plus
        # the two archive registry tables.
        with database.connection() as conn:
            conn.execute("""
                DO $$ BEGIN
                  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='greenco_matrix_reader') THEN
                    CREATE ROLE greenco_matrix_reader LOGIN
                      NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
                  END IF;
                  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='greenco_matrix_archive_reader') THEN
                    CREATE ROLE greenco_matrix_archive_reader LOGIN
                      NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
                  END IF;
                END $$;
            """)
            conn.execute(
                sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                    sql.Identifier("greenco_matrix_reader"), sql.Literal(core_reader_password)
                )
            )
            conn.execute(
                sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                    sql.Identifier("greenco_matrix_archive_reader"), sql.Literal(archive_reader_password)
                )
            )
            conn.execute("GRANT CONNECT ON DATABASE " + db_name + " TO greenco_matrix_reader")
            conn.execute("GRANT CONNECT ON DATABASE " + db_name + " TO greenco_matrix_archive_reader")
            conn.execute("GRANT USAGE ON SCHEMA public TO greenco_matrix_reader")
            conn.execute("GRANT USAGE ON SCHEMA public TO greenco_matrix_archive_reader")
            core_tables = sorted(table for schema, table in database.MATRIX_READ_TABLES if schema == "public")
            archive_tables = sorted(table for schema, table in database.MATRIX_ARCHIVE_READ_TABLES if schema == "public")
            conn.execute("GRANT SELECT ON TABLE " + ",".join("public." + name for name in core_tables) + " TO greenco_matrix_reader")
            conn.execute("GRANT SELECT ON TABLE " + ",".join("public." + name for name in archive_tables) + " TO greenco_matrix_archive_reader")

    def test_matrix_archive_pack_retrieve_restore_and_storage_report(self):
        # Prove the original nine-table reader still works independently from
        # the separate eleven-table archive reader.
        self.assertTrue(matrix.verify_schema(read_only=True)["ready"])
        self.assertTrue(catalog.verify_catalog_schema()["ready"])
        source_key = "matrix-archive-ci-" + str(uuid.uuid4())
        source = matrix.register_source(
            canonical_url="greenco://clone/library/" + source_key + ".md",
            title="Matrix Archive CI Fixture",
            publisher="GreenCo disposable CI",
            source_type="clone_internal_library",
            authority_level="primary",
            version_label="ci-" + str(uuid.uuid4()),
            license_status="internal",
            review_status="approved",
        )
        content = (
            "This disposable Matrix archive fixture verifies approved knowledge storage. "
            "The complete document body and its chunk records must be preserved, authenticated, "
            "retrievable by immutable version, and restorable without deleting the live Matrix rows. "
        ) * 12
        ingested = matrix.ingest_document(
            source["source_id"], content, title="Matrix Archive CI Fixture",
            metadata={"fixture": "disposable-postgres", "no_customer_data": True},
        )
        work_order_id = str(uuid.uuid4())
        with database.connection() as conn:
            conn.execute(
                """INSERT INTO concierge_work_orders
                   (work_order_id,idempotency_key,source,domain,objective,service_scope,requires_approval)
                   VALUES (%s::uuid,%s,'administrator','knowledge','Approve disposable Matrix archive test','clone',TRUE)""",
                (work_order_id, "matrix-archive-ci:" + work_order_id),
            )
            conn.execute(
                """INSERT INTO concierge_work_order_approval_audit
                   (work_order_id,approved_by,action,approval_note)
                   VALUES (%s::uuid,'ci-owner','approved','Disposable PostgreSQL archive integration test')""",
                (work_order_id,),
            )

        key = b"M" * 32
        created = archive.create_approved_archive(
            approved_by="ci-owner", approval_ref=work_order_id,
            key_provider=lambda: (key, "ci-managed-key-ref"), limit=10,
            document_ids=[ingested["document_id"]],
        )
        self.assertTrue(created["verified"])
        self.assertEqual(created["member_count"], 1)
        self.assertTrue(created["source_files_preserved"])
        self.assertFalse(created["deletion_performed"])

        package = archive.retrieve_document_version(
            document_id=ingested["document_id"], version_id=ingested["content_sha256"],
            key_provider=lambda key_ref: key,
        )
        self.assertEqual(package["document"]["content_text"], content)
        self.assertEqual(package["document"]["content_sha256"], ingested["content_sha256"])
        self.assertTrue(package["chunks"])

        preview = archive.preview_archive_candidates(
            limit=10, document_ids=[ingested["document_id"]]
        )
        self.assertEqual(preview["candidate_count"], 0)
        storage = archive.storage_report()
        self.assertGreaterEqual(storage["archive_count"], 1)
        self.assertGreater(storage["matrix_text_bytes"], 0)
        self.assertFalse(storage["matrix_rows_compacted"])

        restored = archive.restore_archive_to_new_directory(
            archive_id=created["archive_id"], approved_by="ci-owner",
            approval_ref=work_order_id, key_provider=lambda key_ref: key,
        )
        self.assertTrue(restored["verified"])
        self.assertEqual(restored["member_count"], 1)
        self.assertTrue(os.path.isdir(restored["restore_directory"]))
        restored_members = list(__import__("pathlib").Path(restored["restore_directory"]).rglob("*.json"))
        self.assertEqual(len(restored_members), 1)
        restored_package = json.loads(restored_members[0].read_text(encoding="utf-8"))
        self.assertEqual(restored_package["document"]["content_text"], content)

        # Archiving is a copy-only phase: the authoritative searchable rows remain intact.
        with database.connection() as conn:
            live = conn.execute(
                "SELECT content_text FROM knowledge_documents WHERE document_id=%s::uuid",
                (ingested["document_id"],),
            ).fetchone()
            chunks = conn.execute(
                "SELECT COUNT(*) AS n FROM knowledge_chunks WHERE document_id=%s::uuid",
                (ingested["document_id"],),
            ).fetchone()["n"]
        self.assertEqual(live["content_text"], content)
        self.assertGreater(chunks, 0)


if __name__ == "__main__":
    unittest.main()
