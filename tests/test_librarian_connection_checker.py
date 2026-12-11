import os
import unittest
from unittest.mock import Mock, patch

import librarian_connection_checker as librarian


class LibrarianConnectionCheckerTests(unittest.TestCase):
    def candidate(self, **overrides):
        item = {
            "url": "https://example.org/reference",
            "title": "Example Reference",
            "publisher": "Example Publisher",
            "authority_level": "official_guidance",
            "license_status": "link_only",
            "rights_evidence": "public-domain: source notice and jurisdiction review",
        }
        item.update(overrides)
        return item

    def test_isolation_gate_fails_before_any_database_access(self):
        with patch.dict(os.environ, {}, clear=True), \
             patch.object(librarian.database, "database_url") as database_url:
            with self.assertRaisesRegex(librarian.LibrarianCheckerError, "isolation_not_attested"):
                librarian.verify_clone_database_isolation()
        database_url.assert_not_called()

    def test_isolation_attestation_matches_clone_database_url(self):
        env = {
            "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_test",
            "GREENCO_CLONE_DATABASE_HOST": "postgres",
            "GREENCO_CLONE_DATABASE_SERVICE_ID": "ci-disposable-postgres",
        }
        with patch.dict(os.environ, env, clear=True), \
             patch.object(librarian.database, "database_url",
                          return_value="postgresql://test:secret@postgres:5432/greenco_test"):
            result = librarian.verify_clone_database_isolation()
        self.assertTrue(result["isolation_attested"])
        self.assertEqual(result["database_service_id"], "ci-disposable-postgres")

    def test_url_or_database_identity_mismatch_fails_closed(self):
        env = {
            "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_master",
            "GREENCO_CLONE_DATABASE_HOST": "postgres",
            "GREENCO_CLONE_DATABASE_SERVICE_ID": "ci-disposable-postgres",
        }
        with patch.dict(os.environ, env, clear=True), \
             patch.object(librarian.database, "database_url",
                          return_value="postgresql://test:secret@postgres:5432/greenco_clone"):
            with self.assertRaisesRegex(librarian.LibrarianCheckerError, "does_not_match"):
                librarian.verify_clone_database_isolation()

    def test_batch_runs_librarian_owned_open_scan_rights_register_complete_close(self):
        session = {"session_id": "session-1"}
        closed = {"session_id": "session-1", "status": "closed", "sealed": True,
                  "transfers": [{"status": "registered"}]}
        staged = {"quarantine_id": "q-1", "final_url": "https://example.org/reference",
                  "content": b"approved public-domain reference", "sha256": "a" * 64,
                  "content_type": "text/plain"}
        with patch.object(librarian, "verify_clone_database_isolation",
                          return_value={"isolation_attested": True}), \
             patch.object(librarian.fetch, "require_malware_scanner", return_value={"ready": True}) as scanner_ready, \
             patch.object(librarian.checker, "verify_schema", return_value={"ready": True}), \
             patch.object(librarian.matrix, "verify_schema", return_value={"ready": True}), \
             patch.object(librarian.matrix, "get_source_by_canonical_url", return_value=None), \
             patch.object(librarian.checker, "activate", return_value=session) as activate, \
             patch.object(librarian.checker, "request_download",
                          return_value={"transfers": [{"transfer_id": "transfer-1"}]}), \
             patch.object(librarian.checker, "seal", return_value={"status": "active"}) as seal, \
             patch.object(librarian.checker, "status", return_value=closed), \
             patch.object(librarian.fetch, "fetch_to_librarian_staging", return_value=staged), \
             patch.object(librarian.fetch, "quarantine_review", return_value={"review_status": "approved"}) as review, \
             patch.object(librarian.matrix, "register_source",
                          return_value={"source_id": "source-1"}) as register_source, \
             patch.object(librarian.matrix, "ingest_document",
                          return_value={"document_id": "document-1"}) as ingest, \
             patch.object(librarian.checker, "update_transfer") as complete:
            result = librarian.run_bounded_batch(
                objective="Populate a controlled knowledge source",
                candidates=[self.candidate()],
            )

        self.assertTrue(result["verified"])
        self.assertEqual(result["registered_count"], 1)
        scanner_ready.assert_called_once()
        activate.assert_called_once()
        review.assert_called_once()
        register_source.assert_called_once()
        ingest.assert_not_called()
        seal.assert_called_once()
        complete.assert_called_once_with(
            "session-1", "transfer-1", librarian.ACTOR, "complete",
            content=staged["content"],
            registration_ref="matrix:source:source-1",
        )

    def test_link_only_source_is_registered_without_storing_content(self):
        session = {"session_id": "session-2"}
        closed = {"session_id": "session-2", "status": "closed", "sealed": True, "transfers": []}
        staged = {"quarantine_id": "q-2", "final_url": "https://example.org/link",
                  "content": b"copyrighted page bytes", "sha256": "b" * 64,
                  "content_type": "text/plain"}
        with patch.object(librarian, "verify_clone_database_isolation", return_value={"isolation_attested": True}), \
             patch.object(librarian.fetch, "require_malware_scanner"), \
             patch.object(librarian.checker, "verify_schema"), \
             patch.object(librarian.matrix, "verify_schema"), \
             patch.object(librarian.matrix, "get_source_by_canonical_url", return_value=None), \
             patch.object(librarian.checker, "activate", return_value=session), \
             patch.object(librarian.checker, "request_download", return_value={"transfers": [{"transfer_id": "t-2"}]}), \
             patch.object(librarian.checker, "seal"), \
             patch.object(librarian.checker, "status", return_value=closed), \
             patch.object(librarian.fetch, "fetch_to_librarian_staging", return_value=staged), \
             patch.object(librarian.fetch, "quarantine_review"), \
             patch.object(librarian.matrix, "register_source", return_value={"source_id": "source-2"}), \
             patch.object(librarian.matrix, "ingest_document") as ingest, \
             patch.object(librarian.checker, "update_transfer") as complete:
            result = librarian.run_bounded_batch(
                objective="Register link only",
                candidates=[self.candidate(license_status="link_only")],
            )
        ingest.assert_not_called()
        self.assertEqual(result["registered_count"], 1)
        self.assertIn("matrix:source:source-2", complete.call_args.kwargs["registration_ref"])

    def test_scanner_not_ready_prevents_session_activation(self):
        with patch.object(librarian, "verify_clone_database_isolation", return_value={"isolation_attested": True}), \
             patch.object(librarian.fetch, "require_malware_scanner",
                          side_effect=RuntimeError("scanner unavailable")), \
             patch.object(librarian.checker, "activate") as activate:
            with self.assertRaisesRegex(RuntimeError, "scanner unavailable"):
                librarian.run_bounded_batch(
                    objective="Must fail closed",
                    candidates=[self.candidate()],
                )
        activate.assert_not_called()

    def test_html_extraction_removes_script_and_style_blocks(self):
        extracted = librarian._extract_text(
            b"<html><body>Visible text<script>secret_token()</script><style>.private{}</style>After</body></html>",
            "text/html",
        )
        self.assertIn("Visible text", extracted)
        self.assertIn("After", extracted)
        self.assertNotIn("secret_token", extracted)
        self.assertNotIn("private", extracted)

    def test_html_extraction_handles_charset_and_hidden_nested_content(self):
        extracted = librarian._extract_text(
            b"<html><body>Matrix search<script>if (a) { secret(); }</script>"
            b"<style>.private { color: red; }</style><noscript>fallback</noscript>"
            b"<p>Approved reference</p></body></html>",
            "text/html; charset=utf-8",
        )
        self.assertIn("Matrix search", extracted)
        self.assertIn("Approved reference", extracted)
        for hidden in ("secret", "private", "fallback"):
            self.assertNotIn(hidden, extracted)

    def test_candidate_rights_evidence_is_mandatory(self):
        with self.assertRaisesRegex(librarian.LibrarianCheckerError, "source_provenance_required"):
            librarian._validate_candidates([self.candidate(rights_evidence="")])


if __name__ == "__main__":
    unittest.main()
