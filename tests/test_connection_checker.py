import unittest

from connection_checker import ConnectionChecker, ConnectionCheckerError, validate_source_url


class ConnectionCheckerTests(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.checker = ConnectionChecker(audit=self.events.append)
        self.session = self.checker.activate(
            actor="concierge-1", role="concierge", purpose="Librarian research batch"
        )["session_id"]

    def request(self, url="https://example.org/report"):
        return self.checker.request_download(
            self.session, actor="librarian-1", role="librarian", url=url
        )["transfer_id"]

    def start_and_register(self, transfer_id, body=b"evidence"):
        self.checker.mark_transferring(
            self.session, transfer_id, actor="librarian-1", role="librarian"
        )
        return self.checker.register_complete(
            self.session, transfer_id, actor="librarian-1", role="librarian",
            content=body, registration_ref="libdoc-123"
        )

    def test_one_completed_download_does_not_close_open_batch(self):
        first = self.request()
        second = self.request("https://example.org/second")
        self.checker.seal_batch(self.session, actor="concierge-1", role="concierge")
        self.start_and_register(first)
        self.assertEqual(self.checker.status(self.session)["status"], "active")
        self.start_and_register(second)
        state = self.checker.status(self.session)
        self.assertEqual(state["status"], "closed")
        self.assertEqual(state["close_reason"], "batch_drained")

    def test_open_batch_remains_active_after_individual_completion(self):
        first = self.request()
        self.start_and_register(first)
        self.assertEqual(self.checker.status(self.session)["status"], "active")
        self.assertIsNone(self.checker.status(self.session)["closed_at"])

    def test_batch_closes_when_sealed_and_all_downloads_terminal(self):
        transfer = self.request()
        self.start_and_register(transfer)
        result = self.checker.seal_batch(
            self.session, actor="concierge-1", role="concierge"
        )
        self.assertEqual(result["status"], "closed")

    def test_failed_transfer_is_recorded_then_batch_can_close(self):
        transfer = self.request()
        self.checker.mark_failed(
            self.session, transfer, actor="librarian-1", role="librarian",
            error_code="network_timeout"
        )
        result = self.checker.seal_batch(
            self.session, actor="concierge-1", role="concierge"
        )
        self.assertEqual(result["status"], "closed")
        self.assertEqual(result["transfers"][0]["status"], "failed")

    def test_sealed_batch_rejects_new_downloads_until_new_session(self):
        self.checker.seal_batch(self.session, actor="concierge-1", role="concierge")
        with self.assertRaises(ConnectionCheckerError):
            self.request()

    def test_manual_close_requires_administrator(self):
        with self.assertRaises(ConnectionCheckerError):
            self.checker.close(self.session, actor="librarian-1", role="librarian")
        result = self.checker.close(
            self.session, actor="owner-1", role="administrator"
        )
        self.assertEqual(result["close_reason"], "administrator_manual_close")

    def test_manual_close_refuses_pending_transfers(self):
        transfer = self.request()
        with self.assertRaisesRegex(ConnectionCheckerError, "transfers are pending"):
            self.checker.close(self.session, actor="owner-1", role="administrator")
        self.checker.mark_failed(
            self.session, transfer, actor="librarian-1", role="librarian",
            error_code="cancelled_for_close"
        )
        result = self.checker.close(self.session, actor="owner-1", role="administrator")
        self.assertEqual(result["status"], "closed")

    def test_closed_session_rejects_transfer_completion(self):
        transfer = self.request()
        self.checker.mark_failed(
            self.session, transfer, actor="librarian-1", role="librarian",
            error_code="cancelled_for_close"
        )
        self.checker.close(self.session, actor="owner-1", role="administrator")
        with self.assertRaises(ConnectionCheckerError):
            self.start_and_register(transfer)

    def test_rejects_http_credentials_local_and_private_destinations(self):
        for url in (
            "http://example.org/a", "https://user:pass@example.org/a",
            "https://localhost/a", "https://127.0.0.1/a", "https://10.0.0.2/a",
        ):
            with self.subTest(url=url), self.assertRaises(ConnectionCheckerError):
                validate_source_url(url)

    def test_rejects_non_standard_ports(self):
        with self.assertRaises(ConnectionCheckerError):
            validate_source_url("https://example.org:8443/file")

    def test_rejects_malformed_url_authority(self):
        for url in ("https://[::1", "https://example.org:invalid/path"):
            with self.subTest(url=url), self.assertRaises(ConnectionCheckerError):
                validate_source_url(url)

    def test_audit_records_registration_hash_and_automatic_close(self):
        transfer = self.request()
        self.start_and_register(transfer, b"trusted content")
        self.checker.seal_batch(self.session, actor="concierge-1", role="concierge")
        events = [e["event"] for e in self.events]
        self.assertIn("download_registered", events)
        self.assertIn("session_auto_closed", events)
        registered = next(e for e in self.events if e["event"] == "download_registered")
        self.assertEqual(registered["transfer"]["bytes_received"], len(b"trusted content"))
        self.assertEqual(len(registered["transfer"]["content_sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
