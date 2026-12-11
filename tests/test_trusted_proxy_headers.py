import unittest

import trusted_proxy_headers as proxy


class TrustedProxyHeadersTests(unittest.TestCase):
    def setUp(self):
        proxy.reset_replay_cache_for_tests()
        self.secret = "fixture-secret-material-at-least-32-bytes-long"
        self.inbound = {"X-Forwarded-Proto": "https"}

    def test_configuration_status_never_claims_runtime_ingress_verified(self):
        status = proxy.configuration_status(
            trusted_proxy_cidrs="203.0.113.0/24",
            secret=self.secret,
        )
        self.assertTrue(status["configured"])
        self.assertFalse(status["runtime_attested"])
        self.assertFalse(status["ready"])
        self.assertIn("single_ingress_runtime_attestation_required", status["blockers"])

    def test_parent_signs_only_configured_trusted_proxy_peer(self):
        with self.assertRaisesRegex(proxy.ProxyTrustError, "untrusted_proxy_peer"):
            proxy.build_trusted_forward_headers(
                inbound_headers=self.inbound, peer_ip="198.51.100.8",
                method="GET", path="/gate-control",
                trusted_proxy_cidrs="203.0.113.0/24", secret=self.secret, now=1000,
            )

    def test_overly_broad_proxy_network_is_rejected(self):
        with self.assertRaisesRegex(proxy.ProxyTrustError, "trusted_proxy_cidr_too_broad"):
            proxy.parse_trusted_proxy_networks("0.0.0.0/0")

    def test_missing_proxy_allowlist_fails_closed(self):
        with self.assertRaisesRegex(proxy.ProxyTrustError, "trusted_proxy_cidrs_not_configured"):
            proxy.build_trusted_forward_headers(
                inbound_headers=self.inbound, peer_ip="203.0.113.8",
                method="GET", path="/gate-control",
                trusted_proxy_cidrs="", secret=self.secret, now=1000,
            )

    def test_non_https_edge_request_is_rejected(self):
        with self.assertRaisesRegex(proxy.ProxyTrustError, "https_edge_transport_required"):
            proxy.build_trusted_forward_headers(
                inbound_headers={"X-Forwarded-Proto": "http"}, peer_ip="203.0.113.8",
                method="GET", path="/gate-control",
                trusted_proxy_cidrs="203.0.113.0/24", secret=self.secret, now=1000,
            )

    def test_signed_context_is_accepted_only_by_local_child_peer(self):
        headers = proxy.build_trusted_forward_headers(
            inbound_headers=self.inbound, peer_ip="203.0.113.8",
            method="POST", path="/api/clone-interface/gates",
            trusted_proxy_cidrs="203.0.113.0/24", secret=self.secret, now=1000,
        )
        result = proxy.verify_signed_proxy_request(
            headers=headers, peer_ip="127.0.0.1", method="POST",
            path="/api/clone-interface/gates", secret=self.secret, now=1000,
        )
        self.assertTrue(result["verified"])
        self.assertEqual(result["client_ip"], "203.0.113.8")
        with self.assertRaisesRegex(proxy.ProxyTrustError, "child_requires_local_proxy_peer"):
            proxy.verify_signed_proxy_request(
                headers=headers, peer_ip="198.51.100.1", method="POST",
                path="/api/clone-interface/gates", secret=self.secret, now=1000,
            )

    def test_signature_binds_method_and_path(self):
        headers = proxy.build_trusted_forward_headers(
            inbound_headers=self.inbound, peer_ip="203.0.113.8",
            method="POST", path="/api/clone-interface/gates",
            trusted_proxy_cidrs="203.0.113.0/24", secret=self.secret, now=1000,
        )
        with self.assertRaisesRegex(proxy.ProxyTrustError, "proxy_signature_invalid"):
            proxy.verify_signed_proxy_request(
                headers=headers, peer_ip="127.0.0.1", method="GET",
                path="/api/clone-interface/gates", secret=self.secret, now=1000,
            )

    def test_expired_and_replayed_proxy_contexts_are_rejected(self):
        headers = proxy.build_trusted_forward_headers(
            inbound_headers=self.inbound, peer_ip="203.0.113.8",
            method="GET", path="/gate-control",
            trusted_proxy_cidrs="203.0.113.0/24", secret=self.secret, now=1000,
        )
        with self.assertRaisesRegex(proxy.ProxyTrustError, "proxy_context_expired"):
            proxy.verify_signed_proxy_request(
                headers=headers, peer_ip="127.0.0.1", method="GET",
                path="/gate-control", secret=self.secret, now=1040,
            )
        proxy.verify_signed_proxy_request(
            headers=headers, peer_ip="127.0.0.1", method="GET",
            path="/gate-control", secret=self.secret, now=1000,
        )
        with self.assertRaisesRegex(proxy.ProxyTrustError, "proxy_request_replayed"):
            proxy.verify_signed_proxy_request(
                headers=headers, peer_ip="127.0.0.1", method="GET",
                path="/gate-control", secret=self.secret, now=1000,
            )

    def test_short_secret_is_rejected(self):
        with self.assertRaisesRegex(proxy.ProxyTrustError, "proxy_shared_secret_missing_or_too_short"):
            proxy.build_trusted_forward_headers(
                inbound_headers=self.inbound, peer_ip="203.0.113.8",
                method="GET", path="/gate-control",
                trusted_proxy_cidrs="203.0.113.0/24", secret="short", now=1000,
            )


if __name__ == "__main__":
    unittest.main()
