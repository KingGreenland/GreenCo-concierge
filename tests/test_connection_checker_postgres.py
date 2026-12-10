"""Disposable-PostgreSQL lifecycle tests for the Librarian-controlled Connection Checker store."""
import os
import unittest
import uuid
from urllib.parse import urlparse
from unittest.mock import patch

import connection_checker_store as checker
import connection_checker_fetch as fetch
import greenco_knowledge_matrix as matrix
import librarian_connection_checker as librarian
import database


class ConnectionCheckerPostgresLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # This suite is run only by the GitHub Actions disposable PostgreSQL service.
        if not database.database_url():
            raise unittest.SkipTest("requires disposable PostgreSQL")
        with database.connection() as conn:
            for statement in checker.DDL:
                conn.execute(statement)
        # Schema creation is permitted only in this disposable CI database,
        # under the isolated Clone service identity expected by Matrix.
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"}, clear=False):
            matrix.ensure_schema()

    def test_librarian_registration_then_seal_auto_closes_and_audits(self):
        actor = "greenco-librarian"
        session = checker.activate(actor, "CI acceptance: bounded Librarian research batch")
        sid = session["session_id"]

        requested = checker.request_download(
            sid, actor, "https://example.org/green-co-reference"
        )
        transfer = requested["transfers"][0]["transfer_id"]
        checker.update_transfer(sid, transfer, actor, "start")

        # Seal stops new requests but deliberately allows this in-flight transfer
        # to finish and use the intended transferring -> registered transition.
        sealed = checker.seal(sid, actor)
        self.assertTrue(sealed["sealed"])
        self.assertEqual(sealed["status"], "active")

        content = b"CI-only reviewed Librarian registration evidence"
        completed = checker.update_transfer(
            sid, transfer, actor, "complete",
            content=content, registration_ref="matrix:ci-test:" + str(uuid.uuid4()),
        )
        self.assertEqual(completed["transfers"][0]["status"], "registered")
        self.assertEqual(completed["transfers"][0]["bytes_received"], len(content))
        self.assertEqual(completed["status"], "closed")
        self.assertEqual(completed["close_reason"], "batch_drained")

        with database.connection() as conn:
            events = conn.execute(
                "SELECT event_type,actor FROM connection_checker_events "
                "WHERE session_id=%s ORDER BY event_id",
                (sid,),
            ).fetchall()
        event_types = [row["event_type"] for row in events]
        self.assertEqual(events[0]["actor"], actor)
        self.assertIn("activated", event_types)
        self.assertIn("download_requested", event_types)
        self.assertIn("download_started", event_types)
        self.assertIn("download_registered", event_types)
        self.assertIn("batch_sealed", event_types)
        self.assertIn("session_auto_closed", event_types)

    def test_sealed_session_waits_for_pending_transfer_and_rejects_manual_close(self):
        actor = "greenco-librarian"
        sid = checker.activate(actor, "CI acceptance: pending transfer close guard")["session_id"]
        transfer = checker.request_download(
            sid, actor, "https://example.org/pending-reference"
        )["transfers"][0]["transfer_id"]
        checker.seal(sid, actor)

        with self.assertRaisesRegex(checker.CheckerError, "transfers are pending"):
            checker.close(sid, "emergency-admin")
        self.assertEqual(checker.status(sid)["status"], "active")

        failed = checker.update_transfer(
            sid, transfer, actor, "fail", error_code="ci_test_cancelled"
        )
        self.assertEqual(failed["status"], "closed")
        self.assertEqual(failed["close_reason"], "batch_drained")


    def test_full_librarian_batch_registers_matrix_content_and_closes_checker(self):
        raw_url = database.database_url()
        parsed = urlparse(raw_url)
        env = {
            "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": parsed.path.lstrip("/"),
            "GREENCO_CLONE_DATABASE_HOST": parsed.hostname,
            "GREENCO_CLONE_DATABASE_SERVICE_ID": "ci-disposable-postgres",
        }
        body = b"librarian lifecycle acceptance staged source pending rights review"
        digest = __import__("hashlib").sha256(body).hexdigest()
        quarantine_id = str(uuid.uuid4())
        original_url = "https://example.org/ci-librarian-" + str(uuid.uuid4())
        source_title = "CI Librarian Lifecycle " + str(uuid.uuid4())

        def stage(session_id, transfer_id, actor):
            checker.update_transfer(session_id, transfer_id, actor, "start")
            with database.connection() as conn:
                conn.execute(
                    """INSERT INTO connection_checker_quarantine
                    (quarantine_id,session_id,transfer_id,requested_url,final_url,
                     content_type,byte_count,sha256,content,review_status)
                    VALUES(%s,%s,%s,%s,%s,'text/plain',%s,%s,%s,'pending')""",
                    (quarantine_id,session_id,transfer_id,original_url,original_url,
                     len(body),digest,body),
                )
            return {
                "quarantine_id": quarantine_id, "transfer_id": transfer_id,
                "final_url": original_url, "content": body, "sha256": digest,
                "content_type": "text/plain",
            }

        with patch.dict(os.environ, env, clear=False), \
             patch.object(fetch, "require_malware_scanner", return_value={"ready": True}), \
             patch.object(fetch, "fetch_to_librarian_staging", side_effect=stage), \
             patch.object(fetch, "clamd_scanner", return_value=True):
            result = librarian.run_bounded_batch(
                objective="Verify Librarian-to-Matrix registration on disposable PostgreSQL",
                candidates=[{
                    "url": original_url, "title": source_title,
                    "publisher": "GreenCo CI", "authority_level": "primary",
                    "license_status": "link_only",
                    "rights_evidence": "CI fixture: source provenance queued for human rights review",
                    "version_label": str(uuid.uuid4()),
                }],
            )

        self.assertTrue(result["verified"], result)
        self.assertEqual(result["registered_count"], 1)
        self.assertEqual(result["session"]["status"], "closed")
        self.assertEqual(result["session"]["transfers"][0]["status"], "registered")
        self.assertIsNone(result["results"][0]["document_id"])

        with database.connection() as conn:
            quarantine = conn.execute(
                "SELECT review_status,sha256 FROM connection_checker_quarantine WHERE quarantine_id=%s",
                (quarantine_id,),
            ).fetchone()
            source = conn.execute(
                "SELECT review_status,license_status FROM knowledge_sources WHERE canonical_url=%s",
                (original_url,),
            ).fetchone()
            document_count = conn.execute(
                "SELECT COUNT(*) AS n FROM knowledge_documents WHERE source_id=%s::uuid",
                (result["results"][0]["source_id"],),
            ).fetchone()["n"]
        self.assertEqual(quarantine["review_status"], "approved")
        self.assertEqual(quarantine["sha256"], digest)
        self.assertEqual(source["review_status"], "pending")
        self.assertEqual(source["license_status"], "link_only")
        self.assertEqual(document_count, 0)

    def test_real_outbound_https_fetch_registers_link_only_source_and_closes_gate(self):
        raw_url = database.database_url()
        parsed = urlparse(raw_url)
        env = {
            "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": parsed.path.lstrip("/"),
            "GREENCO_CLONE_DATABASE_HOST": parsed.hostname,
            "GREENCO_CLONE_DATABASE_SERVICE_ID": "ci-disposable-postgres",
        }
        source_url = "https://example.org/?greenco-checker=" + str(uuid.uuid4())
        with patch.dict(os.environ, env, clear=False), \
             patch.object(fetch, "require_malware_scanner", return_value={"ready": True}), \
             patch.object(fetch, "clamd_scanner", return_value=True):
            result = librarian.run_bounded_batch(
                objective="Verify real outbound HTTPS through Librarian-controlled gate",
                candidates=[{
                    "url": source_url,
                    "title": "IANA Example Domain",
                    "publisher": "Internet Assigned Numbers Authority",
                    "authority_level": "primary",
                    "source_type": "documentation_fixture",
                    "license_status": "link_only",
                    "source_provenance": "IANA example domain reserved for documentation; link-only CI test fixture",
                    "version_label": str(uuid.uuid4()),
                }],
            )
        self.assertTrue(result["verified"], result)
        self.assertEqual(result["registered_count"], 1)
        self.assertEqual(result["session"]["status"], "closed")
        self.assertEqual(result["session"]["transfers"][0]["status"], "registered")
        self.assertEqual(result["results"][0]["review_status"], "pending")
        self.assertTrue(result["results"][0]["quarantine_id"])
        with database.connection() as conn:
            row = conn.execute(
                "SELECT review_status,byte_count FROM connection_checker_quarantine WHERE quarantine_id=%s",
                (result["results"][0]["quarantine_id"],),
            ).fetchone()
        self.assertEqual(row["review_status"], "approved")
        self.assertGreater(row["byte_count"], 0)

    def test_runtime_schema_creation_remains_disabled(self):
        with self.assertRaisesRegex(checker.CheckerError, "Runtime schema creation is disabled"):
            checker.initialize()


if __name__ == "__main__":
    unittest.main()
