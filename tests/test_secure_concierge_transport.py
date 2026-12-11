import hashlib
import json
import time
import unittest
from unittest.mock import MagicMock, patch

import secure_concierge_transport as transport
import app


COMPANY = "22222222-2222-4222-8222-222222222222"
MEMBER = "11111111-1111-4111-8111-111111111111"
TOKEN = "gcf_" + "A" * 48
PATH = "/api/federation/businesses/" + COMPANY + "/messages"


class SecureConciergeTransportTests(unittest.TestCase):
    def test_signed_transport_requires_authenticated_local_proxy_context(self):
        import trusted_proxy_headers
        class Request:
            headers = {"X-Forwarded-Proto": "https"}
            connection = object()
            client_address = ("127.0.0.1", 43210)
            command = "GET"
            path = "/api/federation/health"
        secret = "fixture-proxy-secret-material-at-least-32-bytes"
        with patch.dict("os.environ", {"GREENCO_PROXY_SHARED_SECRET": secret}):
            self.assertFalse(app.Handler.secure_transport_request(Request()))
            Request.headers = trusted_proxy_headers.build_trusted_forward_headers(
                inbound_headers={"X-Forwarded-Proto": "https"},
                peer_ip="203.0.113.8", method="GET", path=Request.path,
                trusted_proxy_cidrs="203.0.113.0/24", secret=secret,
            )
            self.assertTrue(app.Handler.secure_transport_request(Request()))
            Request.headers = {"X-Forwarded-Proto": "http"}
            self.assertFalse(app.Handler.secure_transport_request(Request()))

    def test_capability_report_is_honest_about_transport_edge_requirement(self):
        report = transport.capability_report()
        self.assertEqual(report["request_integrity"], "timestamp_nonce_method_path_and_exact_body")
        self.assertTrue(report["replay_protection"])
        self.assertEqual(report["transport_requirement"], "https_only_at_deployment_edge")
        self.assertFalse(report["machine_commands"])
        self.assertFalse(report["payment_instructions"])

    def test_concierge_identity_is_stable_and_company_scoped(self):
        self.assertEqual(transport.concierge_id_for_company(COMPANY), "bizconcierge-" + COMPANY)
        with self.assertRaises(transport.SecureCommunicationError):
            transport.concierge_id_for_company("not-a-uuid")

    def test_message_validation_rejects_cross_company_and_unsupported_fields(self):
        payload = {
            "message_id": "33333333-3333-4333-8333-333333333333",
            "sender_matrix_id": "greenco-central",
            "recipient_company_id": COMPANY,
            "recipient_concierge_id": transport.concierge_id_for_company(COMPANY),
            "message_type": "quote_request",
            "reference_id": "customer-job-1",
            "summary": "Customer requests an estimate for a batch of parts.",
            "requested_action": "Assess capacity and prepare a quote proposal.",
        }
        normalized = transport._message_payload(payload, COMPANY, transport.concierge_id_for_company(COMPANY))
        self.assertEqual(normalized["message_type"], "quote_request")
        payload["recipient_company_id"] = "44444444-4444-4444-8444-444444444444"
        with self.assertRaises(transport.SecureCommunicationUnauthorized):
            transport._message_payload(payload, COMPANY, transport.concierge_id_for_company(COMPANY))
        payload["recipient_company_id"] = COMPANY
        payload["machine_command"] = "start"
        with self.assertRaises(transport.SecureCommunicationError):
            transport._message_payload(payload, COMPANY, transport.concierge_id_for_company(COMPANY))

    def test_message_validation_rejects_unhashable_type_and_control_characters(self):
        payload = {
            "message_id": "33333333-3333-4333-8333-333333333333",
            "sender_matrix_id": "greenco-central",
            "recipient_company_id": COMPANY,
            "recipient_concierge_id": transport.concierge_id_for_company(COMPANY),
            "message_type": [],
            "reference_id": "customer-job-1",
            "summary": "A safe summary",
            "requested_action": "Review.",
        }
        with self.assertRaises(transport.SecureCommunicationError):
            transport._message_payload(payload, COMPANY, transport.concierge_id_for_company(COMPANY))
        payload["message_type"] = "quote_request"
        payload["summary"] = "Hidden\x00control"
        with self.assertRaises(transport.SecureCommunicationError):
            transport._message_payload(payload, COMPANY, transport.concierge_id_for_company(COMPANY))

    def test_endpoint_role_must_be_a_supported_string(self):
        with self.assertRaises(transport.SecureCommunicationUnauthorized):
            transport.create_or_rotate_endpoint(MEMBER, COMPANY, [])

    def test_hmac_signing_binds_method_path_timestamp_nonce_and_exact_body(self):
        body = b'{"example":"message"}'
        timestamp = str(int(time.time()))
        nonce = "nonce_value_123456789"
        signature = transport.sign_request(TOKEN, "POST", PATH, timestamp, nonce, body)
        self.assertEqual(len(signature), 64)
        self.assertNotEqual(signature, transport.sign_request(TOKEN, "POST", PATH + "/other", timestamp, nonce, body))
        self.assertNotEqual(signature, transport.sign_request(TOKEN, "POST", PATH, timestamp, nonce, body + b" "))

    def test_request_auth_checks_hash_signature_and_persists_nonce(self):
        timestamp = str(int(time.time()))
        nonce = "nonce_value_123456789"
        body = b'{"message":"test"}'
        signature = transport.sign_request(TOKEN, "POST", PATH, timestamp, nonce, body)
        headers = {
            "Authorization": "Bearer " + TOKEN,
            "X-GreenCo-Timestamp": timestamp,
            "X-GreenCo-Nonce": nonce,
            "X-GreenCo-Signature": signature,
        }
        connection = MagicMock()
        connection.__enter__.return_value = connection
        connection.execute.return_value.fetchone.side_effect = [
            {"token_sha256": hashlib.sha256(TOKEN.encode()).hexdigest()},
            {"nonce": nonce},
        ]
        with patch("secure_concierge_transport.database.connection", return_value=connection), patch(
            "secure_concierge_transport.time.time", return_value=int(timestamp)
        ):
            returned = transport._verify_and_record_nonce(COMPANY, headers, "POST", PATH, body)
        self.assertEqual(returned, TOKEN)
        self.assertEqual(connection.execute.call_count, 4)

    def test_replayed_nonce_is_rejected(self):
        timestamp = str(int(time.time()))
        nonce = "nonce_value_123456789"
        body = b"{}"
        headers = {
            "Authorization": "Bearer " + TOKEN,
            "X-GreenCo-Timestamp": timestamp,
            "X-GreenCo-Nonce": nonce,
            "X-GreenCo-Signature": transport.sign_request(TOKEN, "POST", PATH, timestamp, nonce, body),
        }
        connection = MagicMock()
        connection.__enter__.return_value = connection
        connection.execute.return_value.fetchone.side_effect = [
            {"token_sha256": hashlib.sha256(TOKEN.encode()).hexdigest()},
            None,
        ]
        with patch("secure_concierge_transport.database.connection", return_value=connection), patch(
            "secure_concierge_transport.time.time", return_value=int(timestamp)
        ):
            with self.assertRaises(transport.SecureCommunicationUnauthorized):
                transport._verify_and_record_nonce(COMPANY, headers, "POST", PATH, body)

    def test_expired_timestamp_is_rejected_before_database_access(self):
        headers = {
            "Authorization": "Bearer " + TOKEN,
            "X-GreenCo-Timestamp": "1000000000",
            "X-GreenCo-Nonce": "nonce_value_123456789",
            "X-GreenCo-Signature": "a" * 64,
        }
        with patch("secure_concierge_transport.database.connection") as connect, patch(
            "secure_concierge_transport.time.time", return_value=2000000000
        ):
            with self.assertRaises(transport.SecureCommunicationUnauthorized):
                transport._verify_and_record_nonce(COMPANY, headers, "POST", PATH, b"{}")
        connect.assert_not_called()

    def test_non_admin_cannot_create_or_rotate_endpoint_credential(self):
        with self.assertRaises(transport.SecureCommunicationUnauthorized):
            transport.create_or_rotate_endpoint(MEMBER, COMPANY, "operator")

    def test_endpoint_credential_is_shown_once_and_only_hash_is_persisted(self):
        connection = MagicMock()
        connection.__enter__.return_value = connection
        with patch("secure_concierge_transport.database.connection", return_value=connection):
            result = transport.create_or_rotate_endpoint(MEMBER, COMPANY, "owner")
        self.assertTrue(result["credential"].startswith("gcf_"))
        self.assertEqual(result["credential_display"], "shown_once")
        self.assertNotIn("credential", str(connection.execute.call_args.args[1][2]))
        self.assertEqual(connection.execute.call_args.args[1][2], hashlib.sha256(result["credential"].encode()).hexdigest())

    def test_inbound_message_is_stored_once_and_duplicate_uuid_is_idempotent(self):
        payload = {
            "message_id": "33333333-3333-4333-8333-333333333333",
            "sender_matrix_id": "greenco-central",
            "recipient_company_id": COMPANY,
            "recipient_concierge_id": transport.concierge_id_for_company(COMPANY),
            "message_type": "quote_request",
            "reference_id": "job-42",
            "summary": "Please assess this customer job.",
            "requested_action": "Prepare a quote proposal.",
        }
        body = json.dumps(payload).encode()
        connection = MagicMock()
        connection.__enter__.return_value = connection
        connection.execute.return_value.fetchone.side_effect = [None, {"message_id": payload["message_id"], "status": "received"}]
        with patch("secure_concierge_transport._verify_and_record_nonce"), patch(
            "secure_concierge_transport.database.connection", return_value=connection
        ):
            result = transport.receive_inbound(COMPANY, {}, "POST", PATH, body)
        self.assertTrue(result["received"])
        self.assertFalse(result["duplicate"])
        self.assertEqual(result["status"], "received")
        insert_sql = connection.execute.call_args.args[0]
        self.assertIn("'inbound'", insert_sql)

    def test_inbound_duplicate_message_id_is_not_inserted_twice(self):
        payload = {
            "message_id": "33333333-3333-4333-8333-333333333333",
            "sender_matrix_id": "greenco-central",
            "recipient_company_id": COMPANY,
            "recipient_concierge_id": transport.concierge_id_for_company(COMPANY),
            "message_type": "quote_request",
            "reference_id": "job-42",
            "summary": "Please assess this customer job.",
            "requested_action": "Prepare a quote proposal.",
        }
        connection = MagicMock()
        connection.__enter__.return_value = connection
        connection.execute.return_value.fetchone.return_value = {
            "message_id": payload["message_id"], "status": "received"
        }
        with patch("secure_concierge_transport._verify_and_record_nonce"), patch(
            "secure_concierge_transport.database.connection", return_value=connection
        ):
            result = transport.receive_inbound(COMPANY, {}, "POST", PATH, json.dumps(payload).encode())
        self.assertTrue(result["duplicate"])
        self.assertEqual(connection.execute.call_count, 1)

    def test_inbound_message_rejects_oversized_body(self):
        with patch("secure_concierge_transport._verify_and_record_nonce") as verify:
            with self.assertRaises(transport.SecureCommunicationError):
                transport.receive_inbound(COMPANY, {}, "POST", PATH, b"x" * (transport.MAX_BODY_BYTES + 1))
        verify.assert_not_called()

    def test_inbound_message_rejects_noncentral_sender(self):
        payload = {
            "message_id": "33333333-3333-4333-8333-333333333333",
            "sender_matrix_id": "another-company",
            "recipient_company_id": COMPANY,
            "recipient_concierge_id": transport.concierge_id_for_company(COMPANY),
            "message_type": "quote_request", "reference_id": "job-42",
            "summary": "Please assess this customer job.",
            "requested_action": "Prepare a quote proposal.",
        }
        with patch("secure_concierge_transport._verify_and_record_nonce"):
            with self.assertRaises(transport.SecureCommunicationUnauthorized):
                transport.receive_inbound(COMPANY, {}, "POST", PATH, json.dumps(payload).encode())

    def test_reply_requires_company_admin(self):
        with self.assertRaises(transport.SecureCommunicationUnauthorized):
            transport.queue_reply(MEMBER, COMPANY, "operator",
                                  "33333333-3333-4333-8333-333333333333", {})


    def test_federation_get_route_uses_non_mutating_listing(self):
        from pathlib import Path
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        tree = __import__("ast").parse(source)
        methods = [node for node in __import__("ast").walk(tree) if isinstance(node, __import__("ast").FunctionDef)]
        get_method = max((node for node in methods if node.name == "do_GET"), key=lambda node: node.lineno)
        get_source = __import__("ast").get_source_segment(source, get_method)
        self.assertIn("secure_concierge_transport.list_outbound(", get_source)
        self.assertNotIn("secure_concierge_transport.poll_outbound(", get_source)

    def test_state_changing_outbound_poll_rejects_get_before_nonce_or_database(self):
        with patch.object(transport, "_verify_and_record_nonce") as nonce:
            with self.assertRaisesRegex(transport.SecureCommunicationError, "require POST"):
                transport.poll_outbound(COMPANY, {}, "GET", PATH)
        nonce.assert_not_called()

    def test_get_outbound_listing_does_not_mark_messages_delivered(self):
        conn = MagicMock()
        conn.execute.return_value.fetchall.return_value = [{
            "message_id": "00000000-0000-4000-8000-000000000001",
            "status": "queued", "message_type": "update",
        }]
        manager = MagicMock()
        manager.__enter__.return_value = conn
        with patch.object(transport, "_verify_and_record_nonce"), \
             patch.object(transport.database, "application_read_only_connection", return_value=manager):
            result = transport.list_outbound(
                COMPANY, {"authorization": "signed"}, "GET", PATH,
            )
        self.assertEqual(result[0]["status"], "queued")
        sql = conn.execute.call_args.args[0]
        self.assertIn("SELECT message_id", sql)
        self.assertNotIn("UPDATE secure_concierge_messages", sql)


if __name__ == "__main__":
    unittest.main()
