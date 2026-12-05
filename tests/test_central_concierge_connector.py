import hashlib
import hmac
import json
import unittest
from unittest.mock import Mock, patch

import central_concierge_connector as connector_module

from central_concierge_connector import (
    CentralConciergeConnector, ConnectorError, build_signature, validate_peer_url,
)


TOKEN = "gcf_" + ("a" * 48)
COMPANY = "11111111-1111-4111-8111-111111111111"
CONCIERGE = "bizconcierge-" + COMPANY


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        return self.payload[:size]


class FakeOpener:
    def __init__(self, payload=None):
        self.payload = payload or {"received": True, "status": "received"}
        self.requests = []

    def open(self, request, timeout):
        self.requests.append((request, timeout))
        return FakeResponse(self.payload)


class CentralConnectorTests(unittest.TestCase):
    def test_signature_matches_protocol_canonical_form(self):
        body = b'{"hello":"world"}'
        expected = hmac.new(
            TOKEN.encode(),
            b"1700000000\nnonce-123\nPOST\n/api/federation/businesses/x/messages\n" + body,
            hashlib.sha256,
        ).hexdigest()
        self.assertEqual(expected, build_signature(
            TOKEN, "1700000000", "nonce-123", "POST",
            "/api/federation/businesses/x/messages", body,
        ))

    def test_peer_url_requires_https_and_exact_allowlisted_host(self):
        self.assertEqual("https://plant.example.com", validate_peer_url(
            "https://plant.example.com", {"plant.example.com"}
        ))
        for url, hosts in (
            ("http://plant.example.com", {"plant.example.com"}),
            ("https://plant.example.com.evil.test", {"plant.example.com"}),
            ("https://user:pass@plant.example.com", {"plant.example.com"}),
            ("https://plant.example.com/path", {"plant.example.com"}),
            ("https://plant.example.com?x=1", {"plant.example.com"}),
            ("https://unlisted.example.com", {"plant.example.com"}),
        ):
            with self.subTest(url=url), self.assertRaises(ConnectorError):
                validate_peer_url(url, hosts)

    def test_peer_dns_resolution_rejects_private_and_accepts_public_addresses(self):
        private = [(2, 1, 6, "", ("127.0.0.1", 443))]
        with patch("central_concierge_connector.socket.getaddrinfo", return_value=private):
            with self.assertRaises(ConnectorError):
                connector_module._resolve_public_addresses("peer.example", 443)
        public = [(2, 1, 6, "", ("8.8.8.8", 443))]
        with patch("central_concierge_connector.socket.getaddrinfo", return_value=public):
            self.assertEqual(
                connector_module._resolve_public_addresses("peer.example", 443),
                ["8.8.8.8"],
            )

    def test_peer_url_rejects_ip_literals_and_malformed_allowlists(self):
        with self.assertRaises(ConnectorError):
            validate_peer_url("https://127.0.0.1", ["127.0.0.1"])
        with self.assertRaises(ConnectorError):
            validate_peer_url("https://peer.example", "peer.example")
        with self.assertRaises(ConnectorError):
            validate_peer_url("https://peer.example:invalid", ["peer.example"])

    def test_send_message_signs_exact_body_and_posts_only_allowlisted_payload(self):
        opener = FakeOpener()
        connector = CentralConciergeConnector(
            "https://plant.example.com", TOKEN, allowed_hosts={"plant.example.com"},
            opener=opener, clock=lambda: 1700000000, nonce_factory=lambda: "nonce-123",
        )
        result = connector.send_message(COMPANY, CONCIERGE, {
            "message_id": "22222222-2222-4222-8222-222222222222",
            "message_type": "quote_request",
            "reference_id": "job-42",
            "summary": "Quote 250 brackets",
            "requested_action": "Assess capability",
        })
        # The signed transport returns a receipt only; it does not execute the requested action.
        self.assertTrue(result["received"])
        request, timeout = opener.requests[0]
        body = request.data
        self.assertEqual("POST", request.get_method())
        self.assertEqual(10, timeout)
        payload = json.loads(body)
        self.assertEqual(COMPANY, payload["recipient_company_id"])
        expected = build_signature(TOKEN, "1700000000", "nonce-123", "POST", request.full_url.replace("https://plant.example.com", ""), body)
        signature_header = next(value for key, value in request.headers.items() if key.lower() == "x-greenco-signature")
        self.assertEqual(expected, signature_header)

    def test_send_message_rejects_extra_fields_before_transport(self):
        opener = FakeOpener()
        connector = CentralConciergeConnector(
            "https://plant.example.com", TOKEN, allowed_hosts={"plant.example.com"}, opener=opener
        )
        with self.assertRaises(ConnectorError):
            connector.send_message(COMPANY, CONCIERGE, {
                "message_id": "44444444-4444-4444-8444-444444444444", "message_type": "quote_request",
                "reference_id": "r", "summary": "s", "requested_action": "a",
                "plc_command": "run",
            })
        self.assertEqual([], opener.requests)

    def test_send_message_rejects_unhashable_message_type(self):
        opener = FakeOpener()
        connector = CentralConciergeConnector(
            "https://plant.example.com", TOKEN,
            allowed_hosts={"plant.example.com"}, opener=opener,
        )
        message = {
            "message_id": "55555555-5555-4555-8555-555555555555",
            "message_type": [],
            "reference_id": "ref-1",
            "summary": "Review request",
            "requested_action": "Return a proposal",
        }
        with self.assertRaises(ConnectorError):
            connector.send_message(COMPANY, CONCIERGE, message)
        self.assertEqual([], opener.requests)

    def test_poll_and_ack_use_signed_get_and_post(self):
        opener = FakeOpener({"messages": [{"message_id": "33333333-3333-4333-8333-333333333333", "summary": "Quote ready"}]})
        connector = CentralConciergeConnector(
            "https://plant.example.com", TOKEN, allowed_hosts={"plant.example.com"},
            opener=opener, clock=lambda: 1700000000, nonce_factory=lambda: "nonce-123",
        )
        self.assertEqual(1, len(connector.poll_replies(COMPANY)))
        connector.acknowledge_reply(COMPANY, "33333333-3333-4333-8333-333333333333")
        self.assertEqual(["GET", "POST"], [item[0].get_method() for item in opener.requests])
        self.assertEqual(b"{}", opener.requests[1][0].data)

    def test_rejects_non_federation_paths(self):
        opener = FakeOpener()
        connector = CentralConciergeConnector(
            "https://plant.example.com", TOKEN, allowed_hosts={"plant.example.com"}, opener=opener
        )
        with self.assertRaises(ConnectorError):
            connector._request(COMPANY, "GET", "/admin/secrets")
        self.assertEqual([], opener.requests)


if __name__ == "__main__":
    unittest.main()
