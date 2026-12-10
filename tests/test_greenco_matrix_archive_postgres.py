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
import customer_asset_rights as asset_rights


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
        asset_reader_password = secrets.token_urlsafe(24)
        cls.core_reader_url = (
            f"postgresql://greenco_matrix_reader:{core_reader_password}@{host}:{port}/{db_name}"
        )
        cls.archive_reader_url = (
            f"postgresql://greenco_matrix_archive_reader:{archive_reader_password}@{host}:{port}/{db_name}"
        )
        cls.asset_reader_url = (
            f"postgresql://greenco_asset_rights_reader:{asset_reader_password}@{host}:{port}/{db_name}"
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
            "GREENCO_CLONE_ASSET_RIGHTS_READONLY_DATABASE_URL": cls.asset_reader_url,
            "GREENCO_CLONE_ASSET_RIGHTS_MATRIX_ENABLED": "true",
            "GREENCO_CLONE_ASSET_RIGHTS_MATRIX_ISOLATED": "true",
            "GREENCO_CLONE_ARCHIVE_ROOT": cls.archive_dir.name,
            "GREENCO_CLONE_RESTORE_ROOT": cls.restore_dir.name,
        }
        cls.env_patch = patch.dict(os.environ, env, clear=False)
        cls.env_patch.start()
        cls.addClassCleanup(cls.env_patch.stop)

        matrix.ensure_schema()
        catalog.ensure_schema()
        coordinator_work_orders.initialize()
        asset_rights.apply_schema()

        # These are two distinct, non-owner reader roles. The core role retains
        # its exact nine-table grant; the archive role gets only those nine plus
        # the two archive registry tables.
        with database.connection() as conn:
            conn.execute("""
                DO $roles$ BEGIN
                  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='greenco_matrix_reader') THEN
                    CREATE ROLE greenco_matrix_reader LOGIN
                      NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
                  END IF;
                  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='greenco_matrix_archive_reader') THEN
                    CREATE ROLE greenco_matrix_archive_reader LOGIN
                      NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
                  END IF;
                  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='greenco_asset_rights_reader') THEN
                    CREATE ROLE greenco_asset_rights_reader LOGIN
                      NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
                  END IF;
                END $roles$;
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
            conn.execute(
                sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                    sql.Identifier("greenco_asset_rights_reader"), sql.Literal(asset_reader_password)
                )
            )
            conn.execute("GRANT CONNECT ON DATABASE " + db_name + " TO greenco_matrix_reader")
            conn.execute("GRANT CONNECT ON DATABASE " + db_name + " TO greenco_matrix_archive_reader")
            conn.execute("GRANT CONNECT ON DATABASE " + db_name + " TO greenco_asset_rights_reader")
            conn.execute("GRANT USAGE ON SCHEMA public TO greenco_matrix_reader")
            conn.execute("GRANT USAGE ON SCHEMA public TO greenco_matrix_archive_reader")
            conn.execute("GRANT USAGE ON SCHEMA public TO greenco_asset_rights_reader")
            core_tables = sorted(table for schema, table in database.MATRIX_READ_TABLES if schema == "public")
            archive_tables = sorted(table for schema, table in database.MATRIX_ARCHIVE_READ_TABLES if schema == "public")
            asset_tables = sorted(table for schema, table in database.MATRIX_ASSET_RIGHTS_READ_TABLES if schema == "public")
            conn.execute("GRANT SELECT ON TABLE " + ",".join("public." + name for name in core_tables) + " TO greenco_matrix_reader")
            conn.execute("GRANT SELECT ON TABLE " + ",".join("public." + name for name in archive_tables) + " TO greenco_matrix_archive_reader")
            conn.execute("GRANT SELECT ON TABLE " + ",".join("public." + name for name in asset_tables) + " TO greenco_asset_rights_reader")

    def test_librarian_retention_preview_is_read_only_and_non_destructive(self):
        fixture_ids = [str(uuid.uuid4()), str(uuid.uuid4())]
        with database.connection() as conn:
            conn.execute(
                """INSERT INTO knowledge_file_registry
                   (file_id,relative_path,file_name,file_kind,sha256,size_bytes,file_status,last_seen_at,metadata)
                   VALUES
                   (%s::uuid,%s,%s,'md',%s,120,'duplicate',NOW()-INTERVAL '365 days',%s::jsonb),
                   (%s::uuid,%s,%s,'md',%s,200,'quarantined',NOW()-INTERVAL '400 days',%s::jsonb)""",
                (fixture_ids[0], "knowledge/ci-duplicate.md", "ci-duplicate.md", "a" * 64,
                 json.dumps({"retention_class": "transient"}),
                 fixture_ids[1], "knowledge/ci-held.md", "ci-held.md", "b" * 64,
                 json.dumps({"legal_hold": True})),
            )
        result = catalog.preview_retention_candidates(older_than_days=30, limit=20)
        self.assertEqual(result["mode"], "read_only_dry_run")
        self.assertGreaterEqual(result["candidate_count"], 2)
        by_path = {item["relative_path"]: item for item in result["candidates"]}
        self.assertEqual(by_path["knowledge/ci-duplicate.md"]["classification"], "human_review_required")
        self.assertEqual(by_path["knowledge/ci-held.md"]["classification"], "protected_hold")
        self.assertFalse(result["deletion_authorized"])
        self.assertFalse(result["deletion_performed"])
        self.assertTrue(all(item["safe_to_delete"] is False for item in result["candidates"]))
        with database.connection() as conn:
            remaining = conn.execute(
                "SELECT COUNT(*) AS n FROM knowledge_file_registry WHERE file_id IN (%s::uuid,%s::uuid)",
                (fixture_ids[0], fixture_ids[1]),
            ).fetchone()["n"]
        self.assertEqual(remaining, 2)

    def test_customer_asset_rights_tenant_isolation_and_reader_boundary(self):
        tenant_a, tenant_b = str(uuid.uuid4()), str(uuid.uuid4())
        asset_id, evidence_id = str(uuid.uuid4()), str(uuid.uuid4())
        creator = "asset-creator-a"
        with database.connection() as conn:
            for tenant_id, label, principal in (
                (tenant_a, "Tenant A", creator),
                (tenant_b, "Tenant B", "tenant-b-user"),
            ):
                conn.execute(
                    """INSERT INTO customer_asset_identities
                       (tenant_id,identity_kind,display_label) VALUES (%s::uuid,'organization',%s)""",
                    (tenant_id, label),
                )
                conn.execute(
                    """INSERT INTO customer_asset_memberships
                       (tenant_id,principal_ref,membership_role,granted_by)
                       VALUES (%s::uuid,%s,'member','ci-owner')""",
                    (tenant_id, principal),
                )
            conn.execute(
                """INSERT INTO customer_created_assets
                   (asset_id,tenant_id,asset_type,title,created_by)
                   VALUES (%s::uuid,%s::uuid,'software','Tenant A asset',%s)""",
                (asset_id, tenant_a, creator),
            )
            conn.execute(
                """INSERT INTO customer_asset_rights_evidence
                   (evidence_id,tenant_id,evidence_type,evidence_ref,created_by)
                   VALUES (%s::uuid,%s::uuid,'creator_declaration','ci://evidence/creator-a','ci-owner')""",
                (evidence_id, tenant_a),
            )
            conn.execute(
                """INSERT INTO customer_asset_rights_evidence_reviews
                   (review_id,tenant_id,evidence_id,reviewer_ref,review_status,review_note)
                   VALUES (%s::uuid,%s::uuid,%s::uuid,'independent-reviewer','verified','Disposable CI fixture')""",
                (str(uuid.uuid4()), tenant_a, evidence_id),
            )
            conn.execute(
                """INSERT INTO customer_asset_party_rights
                   (right_id,tenant_id,asset_id,party_ref,right_role,scopes,evidence_id,created_by)
                   VALUES (%s::uuid,%s::uuid,%s::uuid,%s,'creator',ARRAY['read','edit']::text[],%s::uuid,'ci-owner')""",
                (str(uuid.uuid4()), tenant_a, asset_id, creator, evidence_id),
            )
            owner_ref, owner_evidence = "asset-legal-owner-a", str(uuid.uuid4())
            conn.execute(
                """INSERT INTO customer_asset_memberships
                   (tenant_id,principal_ref,membership_role,granted_by)
                   VALUES (%s::uuid,%s,'member','ci-owner')""",
                (tenant_a, owner_ref),
            )
            conn.execute(
                """INSERT INTO customer_asset_rights_evidence
                   (evidence_id,tenant_id,evidence_type,evidence_ref,created_by)
                   VALUES (%s::uuid,%s::uuid,'assignment','ci://evidence/legal-owner-a','ci-owner')""",
                (owner_evidence, tenant_a),
            )
            conn.execute(
                """INSERT INTO customer_asset_rights_evidence_reviews
                   (review_id,tenant_id,evidence_id,reviewer_ref,review_status,review_note)
                   VALUES (%s::uuid,%s::uuid,%s::uuid,'independent-reviewer','verified','Disposable CI owner evidence')""",
                (str(uuid.uuid4()), tenant_a, owner_evidence),
            )
            conn.execute(
                """INSERT INTO customer_asset_party_rights
                   (right_id,tenant_id,asset_id,party_ref,right_role,scopes,evidence_id,created_by)
                   VALUES (%s::uuid,%s::uuid,%s::uuid,%s,'legal_owner',
                           ARRAY['read','edit','manage_rights','index']::text[],%s::uuid,'ci-owner')""",
                (str(uuid.uuid4()), tenant_a, asset_id, owner_ref, owner_evidence),
            )

        self.assertTrue(database.matrix_asset_rights_read_only_enabled())
        with database.matrix_asset_rights_read_only_connection() as conn:
            visible = {
                (row["schema_name"], row["object_name"])
                for row in conn.execute(
                    """SELECT n.nspname AS schema_name,c.relname AS object_name
                       FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
                       WHERE c.relkind IN ('r','p','v','m','f','S')
                         AND n.nspname='public'
                         AND has_table_privilege(current_user,c.oid,'SELECT')"""
                ).fetchall()
            }
        self.assertEqual(visible, database.MATRIX_ASSET_RIGHTS_READ_TABLES)

        principal_a = asset_rights.AssetPrincipal(principal_ref=creator, tenant_id=tenant_a)
        self.assertTrue(asset_rights.authorize_asset_action(
            principal=principal_a, asset_id=asset_id, action="read"
        )["allowed"])
        self.assertTrue(asset_rights.authorize_asset_action(
            principal=principal_a, asset_id=asset_id, action="edit"
        )["allowed"])
        self.assertFalse(asset_rights.authorize_asset_action(
            principal=principal_a, asset_id=asset_id, action="manage_rights"
        )["allowed"])
        principal_b = asset_rights.AssetPrincipal(principal_ref="tenant-b-user", tenant_id=tenant_b)
        self.assertFalse(asset_rights.authorize_asset_action(
            principal=principal_b, asset_id=asset_id, action="read"
        )["allowed"])
        self.assertFalse(asset_rights.authorize_asset_action(
            principal=principal_a, asset_id=asset_id, action="transfer"
        )["allowed"])
        self.assertEqual(
            asset_rights.authorize_customer_asset_indexing(
                principal=principal_a, asset_id=asset_id
            )["decision"],
            "DENY",
        )
        owner_principal = asset_rights.AssetPrincipal(principal_ref=owner_ref, tenant_id=tenant_a)
        index_gate = asset_rights.authorize_customer_asset_indexing(
            principal=owner_principal, asset_id=asset_id
        )
        self.assertEqual(index_gate["decision"], "HUMAN_REVIEW_REQUIRED")
        self.assertFalse(index_gate["indexed"])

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
