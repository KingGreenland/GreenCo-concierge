import os
import unittest
from unittest.mock import Mock, patch

import librarian_connection_checker as librarian


class LibrarianConnectionCheckerTests(unittest.TestCase):
    def setUp(self):
        self.override_patch = patch.object(
            librarian.gate_override_store, "get_state",
            return_value="NORMAL_OPERATIONAL",
        )
        self.override_patch.start()

    def tearDown(self):
        self.override_patch.stop()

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
        self.assertEqual(result["gate_override_state"], "NORMAL_OPERATIONAL")
        self.assertTrue(result["gate_override_acknowledged"])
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

    def test_owner_closed_override_is_acknowledged_and_blocks_batch_before_scanner(self):
        with patch.object(librarian.gate_override_store, "get_state", return_value="CLOSED"), \
             patch.object(librarian, "verify_clone_database_isolation",
                          return_value={"isolation_attested": True}), \
             patch.object(librarian.fetch, "require_malware_scanner") as scanner, \
             patch.object(librarian.checker, "activate") as activate:
            with self.assertRaisesRegex(
                librarian.LibrarianCheckerError,
                "librarian_gate_closed_by_owner_override",
            ):
                librarian.run_bounded_batch(
                    objective="Must respect owner override",
                    candidates=[self.candidate()],
                )
        scanner.assert_not_called()
        activate.assert_not_called()

    def test_open_override_is_acknowledged_without_bypassing_librarian_preflights(self):
        existing = {
            "source_id": "source-existing", "review_status": "pending",
            "license_status": "link_only", "document_id": None,
        }
        with patch.object(librarian, "verify_clone_database_isolation",
                          return_value={"isolation_attested": True}), \
             patch.object(librarian.gate_override_store, "get_state",
                          return_value="OPEN"), \
             patch.object(librarian.fetch, "require_malware_scanner") as scanner, \
             patch.object(librarian.checker, "verify_schema") as checker_schema, \
             patch.object(librarian.matrix, "verify_schema") as matrix_schema, \
             patch.object(librarian.matrix, "get_source_by_canonical_url",
                          return_value=existing), \
             patch.object(librarian.checker, "activate") as activate:
            result = librarian.run_bounded_batch(
                objective="Verify temporary owner-open state acknowledgment",
                candidates=[self.candidate()],
            )
        self.assertTrue(result["verified"])
        self.assertEqual(result["gate_override_state"], "OPEN")
        self.assertTrue(result["gate_override_acknowledged"])
        self.assertFalse(result["gate_opened"])
        scanner.assert_called_once()
        checker_schema.assert_called_once()
        matrix_schema.assert_called_once()
        activate.assert_not_called()

    def test_owner_close_during_batch_stops_before_next_source_fetch(self):
        active = {
            "status": "active", "sealed": True,
            "transfers": [{"transfer_id": "transfer-1", "status": "transferring"}],
        }
        closed = {"status": "closed", "sealed": True, "transfers": []}
        with patch.object(librarian, "verify_clone_database_isolation",
                          return_value={"isolation_attested": True}), \
             patch.object(librarian.gate_override_store, "get_state",
                          side_effect=["NORMAL_OPERATIONAL", "NORMAL_OPERATIONAL", "CLOSED"]), \
             patch.object(librarian.fetch, "require_malware_scanner"), \
             patch.object(librarian.checker, "verify_schema"), \
             patch.object(librarian.matrix, "verify_schema"), \
             patch.object(librarian.matrix, "get_source_by_canonical_url", return_value=None), \
             patch.object(librarian.checker, "activate",
                          return_value={"session_id": "session-close"}), \
             patch.object(librarian.checker, "request_download",
                          return_value={"transfers": [{"transfer_id": "transfer-1"}]}) as request_download, \
             patch.object(librarian.checker, "seal"), \
             patch.object(librarian.checker, "status", side_effect=[active, closed, closed]), \
             patch.object(librarian.checker, "update_transfer") as update_transfer, \
             patch.object(librarian.fetch, "fetch_to_librarian_staging") as fetch_staging:
            with self.assertRaisesRegex(
                librarian.LibrarianCheckerError,
                "librarian_gate_closed_by_owner_override",
            ):
                librarian.run_bounded_batch(
                    objective="Stop promptly when owner closes gate",
                    candidates=[self.candidate()],
                )
        request_download.assert_called_once()
        fetch_staging.assert_not_called()
        update_transfer.assert_called_once_with(
            "session-close", "transfer-1", librarian.ACTOR, "fail",
            error_code="librarian_batch_aborted",
        )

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

    def test_candidate_rights_evidence_is_mandatory(self):
        with self.assertRaisesRegex(librarian.LibrarianCheckerError, "source_provenance_required"):
            librarian._validate_candidates([self.candidate(rights_evidence="")])


if __name__ == "__main__":
    unittest.main()
